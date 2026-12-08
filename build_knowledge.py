import os
import psycopg2
import pdfplumber
from sentence_transformers import SentenceTransformer
from config import *


#加载中文Embedding模型（首次运行自动下载，约100MB）
print("正在加载Embedding模型...")
embed_model=SentenceTransformer('BAAI/bge-small-zh-v1.5')


def extract_text_from_pdf(file_path:str) -> str:
    """解析PDF提取纯文本"""
    full_text=""
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            text=page.extract_text()
            if text:
                full_text += text + "\n\n"
    return full_text
"""""""""""""""""""""""""""""""""""""""""""""""""""""""

def split_text(content:str) -> list[str]:
    """简单按段落切片，可升级为语义切片"""
    chunks=[p.strip() for p in content.split("\n\n") if p.strip()]
    return [c for c in chunks if len(c) >= CHUNK_MIN_LEN]


def build_knowledge_base():
    conn=psycopg2.connect(**DB_CONFIG)
    cur=conn.cursor()

    #遍历docs目录下所有md/txt文件
    for filename in os.listdir(DOCS_DIR):
        if not (filename.endswith(".md") or filename.endswith(".txt")):
            continue
        file_path=os.path.join(DOCS_DIR,filename)

        #读取文档内容
        with open(file_path,"r",encoding="utf-8") as f:
            content=f.read()

        #插入文档主记录
        cur.execute(
            "INSERT INTO docs (file_name) VALUES (%s) ON CONFLICT (file_name) DO NOTHING RETURNING id",
            (filename,)
        )
        doc_id_row=cur.fetchone()
        if not doc_id_row:
            #文档已存在，跳过
            print(f"跳过已存在文档：{filename}")
            continue
        doc_id=doc_id_row[0]

        #切片+向量化+批量入库
        chunks=split_text(content)
        for idx,chunk in enumerate(chunks):
            vec=embed_model.encode(chunk,normalize_embeddings=True),tolist()
            cur.execute(
                "INSERT INTO doc_chunks (doc_id,content,chunk_index,embedding) VALUES (%s,%s,%s,%)",
                (doc_id,chunk,idx,str(vec))
            )
        print(f"处理完成：{filename},共{len(chunks)}个切片")

    conn.commit()
    cur.close()
    conn.close()
    print("\n知识库构建完成！")


if __name__=="__main__":
    build_knowledge_base()