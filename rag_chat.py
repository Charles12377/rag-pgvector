import os
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

import psycopg2
from sentence_transformers import SentenceTransformer
from arkruntime import Ark
from config import *


#初始化
print("正在加载模型和连接数据库...")
embed_model=SentenceTransformer(r"D:\学习文件\GitHub\rag-pgvector\bge-small-zh-v1.5")
client=Ark(api_key=ARK_API_KEY,base_url=BASE_URL)


def vector_search(query:str) -> list[str]:
    """向量检索：返回最相关的文档片段"""
    query_vec=embed_model.encode(query,normalize_embeddings=True).tolist()
    conn=psycopg2.connect(**DB_CONFIG)
    cur=conn.cursor()

    cur.execute(
        f"SELECT content FROM match_chunks(%s::vector({VECTOR_DIM}),%s,%s,30)",
        (str(query_vec),SIMILARITY_THRESHOLD,TOP_K)
    )
    results=[row[0] for row in cur.fetchall()]
    cur.close()
    conn.close()
    return results


def generate_answer(query:str,context_docs:list[str]) -> str:
    """调用豆包大模型，基于检索到的文档生成回答"""
    if not context_docs:
        return "知识库中未找到相关内容，请换个问题试试。"

    #拼接RAG提示词，强制模型只基于参考资料回答
    context="\n---\n".join(context_docs)
    prompt=f"""请严格基于以下参考资料回答用户问题，绝对不要编造参考资料里没有的信息。
    如果参考资料中没有相关内容，请直接回答“暂无相关信息”。
    
    参考资料{context}

    用户问题：{query}
    回答：
    """

    resp=client.chat.completions.create(
        model=MODEL_ID,
        messages=[{"role":"user","content":prompt}],
        temperature=0.1,
        max_tokens=800
    )
    return resp.choices[0].message.content


def main():
    print("\n"+"="*60)
    print("本地知识库问答系统(pgvector+豆包大模型)")
    print("输入 exit 退出程序")
    print("="*60)

    while True:
        user_query=input("\n请输入你的问题：")
        if user_query.strip().lower=="exit":
            print("程序退出")
            break

        print("\n正在检索知识库...")
        related_docs=vector_search(user_query)

        print("正在生成回答...")
        answer=generate_answer(user_query,related_docs)

        print("\n"+"-"*60)
        print("回答：")
        print(answer)
        print("-"*60)
        if related_docs:
            print("参考片段：")
            for i,doc in enumerate(related_docs,1):
                print(f"{i}.{doc[:80]}...")
        return("="*60)


if __name__ == "__main__":
    main()