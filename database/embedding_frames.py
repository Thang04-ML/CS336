#!/usr/bin/env python3
from pathlib import Path
import json
import torch
from PIL import Image
import open_clip
from tqdm import tqdm

def encode_image(model, preprocess, path, device):
    img = Image.open(path).convert("RGB")
    img_t = preprocess(img).unsqueeze(0).to(device)
    with torch.no_grad():
        emb = model.encode_image(img_t)[0].cpu().tolist()
    return emb

def main():
    # ===============================
    # CẤU HÌNH
    # ===============================
    root = Path("D:/Data/L0L5_0_10")  # thư mục dataset
    out_path = "embeddings.jsonl"

    model_name = "ViT-H-14-378-quickgelu"
    pretrained = "dfn5b"

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model, _, preprocess = open_clip.create_model_and_transforms(model_name, pretrained=pretrained)
    model = model.to(device).eval()

    # Lấy toàn bộ keyframe file
    all_paths = sorted(root.glob("**/keyframes/*.webp"))

    with open(out_path, "w", encoding="utf-8") as f:
        for idx, path in tqdm(enumerate(all_paths), total=len(all_paths)):
            try:
                video_id = path.parent.parent.name
                try:
                    frame_id = int(path.stem.replace("keyframe_", ""))
                except:
                    frame_id = idx

                emb = encode_image(model, preprocess, path, device)

                record = {
                    "video_id": video_id,
                    "frame_id": frame_id,
                    "embedding": emb
                }

                f.write(json.dumps(record) + "\n")

            except Exception as e:
                print("Error:", e)

    print("Done. Saved to", out_path)

if __name__ == "__main__":
    main()
