#!/usr/bin/env python3
from pathlib import Path
from typing import List, Tuple
import index_milvus  # import tất cả các hàm từ file cũ
from pymilvus import Collection, connections

def get_inserted_keys(collection_name: str, host: str, port: str) -> set:
    connections.connect(host=host, port=port)
    coll = Collection(collection_name)
    coll.load()
    results = coll.query(expr=None, output_fields=["video_id", "frame_id"])
    # trả về set các tuple (video_id, frame_id) đã insert
    return set((r["video_id"], r["frame_id"]) for r in results)

def filter_new_files(all_paths: List[Path], inserted_keys: set) -> List[Path]:
    new_files = []
    for path in all_paths:
        video_id = path.parent.parent.name
        try:
            frame_id = int(path.stem.replace("keyframe_", ""))
        except Exception:
            try:
                frame_id = int(path.stem.split("_")[-1])
            except Exception:
                frame_id = -1
        if (video_id, frame_id) not in inserted_keys:
            new_files.append(path)
    return new_files

def main():
    # ví dụ: args giống file cũ
    root = Path("/data/videos")
    collection_name = "CS336"
    host = "192.168.20.156"
    port = "19530"

    # 1. Lấy tất cả file
    all_paths = sorted(root.glob("**/keyframes/*.webp"))

    # 2. Lấy các file đã insert
    inserted = get_inserted_keys(collection_name, host, port)

    # 3. Lọc các file mới
    new_paths = filter_new_files(all_paths, inserted)
    if not new_paths:
        print("All files already inserted.")
        return

    # 4. Chạy encode_worker từ index_milvus
    indexed_paths = list(enumerate(new_paths))
    device = "cuda:0"  # hoặc lấy từ args
    index_milvus._prepare_encode_cache("ViT-H-14-378-quickgelu", "dfn5b", device)
    index_milvus.encode_worker(
        rank=0,
        world_size=1,
        indexed_paths=indexed_paths,
        device_ids=[0],
        milvus_host=host,
        milvus_port=port,
        collection_name=collection_name,
        batch_size=16,
        flush_interval=2000,
        model_name="ViT-H-14-378-quickgelu",
        pretrained="dfn5b",
        webp_field_names=("id","filepath","embedding","video_id","frame_id")
    )

if __name__ == "__main__":
    main()
