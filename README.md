# 🎬 Video Keyframe Search Engine

A complete pipeline for **extracting video keyframes**, **generating embeddings**, **indexing to Milvus vector database**, and **semantic search via Streamlit UI**.

---

## 📋 Table of Contents

- [Features](#-features)
- [System Architecture](#-system-architecture)
- [Installation](#-installation)
- [Pipeline](#-pipeline)
  - [Step 1: Keyframe Extraction](#step-1-keyframe-extraction)
  - [Step 2: Generate Embeddings](#step-2-generate-embeddings)
  - [Step 3: Upload to Milvus](#step-3-upload-to-milvus)
  - [Step 4: Run Streamlit App](#step-4-run-streamlit-app)
- [Troubleshooting](#-troubleshooting)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| **OpenCLIP-based Keyframe Extraction** | Intelligent frame selection using cosine similarity filtering |
| **Milvus Vector Database** | HNSW indexing with 1024-dim embeddings for fast retrieval |
| **Video Timeline Scrubbing** | Navigate videos with interactive keyframe timeline |
| **Direct Frame Submission** | Submit keyframes directly from search results or timeline |
| **Vietnamese→English Translation** | Auto-translate queries for better search |
| **Image-based Search** | Upload images to find similar video frames |

---

## 🏗️ System Architecture

```mermaid
graph TD
    A[📹 Video Files] -->|2gpu-l11-15.ipynb| B[🖼️ Keyframe Images + Map CSVs]
    B -->|embedding.ipynb| C[📦 Embeddings JSONL]
    C -->|upload_embedding.py| D[🗄️ Milvus Collection]
    D --> E[🔍 Streamlit App]
    E --> F[📤 Submit Results]
```

---

## �️ Installation

### 1. Clone và tạo môi trường

```bash
git clone <repository-url>
cd CS336

# Tạo virtual environment
python -m venv venv
.\venv\Scripts\activate   # Windows
source venv/bin/activate  # Linux/Mac
```

### 2. Cài đặt thư viện

```bash
# Thư viện cho keyframe extraction & embedding (chạy trên Kaggle)
pip install open_clip_torch torch torchvision opencv-python pillow tqdm

# Thư viện cho upload embedding
pip install pymilvus

# Thư viện cho Streamlit app
pip install streamlit open_clip_torch torch pymilvus pillow numpy pandas googletrans==4.0.0-rc1
```

### 3. Khởi động Milvus với Docker

```bash
cd database
docker compose up -d

# Kiểm tra status
docker compose ps
```

**Kiểm tra kết nối Milvus:**
```python
from pymilvus import connections, utility
connections.connect("default", host="127.0.0.1", port="19530")
print("Connected:", utility.get_server_version())
```

---

## 📖 Pipeline

### Step 1: Keyframe Extraction

**File:** `database/2gpu-l11-15.ipynb`  
**Môi trường:** Kaggle Notebook với 2 GPU T4

Notebook này trích xuất keyframes từ video sử dụng OpenCLIP để so sánh độ tương đồng giữa các frame.

**Cấu hình chính:**
```python
INPUT_FOLDER = "/kaggle/input/l11l12"      # Thư mục chứa video
OUTPUT_BASE = "/kaggle/working/data-keyframes"  # Output keyframes
CLIP_THRESHOLD = 0.93                      # Ngưỡng similarity (thấp hơn = nhiều keyframes hơn)
SKIP_FRAMES = 5                            # Bỏ qua mỗi N frames
BATCH_SIZE = 128                           # Batch size cho GPU T4
RESIZE_FACTOR = 0.5                        # Resize ảnh để tiết kiệm dung lượng
WEBP_QUALITY = 80                          # Chất lượng ảnh webp
```

**Cách sử dụng:**
1. Upload video lên Kaggle dataset
2. Thay đổi `INPUT_FOLDER` trỏ đến dataset
3. Chỉnh `video_files = video_files[125:149]` để chọn video cần xử lý
4. Run notebook

**Output:**
```
data-keyframes/
├── maps/
│   ├── L15_V009_map.csv    # Frame ID → Timestamp mapping
│   └── L15_V010_map.csv
├── L15_V009/
│   └── keyframes/
│       ├── keyframe_150.webp
│       └── keyframe_300.webp
└── L15_V010/
    └── keyframes/...
```

---

### Step 2: Generate Embeddings

**File:** `database/embedding.ipynb`  
**Môi trường:** Kaggle Notebook với 2 GPU T4

Notebook này tạo embeddings cho tất cả keyframes đã trích xuất.

**Cách sử dụng:**
1. Upload folder keyframes lên Kaggle dataset
2. Thay đổi đường dẫn `root`:
   ```python
   root = Path("/kaggle/input/your-keyframes-dataset")
   ```
3. Thay đổi tên output file:
   ```python
   merge_jsonl([out0, out1], "embeddings_L20-V13-19.jsonl")
   ```
4. Run notebook

**Output:** File `embeddings_*.jsonl` với format:
```json
{"video_id": "L15_V009", "frame_id": 150, "embedding": [0.012, -0.034, ...]}
{"video_id": "L15_V009", "frame_id": 300, "embedding": [0.008, -0.021, ...]}
```

---

### Step 3: Upload to Milvus

**File:** `database/upload_embedding.py`

Script này upload embeddings từ file JSONL lên Milvus database.

**Chuẩn bị:**
1. Khởi động Milvus: `docker compose up -d`
2. Tạo collection (nếu chưa có): sử dụng `database/create_collection.py`
3. Merge các file JSONL thành `merged_embeddings.jsonl`

**Chỉnh sửa file `upload_embedding.py`:**
```python
connections.connect(host="localhost", port="19530")
collection = Collection("CS336")  # Tên collection

with open("merged_embeddings.jsonl", "r", encoding="utf-8") as f:
    # ...
```

**Chạy upload:**
```bash
cd database
python upload_embedding.py
```

---

### Step 4: Run Streamlit App

**File:** `streamlit_app_v3.py`

Ứng dụng web để tìm kiếm video dựa trên text hoặc hình ảnh.

**Cấu hình trong sidebar:**
- **Milvus Host/Port:** Kết nối đến Milvus (mặc định: localhost:19530)
- **Collection Name:** Tên collection chứa embeddings (mặc định: CS336)
- **Maps Directory:** Thư mục chứa file CSV mapping frame→timestamp
- **Keyframes Base Directory:** Thư mục chứa keyframes để hiển thị
- **Video Directories:** Thư mục chứa video gốc để playback

**Chạy ứng dụng:**
```bash
streamlit run streamlit_app_v3.py
```

**Tính năng V3:**
- ✅ Dịch tự động Việt→Anh cho query
- ✅ Tìm kiếm bằng ảnh (upload image)
- ✅ Video timeline với keyframes ±30s
- ✅ Submit frame trực tiếp từ timeline
- ✅ Gallery keyframes sắp xếp theo Frame ID

---

## ⚠️ Troubleshooting

| Issue | Solution |
|-------|----------|
| `CUDA out of memory` | Giảm `BATCH_SIZE` trong notebook |
| `Connection refused (Milvus)` | Kiểm tra Docker: `docker compose ps` |
| `Collection not found` | Chạy `create_collection.py` trước |
| `googletrans error` | Cài `pip install googletrans==4.0.0-rc1` |
| Port 19530 đã dùng | Đổi port trong `docker-compose.yml` |

---

## 📚 Resources

- [Milvus Documentation](https://milvus.io/docs)
- [OpenCLIP GitHub](https://github.com/mlfoundations/open_clip)
- [Streamlit Documentation](https://docs.streamlit.io)

---

## 📊 Version Comparison

| Feature | V2 | V3 |
|---------|:--:|:--:|
| Submit button for main keyframe | ❌ | ✅ |
| Gallery sorted by ID | ❌ | ✅ |
| Video timeline scrubbing | ❌ | ✅ |
| Keyframes by timestamp | ❌ | ✅ |
| Vietnamese→English translation | ✅ | ✅ |
| Image search | ✅ | ✅ |
| Video playback | ✅ | ✅ |
