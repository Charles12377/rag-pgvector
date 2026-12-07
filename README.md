# rag-pgvector

用 **PostgreSQL 一个数据库同时承担向量检索与关键词检索**，搭建 RAG 多路召回（Vector + Keyword）的实验环境。全部跑在 Docker 里，一条命令拉起，不污染本机数据库。

## 为什么用 PostgreSQL 做 RAG 检索

多数 RAG Demo 会把向量放向量库、文本放全文检索库，两套系统要同步、要维护。PostgreSQL 用两个扩展就能把两路召回收进同一个库、同一张表：

| 扩展 | 作用 | 检索能力 |
| --- | --- | --- |
| `vector`（pgvector） | 提供 `vector` 类型与向量索引 | 语义相似度检索（余弦 / L2 / 内积） |
| `pg_trgm` | 三元组字符串相似度 | 关键词模糊匹配、拼写容错 |

同一份数据、同一个事务里同时做语义召回与字面召回，再做分数融合 + 重排，就是多路检索 RAG 的核心链路。

## 环境

| 项 | 值 |
| --- | --- |
| 镜像 | `pgvector/pgvector:pg16`（PostgreSQL 16，内置 pgvector） |
| 容器名 | `pgvector-dev` |
| 宿主机端口 | `5433` → 容器 `5432` |
| 数据库 / 用户 | `ragdb` / `postgres` |
| 扩展版本 | `vector 0.8.7`、`pg_trgm 1.6` |

## 文件说明

| 文件 | 作用 |
| --- | --- |
| `docker-compose.yml` | 定义 PostgreSQL 容器：端口映射、账号密码、数据卷、初始化脚本挂载 |
| `init.sql` | 容器首次初始化时自动创建 `vector` 与 `pg_trgm` 扩展 |
| `1.sql` | 检索实验 SQL（建表、造数据、向量与模糊检索、索引） |

## 启动

```bash
docker compose up -d
docker compose logs -f postgres   # 看到 ready to accept connections 即就绪
```

连接验证：

```bash
docker exec -it pgvector-dev psql -U postgres -d ragdb
```

```sql
SELECT extname, extversion FROM pg_extension WHERE extname IN ('vector','pg_trgm');
```

## 实验计划

1. **向量基础**：建 `vector(n)` 列，插入嵌入向量，用 `<=>`（余弦距离）、`<->`（L2 距离）、`<#>`（内积）排序取 Top-K。
2. **向量索引**：`ivfflat` 与 `hnsw` 两种索引的建法与参数（`lists` / `m`、`ef_construction`），对比有索引与全表扫描的结果一致性与耗时。
3. **三元组检索**：`show_trgm()` 观察字符串切分，`similarity()` 打分，`%` 相似度阈值匹配，`gin_trgm_ops` 索引加速。
4. **多路召回**：同一批文档分别走向量检索与 `pg_trgm` 检索，各取 Top-N。
5. **融合重排**：用 RRF（Reciprocal Rank Fusion）或加权归一化把两路结果合并为最终排序。

## 踩坑记录

- **端口冲突**：宿主机若已装原生 PostgreSQL 并占用 `5432`，容器必须换端口（本项目用 `5433`），否则客户端连上的是本机库，`CREATE EXTENSION vector` 会直接报 `extension "vector" is not available`。
- **扩展按库安装**：`vector` 与 `pg_trgm` 是数据库级对象，要在 `ragdb` 里创建；连到 `postgres` 系统库执行不会生效。
- **init.sql 只跑一次**：挂载到 `docker-entrypoint-initdb.d` 的脚本仅在数据目录为空的首次启动时执行，改完脚本需 `docker compose down -v` 重建数据卷才生效。
- **compose 文件名**：必须使用 ASCII 连字符 `docker-compose.yml`，从网页复制时容易带进全角或 U+2011 连字符，`docker compose` 会读不到配置。
- **向量维度**：插入向量的维度必须与列定义 `vector(n)` 严格一致。

## 后续

- 把 `1.sql` 的实验脚本补齐并分段编号
- 加一个 Python 脚本，用 `psycopg` 读取真实文档、调用嵌入模型写入向量，跑通"入库 → 双路召回 → RRF 融合"全流程

## 参考

- pgvector 官方文档：https://github.com/pgvector/pgvector
- PostgreSQL `pg_trgm`：https://www.postgresql.org/docs/current/pgtrgm.html