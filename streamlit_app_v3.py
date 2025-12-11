import streamlit as st
import torch
import open_clip
from pymilvus import MilvusClient
from PIL import Image
import os
import numpy as np
import torch.nn.functional as F
import time
import pandas as pd
from typing import List, Dict, Any, Optional
from pathlib import Path
from dres_helper import handle_submission
from googletrans import Translator

# Cấu hình trang
st.set_page_config(page_title="Video Search Engine (CS336) - V3", layout="wide")

st.title("🔍 Video Search Engine (CS336) - V3 Enhanced")
st.markdown("Công cụ tìm kiếm video với **dịch tự động Việt→Anh**, **tìm kiếm theo ảnh** và **video timeline với keyframes**.")

# Sidebar cấu hình
with st.sidebar:
    st.header("⚙️ Cấu hình")
    
    # Translation settings
    st.header("🌐 Dịch tự động")
    enable_translation = st.checkbox(
        "Bật dịch Việt → Anh", 
        value=True,
        help="Tự động dịch text tiếng Việt sang tiếng Anh để tìm kiếm chính xác hơn với CLIP model"
    )
    
    st.divider()
    
    # Milvus settings
    with st.expander("🗄️ Milvus Settings", expanded=False):
        milvus_host = st.text_input("Milvus Host", "localhost")
        milvus_port = st.text_input("Milvus Port", "19530")
        collection_name = st.text_input("Collection Name", "CS336")
    
    # Model settings
    with st.expander("🤖 Model Settings", expanded=False):
        clip_model_name = st.text_input("CLIP Model", "ViT-H-14-378-quickgelu")
        clip_pretrained = st.text_input("Pretrained", "dfn5b")
    
    # Video settings
    with st.expander("🎥 Video Settings", expanded=False):
        maps_dir = st.text_input("Maps Directory", r"D:\Data\data-keyframes\data-keyframes\maps")
        batch1_dir = st.text_input("Batch 1 Directory", r"D:\Data\bacth1\mlcv1\Datasets\HCMAI24\updated\videos\batch1")
        batch2_dir = st.text_input("Batch 2 Directory", r"D:\Data\batch2\mlcv1\Datasets\HCMAI24\updated\videos\batch2")
        keyframes_base_dir = st.text_input("Keyframes Base Directory", r"D:\Data\data-keyframes\data-keyframes")
    
    # DRES settings
    with st.expander("📤 DRES Submission Settings", expanded=False):
        dres_base_url = st.text_input("DRES Base URL", "http://192.168.20.156:5601")
        dres_session_id = st.text_input("Session ID (optional)", "", type="password")
        dres_username = st.text_input("Username (for auto-login)", "team003")
        dres_password = st.text_input("Password (for auto-login)", "123456", type="password")
        dres_fps = st.number_input("FPS for frame conversion", value=25.0, min_value=1.0, max_value=60.0)
    
    device = "cuda" if torch.cuda.is_available() else "cpu"
    st.info(f"🖥️ Device: {device}")

# Khởi tạo tài nguyên
@st.cache_resource
def load_models(model_name, pretrained, device):
    with st.spinner(f"Đang tải model {model_name}..."):
        model, _, preprocess = open_clip.create_model_and_transforms(model_name, pretrained=pretrained)
        model = model.to(device)
        tokenizer = open_clip.get_tokenizer(model_name)
        return model, preprocess, tokenizer

@st.cache_resource
def connect_milvus(host, port, collection_name):
    uri = f"http://{host}:{port}"
    with st.spinner(f"Đang kết nối Milvus tại {uri}..."):
        client = MilvusClient(uri=uri, db="default")
        client.load_collection(collection_name)
        return client

@st.cache_resource
def get_translator():
    """Initialize Google Translator"""
    return Translator()

