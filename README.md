# A3 · 基于大模型的个性化 Python 学习多智能体系统

面向 Python 编程学习者的个性化学习平台：通过学习者画像 + 多智能体协作，实现自动出题、智能辅导、路径规划与游戏化闯关。

> 比赛：A3-基于大模型的个性化资源生成与学习多智能体系统开发（主办：科大讯飞）

## 目录结构

```
.
├── backend/          # FastAPI 后端（多智能体、RAG、知识图谱、调度）
├── frontend/         # Next.js 前端
├── docker-compose.yml
├── nginx.conf
├── NEO4J_SETUP.md    # Neo4j 部署说明
└── 方案.md           # 项目方案文档
```

## 技术栈

- **后端**：Python + FastAPI + SQLAlchemy + SQLite + Neo4j + Chroma（向量库）
- **前端**：Next.js + TypeScript
- **LLM**：兼容 OpenAI 协议的 API（DeepSeek / 讯飞星火 / 火山方舟等）

## 快速开始

### 1. 配置环境变量

```bash
cp backend/.env.example backend/.env
# 编辑 backend/.env，填入 LLM_API_KEY 等
```

### 2. 后端

```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate   Linux/Mac: source venv/bin/activate
pip install -r requirements.txt
python main.py
```

### 3. 前端

```bash
cd frontend
npm install
npm run dev
```

### 4. Docker 一键部署

```bash
docker-compose up -d
```

详见 [NEO4J_SETUP.md](NEO4J_SETUP.md) 和 [方案.md](方案.md)。

## 注意

- `backend/.env` 存放真实密钥，已在 `.gitignore` 中，请勿提交
- 首次运行需要执行 `backend/data_init/` 下的种子脚本以初始化数据
