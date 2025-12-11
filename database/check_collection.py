from pymilvus import connections, Collection, utility

connections.connect(host="localhost", port="19530")

print("Collections:", utility.list_collections())

col = Collection("CS336")
print("Total entities:", col.num_entities)

# xem 5 record đầu
col.load()
res = col.query(expr="id >= 0", output_fields=["id", "filepath", "video_id", "frame_id"], limit=5)
print(res)