@st.cache_resource
def load_all_csv_mappings(_maps_dir):
    """Load all CSV mapping files into memory."""
    mappings = {}
    maps_path = Path(_maps_dir)
    
    if not maps_path.exists():
        st.warning(f"⚠️ Maps directory không tồn tại: {_maps_dir}")
        return mappings
    
    csv_files = list(maps_path.glob("*_map.csv"))
    
    with st.spinner(f"Đang tải {len(csv_files)} CSV mapping files..."):
        for csv_file in csv_files:
            try:
                # Extract video_id from filename (e.g., L01_V001_map.csv -> L01_V001)
                video_id = csv_file.stem.replace("_map", "")
                
                # Read CSV
                df = pd.read_csv(csv_file)
                
                # Create mapping dict {frame_id: seconds}
                frame_mapping = dict(zip(df['FrameID'], df['Seconds']))
                mappings[video_id] = frame_mapping
                
            except Exception as e:
                st.warning(f"⚠️ Lỗi khi đọc {csv_file.name}: {e}")
    
    st.sidebar.success(f"✅ Đã load {len(mappings)} video mappings")
    return mappings

def get_frame_timestamp(video_id: str, frame_id: int, mappings: dict) -> Optional[float]:
    """Get timestamp for a given video_id and frame_id."""
    if video_id not in mappings:
        return None
    
    frame_mapping = mappings[video_id]
    return frame_mapping.get(frame_id, None)

def find_video_path(video_id: str, batch1_dir: str, batch2_dir: str) -> Optional[str]:
    """Find video file path based on video_id."""
    # Determine which batch based on video_id pattern
    # L01-L12 in batch1, L13+ in batch2
    try:
        # Extract L number (e.g., L01 from L01_V001)
        l_num = int(video_id.split('_')[0][1:])  # L01 -> 01 -> 1
        
        if l_num <= 12:
            base_dir = batch1_dir
        else:
            base_dir = batch2_dir
        
        video_filename = f"{video_id}.mp4"
        video_path = os.path.join(base_dir, video_filename)
        
        if os.path.exists(video_path):
            return video_path
        else:
            return None
            
    except Exception as e:
        st.error(f"❌ Lỗi tìm video path: {e}")
        return None

def load_video_keyframes(video_id: str, keyframes_base_dir: str) -> List[Dict[str, Any]]:
    """Load all keyframes for a given video, sorted by frame ID."""
    keyframes_dir = Path(keyframes_base_dir) / video_id / "keyframes"
    
    if not keyframes_dir.exists():
        return []
    
    try:
        # Find all .webp files
        keyframe_files = list(keyframes_dir.glob("*.webp"))
        
        # Extract frame IDs and sort
        keyframes_with_ids = []
        for kf_path in keyframe_files:
            kf_name = kf_path.stem
            try:
                # Extract frame ID from filename (keyframe_XXXX.webp)
                frame_id = int(kf_name.split('_')[-1])
                keyframes_with_ids.append({
                    'path': str(kf_path),
                    'frame_id': frame_id,
                    'name': kf_name
                })
            except ValueError:
                # If can't parse frame ID, add with None
                keyframes_with_ids.append({
                    'path': str(kf_path),
                    'frame_id': None,
                    'name': kf_name
                })
        
        # Sort by frame_id (None values go to end)
        keyframes_with_ids.sort(key=lambda x: (x['frame_id'] is None, x['frame_id'] if x['frame_id'] is not None else 0))
        
        return keyframes_with_ids
    except Exception as e:
        st.warning(f"⚠️ Lỗi khi load keyframes: {e}")
        return []


# Load resources
try:
    model, preprocess, tokenizer = load_models(clip_model_name, clip_pretrained, device)
    milvus_client = connect_milvus(milvus_host, milvus_port, collection_name)
    csv_mappings = load_all_csv_mappings(maps_dir)
    translator = get_translator()
    st.sidebar.success("✅ Hệ thống đã sẵn sàng!")
except Exception as e:
    st.error(f"❌ Lỗi khởi tạo: {e}")
    st.stop()

# Session state cho dynamic inputs
if 'search_items' not in st.session_state:
    st.session_state.search_items = [{'type': 'text', 'id': 0}]
if 'next_id' not in st.session_state:
    st.session_state.next_id = 1
if 'selected_video' not in st.session_state:
    st.session_state.selected_video = None
if 'search_results' not in st.session_state:
    st.session_state.search_results = None
if 'search_time' not in st.session_state:
    st.session_state.search_time = 0
if 'uploaded_images' not in st.session_state:
    st.session_state.uploaded_images = []
