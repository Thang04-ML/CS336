from pymilvus import connections, FieldSchema, CollectionSchema, DataType, Collection
from pymilvus import utility
connections.connect(host="localhost", port="19530")
if utility.has_collection("CS336"):
    utility.drop_collection("CS336")
connections.connect(host="localhost", port="19530")

fields = [
    FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=False),
    FieldSchema(name="filepath", dtype=DataType.VARCHAR, max_length=500),
    FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=1024),
    FieldSchema(name="video_id", dtype=DataType.VARCHAR, max_length=100),
    FieldSchema(name="frame_id", dtype=DataType.INT64),
]

schema = CollectionSchema(fields, description="CS336 embedding store")

collection = Collection("CS336", schema=schema)

collection.create_index(
    field_name="embedding",
    index_params={
        "metric_type": "L2",
        "index_type": "HNSW",
        "params": {"M": 16, "efConstruction": 200},
    },
)

print("DONE")
