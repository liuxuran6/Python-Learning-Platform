# A3 · 基于大模型的个性化 Python 学习多智能体系统

面向 Python 编程学习者的个性化学习平台：通过**学习者画像 + 6 个 AI 智能体协作**，自动出题、智能辅导、规划学习路径，学习过程做成**闯关游戏**（学→练→战三段式）。

> 比赛：A3-基于大模型的个性化资源生成与学习多智能体系统开发（主办：科大讯飞）

## 目录结构

```
.
├── backend/               # FastAPI 后端（Python）
│   ├── agents/            #   6 个智能体（辅导员、出题官、规划师、推荐官、游戏主持人、画像官）
│   ├── api/               #   HTTP 接口层
│   ├── knowledge/         #   数据访问层（图谱、题库、视频库、画像）
│   ├── rag/               #   RAG 教材语义检索（向量库 + embedding）
│   ├── models/            #   数据库模型（SQLAlchemy + SQLite）
│   ├── data_init/         #   数据初始化脚本（题库、讲解、视频导入）
│   └── data/              #   SQLite 数据库 + Chroma 向量缓存（RAG）
├── frontend/              # Next.js 前端（TypeScript + React）
│   └── src/
│       ├── app/           #   页面（地图、关卡、图谱、周测、错题本、报告、设置）
│       ├── components/    #   通用组件（聊天框、侧边栏、知识图谱可视化）
│       └── workers/       #   Pyodide Web Worker（浏览器端运行 Python）
├── 资料/                   # 教材 PDF（RAG 检索源）
├── docker-compose.yml     # Docker 一键部署（Neo4j + Backend + Frontend + Nginx）
├── nginx.conf
└── 方案.md                # 项目方案文档
```

## 技术栈

| 层 | 技术 |
|---|---|
| 后端框架 | Python + FastAPI |
| 数据库 | SQLite（通过 SQLAlchemy ORM） |
| 知识图谱 | Neo4j（生产）/ 内存字典（降级） |
| 智能体编排 | LangGraph（StateGraph + SqliteCheckpointer） |
| 向量检索 | ChromaDB / 内存向量索引（OpenAI 兼容 embedding） |
| 大模型 | OpenAI 兼容协议（DeepSeek / 讯飞星火 / 火山方舟 等） |
| 前端框架 | Next.js 16 + React 19 + TypeScript |
| 代码编辑器 | Monaco Editor |
| 在线 Python | Pyodide（浏览器端 WebAssembly，不用装 Python） |
| 可视化 | D3.js（力导向图） |
| 部署 | Docker Compose + Nginx |

## 系统亮点

- **6 智能体协同**：辅导员（前台）+ 出题官/规划师/推荐官/游戏主持人/画像官（后台），多智能体对话时实时展示思考过程
- **智慧知识图谱**：13 大知识点 + 49 子知识点，标注难度/类型/考频，前端 D3 力导向图可视化
- **学→练→战三段式闯关**：学（视频+讲解）、练（出题+辅导）、战（Boss 代码挑战/选择题），通过后解锁下一关
- **动态学习画像**：入学诊断 + 每周小测，画像自动更新，学习路径按薄弱点调整
- **RAG 教材问答**：基于教材 PDF 的向量语义检索，自由提问即答（火山方舟 embedding）
- **在线代码实操**：浏览器端 Pyodide 运行 Python，代码题 real 判定

## 部署前你要准备

### 1) LLM API Key（必需）

系统依赖大模型做意图识别、题目讲解、辅导回答。兼容 OpenAI 协议的服务都可以：