if 'selected_timestamp' not in st.session_state:
    st.session_state.selected_timestamp = 0

# Functions
def translate_text(text: str) -> tuple[str, bool]:
    """Dịch text từ tiếng Việt sang tiếng Anh"""
    if not text or not text.strip():
        return text, False
    
    # Nếu text đã là tiếng Anh (không có ký tự tiếng Việt), bỏ qua dịch
    vietnamese_chars = 'àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ'
    if not any(c in text.lower() for c in vietnamese_chars):
        return text, False  # Already English, no need to translate
    
    try:
        # Retry logic for googletrans
        max_retries = 2
        for attempt in range(max_retries):
            try:
                result = translator.translate(text, src='vi', dest='en')
                if result and result.text:
                    return result.text, True
            except Exception as retry_error:
                if attempt == max_retries - 1:
                    raise retry_error
                time.sleep(0.5)  # Wait before retry
        
        return text, False
    except Exception as e:
        # Graceful degradation: use original text
        if "JSON" in str(e) or "NoneType" in str(e):
            st.warning(f"⚠️ Dịch tạm thời không khả dụng. Sử dụng text gốc.")
        else:
            st.warning(f"⚠️ Không thể dịch: {e}")
        return text, False

def encode_text(text: str) -> torch.Tensor:
    """Encode text to vector using CLIP."""
    with torch.no_grad():
        tokens = tokenizer([text]).to(device)
        features = model.encode_text(tokens)
        return F.normalize(features, p=2, dim=-1)

def encode_image(image: Image.Image) -> torch.Tensor:
    """Encode image to vector using CLIP."""
    with torch.no_grad():
        image_tensor = preprocess(image).unsqueeze(0).to(device)
        features = model.encode_image(image_tensor)
        return F.normalize(features, p=2, dim=-1)

def query_milvus(query_vector: torch.Tensor, limit: int = 200) -> List[Dict]:
    """Query Milvus with vector."""
    results = milvus_client.search(
        collection_name=collection_name,
        data=[query_vector.tolist()[0]],
        limit=limit,
        output_fields=['filepath', 'frame_id', 'video_id'], 
        search_params={
            "metric_type": "L2",
            "params": {"nprobe": 10}
        }
    )
    return results[0] if results else []

def process_temporal_relationships(first_results, second_results):
    """Process temporal relationships between two result sets."""
    try:
        def extract_data(results):
            data = []
            for item in results:
                if isinstance(item, dict):
                    entity = item.get('entity', item)
                    score = item.get('distance', 0)
                else:
                    entity = getattr(item, 'entity', {})
                    score = getattr(item, 'score', 0)

                vid = entity.get('video_id', '') if isinstance(entity, dict) else getattr(entity, 'video_id', '')
                frame_id = entity.get('frame_id', 0) if isinstance(entity, dict) else getattr(entity, 'frame_id', 0)
                
                vid_hash = hash(vid) if vid else 0
                data.append([int(frame_id), score, vid_hash])
            return data

        fkq_data = extract_data(first_results)
        nkq_data = extract_data(second_results)

        fkq_tensor = torch.tensor(fkq_data, device=device)
        nkq_tensor = torch.tensor(nkq_data, device=device)

        if len(fkq_tensor) == 0 or len(nkq_tensor) == 0:
            return first_results

        # Vectorized computation
        frame_diff = nkq_tensor[:, None, 0] - fkq_tensor[None, :, 0]
        same_video_mask = fkq_tensor[None, :, 2] == nkq_tensor[:, None, 2]
        valid_frame_diff_mask = (frame_diff > 0) & (frame_diff <= 1500) & same_video_mask

        score_increase = nkq_tensor[:, None, 1] * (1500 - frame_diff) / 1500
        score_increase = torch.where(valid_frame_diff_mask, score_increase, torch.zeros_like(score_increase))

        fkq_tensor[:, 1] += score_increase.max(dim=0).values
        scores = fkq_tensor[:, 1].cpu().numpy()

        sorted_indices = np.argsort(scores)[::-1]
        return [first_results[i] for i in sorted_indices]
    except Exception as e:
        st.warning(f"⚠️ Lỗi temporal processing: {e}")
        return first_results

