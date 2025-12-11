from pymilvus import connections, Collection
import json

def main():
    connections.connect(host="localhost", port="19530")
    collection = Collection("CS336")

    with open("merged_embeddings.jsonl", "r", encoding="utf-8") as f:
        batch = []
        for line in f:
            r = json.loads(line)
            batch.append(r)
            if len(batch) == 500:
                insert_batch(collection, batch)
                batch = []

        if batch:
            insert_batch(collection, batch)

    collection.flush()
    print("Upload done.")

def insert_batch(collection, batch):
    ids = [r["id"] for r in batch]
    paths = [r["filepath"] for r in batch]
    embs = [r["embedding"] for r in batch]
    vids = [r["video_id"] for r in batch]
    frames = [r["frame_id"] for r in batch]

    collection.insert([ids, paths, embs, vids, frames])

if __name__ == "__main__":
    main()
