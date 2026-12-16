# 企业部门知识库智能问答助手（自研版）

基于 RAG（检索增强生成）的部门级知识库智能问答系统，纯 Python 自研，不使用扣子/HiAgent 等低代码平台。

## 快速开始

```bash
# 1. 安装依赖（国内网络建议加清华镜像；已不含 torch，体积小）
python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt

# 2. 配置密钥：复制 .env.example 为 .env，填入两个 Key：
#    - LLM_API_KEY   ：DeepSeek 大模型 Key（platform.deepseek.com）
#    - EMBED_API_KEY ：硅基流动向量化 Key（siliconflow.cn，免费额度）
#    也可用环境变量或 Streamlit Secrets 注入，见 config.py

# 3. 把部门资料放入 docs/ 目录（支持 PDF / Word / TXT / Markdown）

# 4. 构建知识库
python ingest.py rebuild

# 5. 启动问答界面
streamlit run app.py
```

## 目录结构

```text
knowledge-qa-assistant/
├── requirements.txt   # 依赖清单（不含 torch，轻量）
├── config.py          # 全局配置（模型、切片、检索参数）
├── ingest.py          # 文档解析 → 切片 → 向量化 → 入库/更新/删除
├── retriever.py       # Embedding API 调用、向量库管理、检索
├── llm.py             # 大模型调用
├── prompt.py          # 提示词模板与拼装（核心）
├── rag.py             # 问答编排（检索+生成+溯源+多轮）
├── app.py             # Streamlit 交互界面
├── docs/              # 原始部门资料
├── 部署说明.md         # 云端部署教程（生成公开链接）
└── data/chroma/       # 向量库持久化目录（自动生成）
```

## 模块说明

| 模块 | 职责 |
| --- | --- |
| config.py | 集中修改模型、切片、检索等参数 |
| ingest.py | `parse_file` 解析、`split_text` 切片、`add_file/add_dir` 入库、`delete_file/rebuild` 维护 |
| retriever.py | `embed` 调用 Embedding API、管理 Chroma 集合、`retrieve` 相似度检索 |
| llm.py | OpenAI 兼容接口调用大模型 |
| prompt.py | 系统提示词 + RAG 提示词拼装（提示词工程核心） |
| rag.py | `ask()` 组合检索、生成、溯源、多轮记忆 |
| app.py | Streamlit 交互界面 |

## 更换大模型

在 config.py 或 .env 中修改 `LLM_BASE_URL` 与 `LLM_MODEL` 即可：

| 服务 | base_url | model |
| --- | --- | --- |
| DeepSeek | https://api.deepseek.com | deepseek-chat |
| 通义千问 | https://dashscope.aliyuncs.com/compatible-mode/v1 | qwen-plus |
| 智谱 GLM | https://open.bigmodel.cn/api/paas/v4 | glm-4 |
| 本地 Ollama | http://localhost:11434/v1 | qwen2.5:7b |

## 常见问题

- **扫描版 PDF 无法解析**：先用 OCR 转文本再放入 docs/。
- **回答不准确**：调 config.py 中的 `CHUNK_SIZE`、`TOP_K`、`SCORE_THRESHOLD`，详见实验文档第 7、8 章。
- **提示未检测到 Key**：检查 .env 里 `LLM_API_KEY` 和 `EMBED_API_KEY` 是否都填了。
- **API Key 安全**：密钥放在 .env（已 gitignore），不要硬编码进代码。
