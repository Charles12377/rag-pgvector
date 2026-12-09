import os
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
import psycopg2
import pdfplumber
from sentence_transformers import SentenceTransformer
from config import *


#加载中文Embedding模型（首次运行自动下载，约100MB）
print("正在加载Embedding模型...")
embed_model=SentenceTransformer(r"D:\学习文件\GitHub\rag-pgvector\bge-small-zh-v1.5")


def extract_text_from_pdf(file_path:str) -> str:
    """解析PDF提取纯文本"""
    full_text=""
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            text=page.extract_text()
            if text:
                full_text += text + "\n\n"
    return full_text


def extract_text(file_path:str) -> str:
    """根据文件后缀自动提取文本"""
    ext=os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    elif ext in (".md",".txt"):
        with open (file_path,"r",encoding="utf-8") as f:
            return f.read()
    return ""


def split_text(content:str) -> list[str]:
    """固定字符数+重叠滑动切片"""
    chunks=[]
    start=0
    content_len=len(content)
    while start < content_len:
        end=start+CHUNK_SIZE
        chunk=content[start:end].strip()
        if len(chunk) >= 30:
            chunks.append(chunk)
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks


def main():
    conn=psycopg2.connect(**DB_CONFIG)
    cur=conn.cursor()
    # 用脚本所在目录定位docs，避免在别的目录运行时找不到文件
    base_dir=os.path.dirname(os.path.abspath(__file__))
    docs_dir=os.path.join(base_dir,DOCS_DIR)

    support_exts=(".pdf",".md",".txt")
    file_list=[f for f in os.listdir(docs_dir) if f.lower().endswith(support_exts)]

    if not file_list:
        print("docs文件夹里没有找到支持的文档，请先放入PDF/MD/TXT文件")
        return

    
    for filename in file_list:
        file_path=os.path.join(docs_dir,filename)
        print(f"\n正在处理:{filename}")

        #提取文本
        content=extract_text(file_path)
        if not content.strip():
            print("跳过：未提取到有效文本")
            continue
        
        #插入文档记录(重复文件名跳过)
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
            vec=embed_model.encode(chunk,normalize_embeddings=True).tolist()
            cur.execute(
                "INSERT INTO docs_chunks (doc_id,chunk_text,embedding) VALUES (%s,%s,%s)",
                (doc_id,chunk,str(vec))
            )
        print(f"处理完成：{filename},共{len(chunks)}个切片")

    conn.commit()
    cur.close()
    conn.close()
    print("\n知识库构建完成！")


if __name__=="__main__":
    main()