def combine_results(all_results: List[List[Dict]], method: str = "temporal") -> List[Dict]:
    """
    Combine multiple result sets.
    
    Args:
        all_results: List of result lists
        method: "temporal" (sequential) or "intersection" (all must match)
    """
    if not all_results:
        return []
    
    if len(all_results) == 1:
        return all_results[0]
    
    if method == "temporal":
        # Sequential combination with temporal relationships
        combined = all_results[0]
        for next_results in all_results[1:]:
            combined = process_temporal_relationships(combined, next_results)
        return combined
    
    elif method == "intersection":
        # Find common items across all results
        # Group by (video_id, frame_id)
        def get_key(item):
            if isinstance(item, dict):
                entity = item.get('entity', item)
            else:
                entity = getattr(item, 'entity', {})
            vid = entity.get('video_id', '') if isinstance(entity, dict) else getattr(entity, 'video_id', '')
            fid = entity.get('frame_id', 0) if isinstance(entity, dict) else getattr(entity, 'frame_id', 0)
            return (vid, fid)
        
        # Count occurrences
        from collections import defaultdict
        key_counts = defaultdict(lambda: {'count': 0, 'items': []})
        
        for results in all_results:
            seen_keys = set()
            for item in results:
                key = get_key(item)
                if key not in seen_keys:  # Only count once per result set
                    key_counts[key]['count'] += 1
                    key_counts[key]['items'].append(item)
                    seen_keys.add(key)
        
        # Filter items that appear in all result sets
        num_sets = len(all_results)
        common_items = [
            data['items'][0]  # Take first occurrence
            for key, data in key_counts.items()
            if data['count'] == num_sets
        ]
        
        return common_items
    
    return all_results[0]

