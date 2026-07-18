# Neo4j 知识图谱部署指南

## 方案 A：Docker Compose（推荐）

```bash
# 在项目根目录
docker compose up -d neo4j
```

启动后访问 http://localhost:7474，用 neo4j/password 登录。

初始化知识图谱数据：

```bash
cd backend
set GRAPH_BACKEND=neo4j
python -m data_init.build_kg --clear
```

## 方案 B：本地安装 Neo4j

1. 下载 [Neo4j Desktop](https://neo4j.com/download/) 或 [Neo4j Community Server](https://neo4j.com/download-center/#community)
2. 创建数据库，设置密码为 `password`（或修改 `backend/.env` 中的 NEO4J_PASSWORD）
3. 启动数据库，确认 Bolt 端口（默认 7687）可访问

## 配置切换

编辑 `backend/.env`：

```env
GRAPH_BACKEND=neo4j        # 从 dict 切换到 neo4j
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password
```

重启后端即可生效。未配置 Neo4j 时，系统自动回退到内存字典模式（`GRAPH_BACKEND=dict`）。
