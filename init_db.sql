--启动向量扩展
CREATE EXTENSION if NOT EXISTS vector;


--文档主表：记录原始文档信息
CREATE TABLE if NOT exists docs (
    id bigserial PRIMARY KEY,
    file_name text NOT NULL UNIQUE,
    create_time TIMESTAMP DEFAULT current_timestamp
);


--文档切片表：存储分段内容+384维向量（对应bge-small模型）
CREATE TABLE if NOT exists doc_chunks(
    id bigserial PRIMARY KEY,
    doc_id BIGINT NOT NULL REFERENCES docs(id) on delete CASCADE,
    content text NOT NULL,
    chunk_index int NOT NULL,
    embedding vector(384) NOT NULL
);


--向量相似度匹配函数（余弦相似度）
CREATE OR REPLACE FUNCTION match_chunk(
    query_embedding vector(384),
    similarity_threshold FLOAT,
    top_k int,
    min_content_len int
)
RETURNS TABLE (chunk_id BIGINT,CONTENT text,similarity FLOAT)
LANGUAGE plpgsql
AS $$
BEGIN
RETURN query 
SELECT
    dc.id AS chunk_id,
    dc.content,
    --余弦距离转相似度：1-距离=相似度，范围0~1，越大越相似
    1-(dc.embedding <=> query_embedding) AS similarity
FROM doc_chunks dc
WHERE length(dc.content) >= min_content_len
    AND 1-(dc.embedding <=> query_embedding) >similarity_threshold
ORDER BY dc.embedding <=>query_embedding
LIMIT top_k;
END;
$$;