# UI Flow Control: Show either search interface or video player
if st.session_state.selected_video is not None:
    # VIDEO PLAYER MODE
    selected = st.session_state.selected_video
    video_id = selected['video_id']
    frame_id = selected['frame_id']
    timestamp = selected['timestamp']
    
    # Header with back button
    col1, col2 = st.columns([4, 1])
    with col1:
        st.header("🎬 Video Player")
    with col2:
        if st.button("⬅️ Quay lại kết quả", use_container_width=True, type="primary"):
            st.session_state.selected_video = None
            st.rerun()
    
    st.divider()
    
    # Find video path
    video_path = find_video_path(video_id, batch1_dir, batch2_dir)
    
    if video_path and os.path.exists(video_path):
        st.info(f"📹 Video: **{video_id}** | 🎞️ Frame: **{frame_id}** | ⏱️ Timestamp: **{timestamp:.2f}s**")
        
        # Load all keyframes for timeline
        keyframes = load_video_keyframes(video_id, keyframes_base_dir)
        
        # Display video with timestamp
        if timestamp is not None:
            st.video(video_path, start_time=int(timestamp))
        else:
            st.video(video_path)
        
        # VIDEO TIMELINE WITH KEYFRAMES
        if keyframes:
            st.divider()
            st.subheader("🎬 Video Timeline - Keyframes")
            
            # Create timeline slider
            max_timestamp = max([get_frame_timestamp(video_id, kf['frame_id'], csv_mappings) or 0 
                                for kf in keyframes if kf['frame_id'] is not None])
            
            selected_time = st.slider(
                "Tua video đến thời điểm:",
                min_value=0.0,
                max_value=float(max_timestamp),
                value=float(timestamp) if timestamp else 0.0,
                step=1.0,
                format="%.1fs"
            )
            
            # Find keyframes near selected time (within 30 seconds window)
            nearby_keyframes = []
            for kf in keyframes:
                if kf['frame_id'] is not None:
                    kf_timestamp = get_frame_timestamp(video_id, kf['frame_id'], csv_mappings)
                    if kf_timestamp and abs(kf_timestamp - selected_time) <= 30:
                        kf['timestamp'] = kf_timestamp
                        nearby_keyframes.append(kf)
            
            # Sort by timestamp
            nearby_keyframes.sort(key=lambda x: x.get('timestamp', 0))
            
            if nearby_keyframes:
                st.info(f"📍 Hiển thị {len(nearby_keyframes)} keyframes gần thời điểm {selected_time:.1f}s (±30s)")
                
                # Display keyframes in grid
                cols = st.columns(5)
                for idx, kf in enumerate(nearby_keyframes):
                    with cols[idx % 5]:
                        with st.container(border=True):
                            st.caption(f"**Frame {kf['frame_id']}**")
                            st.caption(f"⏱️ {kf['timestamp']:.1f}s")
                            
                            # Display thumbnail
                            if os.path.exists(kf['path']):
                                st.image(kf['path'], use_container_width=True)
                                
                                # Jump to this frame button
                                if st.button("▶️ Xem", key=f"jump_{kf['frame_id']}", use_container_width=True):
                                    st.session_state.selected_video = {
                                        'video_id': video_id,
                                        'frame_id': kf['frame_id'],
                                        'timestamp': kf['timestamp'],
                                        'path': kf['path']
                                    }
                                    st.rerun()
                                
                                # Submit button
                                if st.button("📤 Submit", key=f"submit_timeline_{kf['frame_id']}", use_container_width=True):
                                    dres_config = {
                                        'base_url': dres_base_url,
                                        'session_id': dres_session_id,
                                        'username': dres_username,
                                        'password': dres_password,
                                        'fps': dres_fps
                                    }
                                    success, message = handle_submission(video_id, kf['frame_id'], dres_config)
                                    if success:
                                        st.toast(message, icon="✅")
                                    else:
                                        st.toast(message, icon="❌")
            else:
                st.info("ℹ️ Không có keyframes gần thời điểm này")
            
        st.divider()
            
        # Show the frame image as reference with SUBMIT BUTTON
        frame_path = selected['path']
        if os.path.exists(frame_path):
            st.subheader("🖼️ Frame tham chiếu")
            col1, col2, col3 = st.columns([1, 2, 1])
            with col2:
                st.image(frame_path, caption=f"Frame {frame_id} tại {timestamp:.2f}s", use_container_width=True)
                
                # SUBMIT BUTTON FOR MAIN KEYFRAME
                if st.button("📤 Submit Frame này", key=f"submit_main_{video_id}_{frame_id}", use_container_width=True, type="primary"):
                    dres_config = {
                        'base_url': dres_base_url,
                        'session_id': dres_session_id,
                        'username': dres_username,
                        'password': dres_password,
                        'fps': dres_fps
                    }
                    success, message = handle_submission(video_id, frame_id, dres_config)
                    if success:
                        st.toast(message, icon="✅")
                    else:
                        st.toast(message, icon="❌")
        
        # Display all keyframes of the video (SORTED BY FRAME ID)
        st.divider()
        with st.expander("🎬 Tất cả Keyframes (sắp xếp theo ID)", expanded=False):
            if keyframes:
                st.info(f"📊 Tìm thấy **{len(keyframes)}** keyframes cho video **{video_id}**")
                
                # Display in grid (5 columns)
                cols = st.columns(5)
                for idx, kf_data in enumerate(keyframes):
                    kf_path = kf_data['path']
                    kf_frame_id = kf_data['frame_id']
                    kf_name = kf_data['name']
                    
                    with cols[idx % 5]:
                        with st.container(border=True):
                            if kf_frame_id is not None:
                                st.caption(f"**Frame {kf_frame_id}**")
                            else:
                                st.caption(f"**{kf_name}**")
                            
                            st.image(kf_path, use_container_width=True)
                            
                            # Submit button for keyframe
                            if kf_frame_id is not None:
                                if st.button("📤 Submit", key=f"submit_kf_{video_id}_{idx}", use_container_width=True):
                                    dres_config = {
                                        'base_url': dres_base_url,
                                        'session_id': dres_session_id,
                                        'username': dres_username,
                                        'password': dres_password,
                                        'fps': dres_fps
                                    }
                                    success, message = handle_submission(video_id, kf_frame_id, dres_config)
                                    if success:
                                        st.toast(message, icon="✅")
                                    else:
                                        st.toast(message, icon="❌")
            else:
                st.warning(f"⚠️ Không tìm thấy keyframes cho video **{video_id}**")
                st.info(f"Đường dẫn tìm kiếm: `{Path(keyframes_base_dir) / video_id / 'keyframes'}`")
    else:
        st.error(f"❌ Không tìm thấy video: {video_id}")
        if video_path:
            st.info(f"Đường dẫn tìm kiếm: {video_path}")
        
        if st.button("⬅️ Quay lại", use_container_width=True):
            st.session_state.selected_video = None
            st.rerun()
    
    st.stop()  # Stop rendering here, don't show search interface

