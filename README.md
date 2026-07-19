# A3 · 基于大模型的个性化 Python 学习多智能体系统

面向 Python 编程学习者的个性化学习平台：通过**学习者画像 + 6 个 AI 智能体协作**，自动出题、智能辅导、规划学习路径，学习过程做成**闯关游戏**（学→练→战三段式）。

> 比赛：A3-基于大模型的个性化资源生成与学习多智能体系统开发（主办：科大讯飞）

## 目录结构

```
.
├── backend/               # FastAPI 后端（Python 3.12）
│   ├── agents/            #   6 个智能体（辅导员、出题官、规划师、推荐官、游戏主持人、画像官）
│   ├── api/               #   HTTP 接口层（含 SSE 流式聊天、周测评、错题本、知识图谱、设置等)
│   ├── knowledge/         #   数据访问层（图谱 / 题库 / 视频库 / 画像 / 讲解）
│   ├── rag/               #   RAG 教材语义检索（向量库 + embedding）
│   ├── models/            #   数据库模型（SQLAlchemy + SQLite）
│   ├── data_init/         #   数据初始化脚本（题库、讲解、视频、知识图谱）
│   └── data/              #   SQLite 数据库 + Chroma 向量缓存（已随仓库提供）
├── frontend/              # Next.js 前端（TypeScript + React）
│   └── src/
│       ├── app/           #   页面（地图、关卡、图谱、周测、错题本、报告、设置）
│       ├── components/    #   组件（聊天框、侧边栏、D3 知识图谱可视化）
│       ├── lib/           #   API 客户端 + Markdown 渲染器
│       └── workers/       #   Pyodide Web Worker（浏览器端运行 Python）
├── 资料/                   # 教材 PDF（RAG 检索源，已随仓库提供）
├── docker-compose.yml     # Docker 一键部署（Neo4j + Backend + Frontend + Nginx）
├── nginx.conf
└── 方案.md                # 项目方案文档
```

## 技术栈

| 层 | 技术 |
|---|---|
| 后端框架 | Python 3.12 + FastAPI |
| 数据库 | SQLite（通过 SQLAlchemy ORM） |
| 知识图谱 | Neo4j（推荐）/ 内存字典（降级） |
| 智能体编排 | LangGraph（StateGraph + SqliteCheckpointer） |
| 流式推送 | SSE (Server-Sent Events) 实时展示智能体思考过程 |
| 向量检索 | ChromaDB / 内存向量索引（OpenAI 兼容 embedding） |
| 大模型 | OpenAI 兼容协议（DeepSeek / 讯飞星火 / 火山方舟 等） |
| 前端框架 | Next.js 16 + React 19 + TypeScript |
| 代码编辑器 | Monaco Editor |
| 在线 Python | Pyodide（浏览器端 WebAssembly，不用装 Python） |
| 图谱可视化 | D3.js 力导向图 |
| Markdown | react-markdown + remark-gfm |
| 部署 | Docker Compose + Nginx |

## 系统亮点

