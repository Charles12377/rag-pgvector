import os
import psycopg2
from sentence_transformers import SentenceTransformer


#配置项
DB_CONFIG={
    "host":"localhost",
    "port":5433,
    "user":"postgres",
    "password":"121411",
    "database":"rag_db"
}