| 服务 | 获取方法 | 备注 |
|---|---|---|
| **DeepSeek**（推荐） | [platform.deepseek.com](https://platform.deepseek.com) → API Keys | 便宜、质量好 |
| 讯飞星火 | [xinghuo.xfyun.cn](https://xinghuo.xfyun.cn) → 控制台 | 比赛主办方支持 |
| 火山方舟 | [console.volcengine.com/ark](https://console.volcengine.com/ark) | 同上 |

### 2) Embedding API Key（可选）

用于 RAG 教材问答。不配不影响系统运行（自由问答降级为纯 LLM 回答，无教材检索）。

推荐**火山方舟**的 `doubao-embedding-vision`（或因其他原因另外申请同类服务）。

### 3) Neo4j（可选）

Docker Compose 会自动启动 Neo4j 容器。不需要手动安装。

### 4) Docker Desktop（推荐部署方式）

- Windows：[下载 Docker Desktop](https://www.docker.com/products/docker-desktop/)
- 安装后可能需要配国内镜像源（Docker Engine 配置里加 `https://docker.m.daocloud.io` 等）

---

## 方式一：Docker Compose 一键部署（推荐）

```bash
# 1. 配置密钥
cp backend/.env.example backend/.env
# 编辑 backend/.env，至少填入 LLM_API_KEY（如 DeepSeek 的 key）

# 2. 启动全部服务（首次会拉取镜像，约 3-5 分钟）
docker compose up -d

# 3. 等待所有容器 healthy
docker compose ps

# 4. 初始化 Neo4j 知识图谱（仅首次）
docker exec a3-backend python -m data_init.build_kg --clear

# 5. 打开浏览器
#    前端：http://localhost
#    Neo4j Browser：http://localhost:7474 (neo4j / password)
#    后端文档：http://localhost:8000/docs
```

**停止服务**：`docker compose stop`（保留数据）  
**完全删除**：`docker compose down -v`（清数据）

---

## 方式二：本地开发运行

### 后端

```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install -r requirements.txt

# 配置密钥
cp .env.example .env
# 编辑 .env，填入 LLM_API_KEY（必须）和 EMBEDDING_API_KEY（可选）

# 初始化数据库（仅首次）
python -m data_init.seed_data    # 导入题库 + 讲解 + 视频 + 关卡模板

# 可选：启用 Neo4j（需要 Docker 启动 neo4j 服务）
# docker compose up -d neo4j
# 并在 .env 中设 GRAPH_BACKEND=neo4j
# python -m data_init.build_kg --clear

# 启动
python main.py
# 服务运行在 http://localhost:8000
```

### 前端

```bash
cd frontend
npm install           # 首次安装依赖（约 2 分钟）
npm run dev           # 开发模式
# 打开 http://localhost:3000
```

> **注意**：前后端都启动后，前端默认连接 `http://localhost:8000/api`。如果后端换了端口，在 [frontend/src/lib/api.ts](frontend/src/lib/api.ts) 第 1 行改 `API_BASE`。

---

## 环境变量说明

| 变量 | 作用 | 是否必须 |
|---|---|---|
| `LLM_BASE_URL` | LLM 服务地址（OpenAI 兼容） | ✅ 是 |
| `LLM_API_KEY` | LLM API Key | ✅ 是 |
| `LLM_MODEL` | 模型名称 | 是（有默认值） |
| `EMBEDDING_BASE_URL` | Embedding 服务地址 | 否 |
| `EMBEDDING_API_KEY` | Embedding API Key | 否（不配则降级为纯 LLM） |
| `EMBEDDING_MODEL` | Embedding 模型名称 | 否 |
| `GRAPH_BACKEND` | 知识图谱后端：`dict`（内存）或 `neo4j`（图数据库） | 否（默认 dict） |
| `NEO4J_URI` / `NEO4J_USER` / `NEO4J_PASSWORD` | Neo4j 连接信息 | 仅 `GRAPH_BACKEND=neo4j` 时需要 |

---

## 功能验收清单

部署完成后，按以下顺序验收：

### 基础功能
- [ ] 打开 http://localhost → 见到学习地图主页，有 17 个蛇形排列的关卡图标
- [ ] 没有做诊断时顶部有"先做个 5 题小测"横幅 → 点进去答 5 题 → 提交 → 返回首页，看到第一关 unlocked
- [ ] 点第一关图标 → 进入**学阶段**页，看到文字讲解 + 代码示例 + **B 站视频卡片**（粉色卡片带 📺 图标可点）
- [ ] 点"开始练习" → 3 道选择题，选 A/B/C/D 按钮提交 → 查看解析
- [ ] 点"挑战 Boss" → 进入 Boss 页（选择题展现"第 X/3 招"进度，正确率 ≥ 2/3 击败）
- [ ] Boss 通过 → 返回首页，第一关变 ✅，第二关已解锁

### AI 智能体协同（聊天窗）
- [ ] 首页右侧聊天框输入"给我出个题" → 展示 trace 折叠面板（辅导员·加载上下文 → 辅导员·意图识别 → …）
- [ ] 聊天里出的题带有 **A/B/C/D 可点按钮**
- [ ] 点按钮直接提交答案，得到反馈

### 知识图谱
- [ ] 侧边栏 → 知识图谱 → 看到 **62 个节点 + 3 种颜色的边**（前后序灰色实线、横向相关紫色虚线、包含浅色粗线）
- [ ] 大节点带粗字、子节点小字、悬停显示 tooltip（难度/类型/描述）
- [ ] 拖拽节点可调整布局，滚轮缩放

### 其他页面
- [ ] 侧边栏 → 学习报告 → 显示掌握度、徽章、本周 vs 上周对比
- [ ] 侧边栏 → 周测评 → 答 5 题 → 提交后展开"周报"面板（得分、薄弱点、隐藏关卡）
- [ ] 侧边栏 → 错题本 → 显示答错的题目，正确答案高亮，可按知识点筛选

### RAG 教材问答
- [ ] 聊天窗问一个超纲问题（如"Python 中列表和元组有什么区别"）
  - 如果配了 Embedding Key → 回答基于教材内容，可能引用教材原话
  - 如果没配 → 纯 LLM 回答

### 设置
- [ ] 侧边栏 → 设置 → 能看到 LLM 配置（当前 base_url、model、key 掩码）
- [ ] 修改 base_url / model / key 后点"保存配置" → 后端即时生效
- [ ] 点"测试连接" → 展示延迟和回复

---

## 常见问题

### Q：启动报 `node:child_process` 错误
Docker 部署不会遇到。本地 `npm run dev` 遇到的话确认 `node_modules` 已安装，`next.config.ts` 里有 webpack IgnorePlugin 配置处理 pyodide 的 Node 引用。

### Q：学阶段页的视频卡片看不到
确认后端已启动，`data/app.db` 里有 videos 表的数据（库内 43 条视频）。如果没有，运行 `python -m data_init.seed_data` 初始化。

### Q：Boss 页的代码编辑器一直显示"Python 加载中"
Pyodide 首次从 CDN 下载约 12MB 的 Python 运行时，需要 10-30 秒。加载完成后按钮从灰色变为可点击。如果一直不行，刷新页面。

### Q：聊天 AI 没回复
检查两处：
1. `backend/.env` 里 `LLM_API_KEY` 是否已填非空值
2. 后端终端是否有报错（通常是 key 无效或额度用完）

### Q：怎么进入已完成关卡复习
首页地图上**点已通关（✅）的关卡** → 学阶段页顶部出现绿色复习 banner，点"再练一次"或"再战 Boss"即可重新做题，不影响进度。

### Q：知识图谱只有一条线，不是网
确认 Neo4j 容器是 healthy 的（`docker compose ps`），并已运行 `build_kg --clear` 初始化。如果还是线状，看 `backend/.env` 里 `GRAPH_BACKEND` 是否为 `neo4j`。

---

## 开发者注意事项

- `backend/.env` 已在 `.gitignore`，**不要提交到 Git**
- `backend/data/app.db` 包含所有初始化数据（题库、教程、视频），**可以提交**以便别人开箱即用
- `backend/data/chroma/mem_vectors.json`（28MB）是 RAG 向量缓存，提交与否取决于你
- 数据库结构有变动时，删 `backend/data/app.db` 重新 `seed_data` 即可重建
- Windows 下 Python 路径避免中文目录