- **6 智能体协同**：辅导员（前台）+ 出题官/规划师/推荐官/游戏主持人/画像官（后台），SSE 流式**实时展示每一步智能体调度**（辅导员·意图识别 → 出题官·抽题 → 推荐官·配套视频…）
- **智慧知识图谱**：13 大知识点 + 49 子知识点、48 条前后序 + 49 条横向关联 + 49 条包含关系，Neo4j 存储，前端 D3 力导向图交互（拖拽/缩放/**点击跳转到对应关卡**）
- **学→练→战三段式闯关**：学（讲解+B 站视频卡片）、练（多题连做+讲解按钮）、战（Boss 代码题真实 testcase 判定 / 选择题正确率 ≥ 2/3 击败）
- **已通关关卡复习模式**：点已 ✅ 的关卡进入复习页，"再练一次""再战 Boss" 不影响进度、不重复奖励
- **动态学习画像**：入学诊断 + 每周小测更新画像（掌握度/学习风格/薄弱点），规划师自动为薄弱点插入隐藏强化关
- **RAG 教材问答**：基于《Python 编程：从入门到实践》PDF 的 642 段向量索引，自由提问引用教材原文回答
- **智能视频推荐**：LLM 从固定知识点列表分类问题主题，从 43 条 B 站视频库精准匹配
- **在线代码实操**：浏览器端 Pyodide 运行 Python 代码，Boss 代码题按测试用例真实判定
- **聊天窗交互按钮**：AI 出题时直接显示 A/B/C/D 可点按钮，不用打字提交答案

## 部署前你要准备

### 1) LLM API Key（必需）

系统依赖大模型做意图识别、题目讲解、辅导回答。兼容 OpenAI 协议的服务都可以：

| 服务 | 获取方法 | 备注 |
|---|---|---|
| **DeepSeek**（推荐） | [platform.deepseek.com](https://platform.deepseek.com) → API Keys | 便宜、质量好 |
| 讯飞星火 | [xinghuo.xfyun.cn](https://xinghuo.xfyun.cn) → 控制台 | 比赛主办方支持 |
| 火山方舟 | [console.volcengine.com/ark](https://console.volcengine.com/ark) | 同上 |

### 2) Embedding API Key（可选）

用于 RAG 教材问答和知识点分类。不配不影响系统运行——自由问答会降级为纯 LLM 回答，视频推荐降级为按当前关卡推荐。

推荐**火山方舟**的 `doubao-embedding-vision`（Agent Plan 版本）。

### 3) Docker Desktop（推荐部署方式）

- Windows：[下载 Docker Desktop](https://www.docker.com/products/docker-desktop/)
- 网络问题时配国内镜像源（Docker Engine 配置里加 `https://docker.m.daocloud.io` 等）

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
#    后端 API 文档：http://localhost:8000/docs
```

**停止服务**：`docker compose stop`（保留数据）
**完全删除**：`docker compose down -v`（清数据）

---

## 方式二：本地开发运行

**要求：Python 3.12**（不能用 3.13+，`tokenizers` 没 wheel）

### 后端

```bash
cd backend

# 用 3.12 建 venv（Windows 上确保 py 命令能找到 3.12）
py -3.12 -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate

pip install -r requirements.txt

# 配置密钥
cp .env.example .env       # macOS/Linux
# Windows: copy .env.example .env
# 编辑 .env，填入 LLM_API_KEY（必须）和 EMBEDDING_API_KEY（可选）

# （可选）启用 Neo4j 知识图谱
docker compose up -d neo4j                 # 需要 Docker Desktop 已启动
# 在 .env 中设 GRAPH_BACKEND=neo4j
python -m data_init.build_kg --clear       # 首次灌数据

# 启动后端
python main.py
# 服务运行在 http://localhost:8000
```

**数据库和 RAG 向量缓存已随仓库提供**（`backend/data/app.db`、`backend/data/chroma/`），不需要重新导入题库和构建 RAG 索引。

### 前端

```bash
cd frontend
npm install           # 首次安装依赖（约 2 分钟）
npm run dev           # 开发模式
# 打开 http://localhost:3000
```

前端默认连 `http://localhost:8000/api`。如需修改，编辑 [frontend/src/lib/api.ts](frontend/src/lib/api.ts) 第 1 行。

---

## 环境变量说明

| 变量 | 作用 | 是否必须 |
|---|---|---|
| `LLM_BASE_URL` | LLM 服务地址（OpenAI 兼容） | ✅ 是 |
| `LLM_API_KEY` | LLM API Key | ✅ 是 |
| `LLM_MODEL` | LLM 模型名称 | 是（有默认值） |
| `EMBEDDING_BASE_URL` | Embedding 服务地址 | 否 |
| `EMBEDDING_API_KEY` | Embedding API Key | 否（不配则降级） |
| `EMBEDDING_MODEL` | Embedding 模型名称 | 否 |
| `EMBEDDING_DIM` | 向量维度（火山方舟 2048） | 否 |
| `GRAPH_BACKEND` | 图谱后端：`dict`（内存）或 `neo4j`（图数据库） | 否（默认 dict） |
| `NEO4J_URI` / `NEO4J_USER` / `NEO4J_PASSWORD` | Neo4j 连接信息 | 仅 `GRAPH_BACKEND=neo4j` 时需要 |

**火山方舟 Agent Plan embedding 的正确地址**：
```
EMBEDDING_BASE_URL=https://ark.cn-beijing.volces.com/api/plan/v3
EMBEDDING_MODEL=doubao-embedding-vision
EMBEDDING_DIM=2048
```

---

## 功能验收清单

部署完成后按以下顺序验收（配 LLM key 后所有功能都能测）：

### 基础学习流程
- [ ] 首页 → 学习地图 17 个关卡蛇形排列，"知识星球"板块展示前 6 关
- [ ] 没做诊断时顶部有"先做个 5 题小测"横幅 → 答完 → 首页第一关变可点
- [ ] 点第一关 → 学阶段：文字讲解 + 代码示例（复制按钮）+ B 站视频卡片（粉色卡片可点跳转）
- [ ] 学阶段完成 → 练阶段：3-5 道选择题，A/B/C/D 按钮提交
- [ ] 练阶段答错时点"AI 讲解"按钮 → 展开思维链讲解 + 视频推荐
- [ ] 练阶段完成 → Boss 战："第 X/3 招"进度徽章，正确率 ≥ 2/3 击败
- [ ] 部分知识点（循环基础/循环进阶/函数入门/列表与字典/字符串与切片）的 Boss 是**代码题**（Monaco 编辑器 + Pyodide 判定）
- [ ] Boss 通过 → 首页第一关变 ✅，第二关解锁
- [ ] 点已通关 ✅ 的关卡 → 进入**复习模式**（绿色 banner + "再练一次""再战 Boss" 按钮，不影响进度）

### AI 智能体协同（右侧聊天窗）
- [ ] 输入"给我出个题" → 折叠面板展示 trace（辅导员·加载上下文 → 意图识别 → 出题官·抽题…）
- [ ] AI 出的题带 **A/B/C/D 可点按钮**，选中后置灰 + 显示 ✓
- [ ] 提问一般问题（如"什么是循环"）→ 走 RAG，回答里引用教材内容
- [ ] 回答末尾附**相关 B 站视频卡片**（推荐官根据问题分类到知识点后匹配）

### 知识图谱（侧边栏）
- [ ] 62 个节点 + 3 种颜色边：灰实线箭头（学习顺序）+ 紫虚线（横向关联）+ 浅色粗线（包含）
- [ ] 大节点带粗字、子节点小字、悬停显示 tooltip
- [ ] **点击节点** → 跳到对应关卡（未解锁给黄色提示）
- [ ] 拖动节点、滚轮缩放

### 周测评 / 错题本 / 报告
- [ ] 周测评（画像超过 7 天）→ 顶部提示 → 答 5 题 → 展开"周报"面板
- [ ] 错题本 → 答错过的题按知识点分类，可筛选
- [ ] 学习报告 → 掌握度 / 徽章 / 本周 vs 上周对比

### 设置
- [ ] 侧边栏 → 设置 → 分开的 LLM 配置和 Embedding 配置
- [ ] 修改 base_url / model / key 后点"保存配置" → 后端即时生效
- [ ] "测试连接"按钮显示延迟和示例响应

---

## 常见问题

### Q1：后端启动报 `Client.__init__() got an unexpected keyword argument 'proxies'`

`openai` 库版本太旧，跟新版 `httpx` 不兼容。解决：
```bash
pip install --upgrade "openai>=1.55"
```

### Q2：Ctrl+C 停不掉后端，卡在 `Application shutdown complete`

ChromaDB 后台 telemetry 线程阻塞了进程退出。已在 `main.py` 顶部设置了禁用环境变量，如果依然卡住：

**Windows**：新开 CMD 跑 `taskkill /F /IM python.exe`
**Linux/Mac**：`pkill -9 -f "python main.py"`

或者直接关掉终端窗口。

### Q3：`Failed to send telemetry event: capture() takes 1 positional argument but 3 were given`

ChromaDB 内部依赖版本冲突产生的**无害日志**。不影响任何功能，可忽略。

### Q4：启动时 RAG 建索引报 429（Rate Limit）

Embedding API 短期速率限流。做法：
- 等 5-10 分钟让配额恢复
- 或临时把 `.env` 里 `EMBEDDING_API_KEY` 清空，降级 TF-IDF

**注意**：`backend/data/chroma/` 里的 ChromaDB 数据是持久化的，只要建成一次，后续启动会自动跳过重建（打印 `ChromaDB 索引已存在（642 个块），跳过重建`）。

### Q5：知识图谱只显示 13 个节点（一条链），不是 62 节点的网

Neo4j 容器没跑，后端回退到 dict 后端了。启动 neo4j：
```bash
docker compose up -d neo4j
docker exec a3-backend python -m data_init.build_kg --clear   # 首次要灌数据
```
然后**重启后端**（重启前端不用）。

### Q6：Boss 页代码编辑器一直显示"Python 加载中"

Pyodide 首次从 CDN 下载约 12MB 的 Python 运行时，需要 10-30 秒。加载完成后按钮可用。一直不行则刷新页面。

### Q7：聊天 AI 没回复 / 只有本地兜底回复

- 检查 `backend/.env` 里 `LLM_API_KEY` 是否有效
- 后端启动日志有没有 `SparkClient 创建 OpenAI 客户端失败，进入开发模式` 字样
- 打开 http://localhost:8000/api/health 确认后端还活着

### Q8：本地开发 Python 3.13+ 装 chromadb 失败

`tokenizers` 官方 wheel 只支持到 Python 3.13，3.13+ 需要从源码编译。推荐**用 Python 3.12**：
```bash
py -3.12 -m venv venv
```

### Q9：Docker 拉镜像超慢或失败

Docker Engine 配置国内镜像源：Docker Desktop → Settings → Docker Engine，在 JSON 里加：
```json
{
  "registry-mirrors": ["https://docker.m.daocloud.io"]
}
```
Apply & Restart 后重试。

### Q10：教材 PDF 版权

仓库里的两个 PDF（《Python 编程：从入门到实践》《流畅的 Python》）仅供**学习和答辩演示**使用，不用于任何商业目的。请尊重原作者版权。

---

## 开发者注意事项

- `backend/.env` 已在 `.gitignore`，**不要提交真实 key 到 Git**
- `backend/data/app.db` 和 `backend/data/chroma/` 已提交，供开箱即用
- 修改数据库结构时删掉 `app.db` 重新跑 `python -m data_init.seed_data` 即可重建
- 首次 embedding 建索引会调 API 65 次（642 chunks / 每批 10）耗时约 1-2 分钟，建成后 `chroma/` 目录持久化保存
- Windows 下 Python 路径避免中文目录（部分老包的 Path 处理不了）
- 前端 dev 模式（`npm run dev`）支持热更新，改代码不用重启
- 后端修改 Python 代码需要 Ctrl+C 后重新 `python main.py`