# SEARCH INTERFACE MODE
st.header("🔍 Tìm kiếm")

# Dynamic search items
st.subheader("📝 Các điều kiện tìm kiếm")

cols_header = st.columns([3, 1])
with cols_header[1]:
    if st.button("➕ Thêm điều kiện", use_container_width=True):
        st.session_state.search_items.append({
            'type': 'text',
            'id': st.session_state.next_id
        })
        st.session_state.next_id += 1
        st.rerun()

# Render each search item
search_data = []  # Will store processed search data

for idx, item in enumerate(st.session_state.search_items):
    with st.container(border=True):
        cols = st.columns([0.5, 3, 3, 0.5])
        
        with cols[0]:
            st.markdown(f"**#{idx+1}**")
        
        with cols[1]:
            item_type = st.selectbox(
                "Loại",
                ["text", "image"],
                key=f"type_{item['id']}",
                index=0 if item['type'] == 'text' else 1,
                label_visibility="collapsed"
            )
            item['type'] = item_type
        
        with cols[2]:
            if item_type == "text":
                text_input = st.text_area(
                    f"Mô tả #{idx+1}",
                    key=f"text_{item['id']}",
                    height=80,
                    placeholder="Nhập mô tả bằng tiếng Việt hoặc tiếng Anh...",
                    label_visibility="collapsed"
                )
                item['content'] = text_input
            else:
                uploaded_file = st.file_uploader(
                    f"Upload ảnh #{idx+1}",
                    type=['png', 'jpg', 'jpeg', 'webp'],
                    key=f"image_{item['id']}",
                    label_visibility="collapsed"
                )
                item['content'] = uploaded_file
                
                # Preview ảnh ngay khi upload
                if uploaded_file:
                    try:
                        image = Image.open(uploaded_file)
                        st.image(image, caption=f"Ảnh {idx+1} ({image.size[0]}x{image.size[1]} px)", width=200)
                    except Exception as e:
                        st.error(f"❌ Lỗi hiển thị ảnh: {e}")
        
        with cols[3]:
            if len(st.session_state.search_items) > 1:
                if st.button("❌", key=f"remove_{item['id']}", use_container_width=True):
                    st.session_state.search_items.pop(idx)
                    st.rerun()

# Search settings
st.divider()
cols_settings = st.columns([2, 2, 1])
with cols_settings[0]:
    search_method = st.radio(
        "Phương thức kết hợp:",
        ["temporal", "intersection"],
        format_func=lambda x: "Tuần tự (Temporal)" if x == "temporal" else "Giao nhau (Tất cả phải khớp)",
        help="Temporal: Tìm kiếm tuần tự theo thời gian. Intersection: Chỉ hiển thị kết quả khớp tất cả điều kiện."
    )

with cols_settings[1]:
    top_k = st.number_input("Số kết quả hiển thị:", min_value=5, max_value=200, value=200, step=5)

with cols_settings[2]:
    search_btn = st.button("🚀 Tìm kiếm", type="primary", use_container_width=True)

