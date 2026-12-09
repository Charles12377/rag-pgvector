-- 开启扩展
CREATE EXTENSION IF NOT EXISTS vector;

-- 删掉旧表
DROP TABLE IF EXISTS docs CASCADE;
DROP TABLE IF EXISTS docs_chunks CASCADE;

-- 新建表（适配 512 维，加上唯一约束，解决 ON CONFLICT）
CREATE TABLE docs (
    id bigserial PRIMARY KEY,
    file_name text NOT NULL UNIQUE,
    create_time timestamp DEFAULT current_timestamp
);

CREATE TABLE docs_chunks (
    id bigserial PRIMARY KEY,
    doc_id bigint REFERENCES docs(id),
    chunk_text text NOT NULL,
    embedding vector(512)
);

-- 向量索引
CREATE INDEX ON docs_chunks USING hnsw (embedding vector_cosine_ops);

-- 再执行刚才修正后的匹配函数
CREATE OR REPLACE FUNCTION match_chunk(
    query_embedding vector(512),
    similarity_threshold FLOAT,
    top_k int,
    min_content_len int
)
RETURNS TABLE (chunk_id BIGINT, content text, similarity FLOAT)
LANGUAGE plpgsql
AS $$
BEGIN
RETURN query
SELECT
    dc.id AS chunk_id,
    dc.chunk_text AS content,
    1 - (dc.embedding <=> query_embedding) AS similarity
FROM docs_chunks dc
WHERE length(dc.chunk_text) >= min_content_len
  AND 1 - (dc.embedding <=> query_embedding) > similarity_threshold
ORDER BY dc.embedding <=> query_embedding
LIMIT top_k;
END;
$$;

SELECT column_name, udt_name
FROM information_schema.columns
WHERE table_name = 'docs_chunks' AND column_name = 'embedding';
