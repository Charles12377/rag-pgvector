from sentence_transformers import SentenceTransformer

model_path = r"D:\学习文件\GitHub\rag-pgvector\bge-small-zh-v1.5"
model = SentenceTransformer(model_path)
vec = model.encode("测试文本")
print("向量长度：", len(vec))