# Execute search
if search_btn:
    # Validate inputs
    has_valid_input = False
    
    # Check search items
    for item in st.session_state.search_items:
        if item['type'] == 'text' and item.get('content', '').strip():
            has_valid_input = True
            break
        elif item['type'] == 'image' and item.get('content') is not None:
            has_valid_input = True
            break
    
    if not has_valid_input:
        st.warning("⚠️ Vui lòng nhập ít nhất một điều kiện tìm kiếm!")
    else:
        start_time = time.time()
        all_results = []
        translation_info = []  # Store translation info to display
        
        with st.spinner("🔄 Đang tìm kiếm..."):
            # Process each search item
            for idx, item in enumerate(st.session_state.search_items):
                if item['type'] == 'text':
                    text = item.get('content', '').strip()
                    if not text:
                        continue
                    
                    # Dịch nếu được bật
                    translated_text = text
                    was_translated = False
                    
                    if enable_translation:
                        translated_text, was_translated = translate_text(text)
                        if was_translated and translated_text != text:
                            translation_info.append({
                                'index': idx + 1,
                                'original': text,
                                'translated': translated_text
                            })
                    
                    # Encode and search với text đã dịch
                    vec = encode_text(translated_text)
                    results = query_milvus(vec, limit=200)
                    all_results.append(results)
                    
                elif item['type'] == 'image':
                    uploaded_file = item.get('content')
                    if uploaded_file is None:
                        continue
                    
                    # Load and encode image
                    image = Image.open(uploaded_file).convert('RGB')
                    vec = encode_image(image)
                    results = query_milvus(vec, limit=200)
                    all_results.append(results)
        
        # Display translation info
        if translation_info:
            st.success("🌐 Đã dịch các query sau:")
            for info in translation_info:
                with st.expander(f"Query #{info['index']}", expanded=True):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown("**Tiếng Việt (gốc):**")
                        st.info(info['original'])
                    with col2:
                        st.markdown("**Tiếng Anh (đã dịch):**")
                        st.success(info['translated'])
        
        # Combine results
        if all_results:
            final_results = combine_results(all_results, method=search_method)
        else:
            final_results = []
        
        end_time = time.time()
        
        # Save results to session state
        st.session_state.search_results = final_results
        st.session_state.search_time = end_time - start_time

# Display results from session state
if st.session_state.search_results is not None:
    final_results = st.session_state.search_results
    search_time = st.session_state.search_time
    
    st.success(f"✅ Tìm thấy {len(final_results)} kết quả trong {search_time:.2f}s")
        
    if final_results:
        display_results = final_results[:top_k]
        
        # Grid layout
        cols = st.columns(4)
        for idx, item in enumerate(display_results):
            # Normalize item
            if isinstance(item, dict):
                entity = item.get('entity', item)
                score = item.get('distance', 0)
            else:
                entity = getattr(item, 'entity', {})
                score = getattr(item, 'score', 0)

            path = entity.get('filepath', '') if isinstance(entity, dict) else getattr(entity, 'filepath', '')
            frame_id = entity.get('frame_id', 'N/A') if isinstance(entity, dict) else getattr(entity, 'frame_id', 'N/A')
            video_id = entity.get('video_id', 'N/A') if isinstance(entity, dict) else getattr(entity, 'video_id', 'N/A')
            
            # Get timestamp
            timestamp = get_frame_timestamp(video_id, frame_id, csv_mappings)
            
            with cols[idx % 4]:
                with st.container(border=True):
                    st.caption(f"**#{idx+1}** - Score: {score:.4f}")
                    st.text(f"📹 {video_id}\n🎞️ Frame: {frame_id}")
                    
                    if timestamp is not None:
                        st.text(f"⏱️ {timestamp:.2f}s")
                    else:
                        st.text(f"⏱️ N/A")
                    
                    # Display image
                    if os.path.exists(path):
                        try:
                            image = Image.open(path)
                            st.image(image, use_container_width=True)
                            
                            # Button to play video
                            if st.button(f"▶️ Xem video", key=f"play_{idx}", use_container_width=True):
                                st.session_state.selected_video = {
                                    'video_id': video_id,
                                    'frame_id': frame_id,
                                    'timestamp': timestamp,
                                    'path': path
                                }
                                st.rerun()
                            
                            # Submit button
                            if st.button(f"📤 Submit", key=f"submit_{idx}", use_container_width=True):
                                dres_config = {
                                    'base_url': dres_base_url,
                                    'session_id': dres_session_id,
                                    'username': dres_username,
                                    'password': dres_password,
                                    'fps': dres_fps
                                }
                                success, message = handle_submission(video_id, frame_id, dres_config)
                                if success:
                                    st.toast(message, icon="✅")
                                else:
                                    st.toast(message, icon="❌")
                                
                        except Exception as e:
                            st.error(f"❌ Lỗi: {e}")
                    else:
                        st.warning(f"⚠️ File không tồn tại")
    else:
        st.info("ℹ️ Không tìm thấy kết quả phù hợp.")
