import os
import torch
import open_clip

from get_keyframes import process_video   # import từ file gốc của bạn


VIDEO_PATH = r"D:\Data\bacth1\mlcv1\Datasets\HCMAI24\updated\videos\batch1\L01_V005.mp4"       # đổi đường dẫn video mỗi lần
OUTPUT_BASE = "./data-keyframes"          # giống code gốc
CLIP_THRESHOLD = 0.93
SKIP_FRAMES = 5
BATCH_SIZE = 64
RESIZE_FACTOR = 0.5
WEBP_QUALITY = 80


def main():
    # chuẩn bị thư mục output
    os.makedirs(OUTPUT_BASE, exist_ok=True)

    # load model 1 lần cho mỗi lần chạy
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model, _, preprocess = open_clip.create_model_and_transforms(
        "ViT-H-14", pretrained="laion2b-s32b-b79k"
    )
    model = model.to(device).eval()

    # tên video
    name = os.path.splitext(os.path.basename(VIDEO_PATH))[0]
    out_dir = os.path.join(OUTPUT_BASE, name)
    maps_dir = os.path.join(OUTPUT_BASE, "maps")

    # tạo output
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(maps_dir, exist_ok=True)

    print(f"Processing {name} ...")

    # chạy xử lý video
    kf = process_video(
        video_path=VIDEO_PATH,
        out_dir=out_dir,
        maps_dir=maps_dir,
        model=model,
        preprocess=preprocess,
        device=device,
        clip_threshold=CLIP_THRESHOLD,
        skip_frames=SKIP_FRAMES,
        batch_size=BATCH_SIZE,
        resize_factor=RESIZE_FACTOR,
        webp_quality=WEBP_QUALITY,
    )

    print(f"Done. Total keyframes: {kf}")


if __name__ == "__main__":
    main()
