-- Active: 1796548175066@@127.0.0.1@5433@ragdb
-- Active: 1796271741587@@127.0.0.1@3307
-- 开启 pgvector 扩展
CREATE EXTENSION IF NOT EXISTS vector;

-- 创建向量表
CREATE TABLE IF NOT EXISTS items (
    id bigint PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    embedding vector(3)
);

-- 插入测试向量
INSERT INTO items (embedding) VALUES
('[0.111,0.2333,0.555]'::vector),
('[0.113,0.2313,0.15]'::vector),
('[1,2,3]'::vector),
('[1.1,2.1,3.1]'::vector),
('[4,5,6]'::vector),
('[0,0,0]'::vector);

-- L2 距离检索（欧氏距离，从小到大，近的在前）
SELECT id, embedding <-> '[1,2,3]' AS l2_dist
FROM items
ORDER BY l2_dist ASC;

--按内积查询
SELECT id,embedding <#> '[1,2,3]' AS inner_prod
FROM itemse
ORDER BY inner_prod DESC;

-- 余弦距离检索
SELECT id, embedding <=> '[1,2,3]' AS cos_dist
FROM items
ORDER BY cos_dist ASC;

--可使用距离函数计算。函数参数需显式指定::vector类型
SELECT 
l2_distance(CAST('[1,2,3]' AS vector), CAST('[1,1,1]' AS vector)) AS l2,
inner_product(CAST('[1,2,3]' AS vector), CAST('[1,1,1]' AS vector)) AS ip,
cosine_distance(CAST('[1,2,3]' AS vector), CAST('[1,1,1]' AS vector)) AS cosine;

--创建索引

--为便于演示索引效果，先补充更多数据
INSERT INTO items (embedding)
SELECT ('['||i||','||(i+1)||','||(i+2)||']')::vector
FROM generate_series(4,200) AS i;

--HNSW索引
--HNSW索引查询速度快，召回率高，但内存占用较大
CREATE INDEX items_hnsw_idx
ON items USING hnsw (embedding vector_l2_ops);

--IVFFLAT索引
--IVFFAT索引内存占用小，适合数据量较大的场景，需通过lists指定聚类中心数
CREATE INDEX items_ivfflat_idx
ON items USING ivfflat(embedding vector_l2_ops)
WITH (lists=10);


--近似最近邻查询
--创建索引后，可按距离排序查询最相似的向量
EXPLAIN
SELECT id,embedding <-> '[100,101,102]' AS distance 
FROM items
ORDER BY distance
LIMIT 5;


--vector_dims函数返回向量的维度
SELECT vector_dims('[1,2,3]'::vector) AS dims;