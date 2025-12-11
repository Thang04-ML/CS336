import json, glob
from tqdm import tqdm

all_records = []

# Tìm tất cả file .jsonl trong thư mục json_embedding và các subfolder
json_files = sorted(glob.glob("D:/Data/jsonl/**/*.jsonl", recursive=True))
total_files = len(json_files)

current_id = 0

print(f"Tổng số file cần xử lý: {total_files}\n")

for idx, file in enumerate(json_files, start=1):
    print(f"==> Đang xử lý file {idx}/{total_files}: {file}")

    # Đếm tổng số dòng để tqdm hiển thị đúng
    with open(file, "r", encoding="utf-8") as f:
        lines = f.readlines()

    for line in tqdm(lines, desc=f"Đọc dòng trong {file}", unit=" dòng"):
        r = json.loads(line)

        new_r = {
            "id": current_id,
            "filepath": f"D:\\Data\\data-keyframes\\data-keyframes\\{r['video_id']}\\keyframes\\keyframe_{r['frame_id']}.webp",
            "video_id": r["video_id"],
            "frame_id": r["frame_id"],
            "embedding": r["embedding"]
        }
        all_records.append(new_r)
        current_id += 1

print("\nGộp xong — bắt đầu lưu file JSONL ...")

with open("merged_embeddings.jsonl", "w", encoding="utf-8") as f:
    for r in tqdm(all_records, desc="Ghi file", unit=" dòng"):
        f.write(json.dumps(r) + "\n")

print("\nHoàn tất! 🎉")
