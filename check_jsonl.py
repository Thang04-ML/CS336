import json

file_path = "merged_embeddings.jsonl"

with open(file_path, "r", encoding="utf-8") as f:
    for i, line in enumerate(f):
        r = json.loads(line)
        print(f"Line {i} keys:", r.keys())
        if i >= 5:  # chỉ check 5 dòng đầu
            break
