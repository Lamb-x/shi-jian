# -*- coding: utf-8 -*-
"""全局配置：模型、切片、检索等参数，集中在此修改。"""
import os

# 加载本地 .env 文件（本地开发便捷；云端用 Streamlit Secrets，不依赖此文件）
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass


def _secret(name, default=""):
    """读取密钥：环境变量(.env) → Streamlit Secrets（云端）→ 默认值。"""
    v = os.getenv(name)
    if v:
        return v
    try:
        import streamlit as st
        v = st.secrets.get(name)
        if v:
            return v
    except Exception:
        pass
    return default


LLM_API_KEY = _secret("LLM_API_KEY")
LLM_BASE_URL = _secret("LLM_BASE_URL", "https://api.deepseek.com")
LLM_MODEL = _secret("LLM_MODEL", "deepseek-chat")
LLM_TEMPERATURE = 0.2          # 制度问答要求准确，宜低温度


EMBED_API_KEY = _secret("EMBED_API_KEY")
EMBED_BASE_URL = _secret("EMBED_BASE_URL", "https://api.siliconflow.cn/v1")
EMBED_MODEL = _secret("EMBED_MODEL", "BAAI/bge-m3")

# ============ 切片与检索 ============
CHUNK_SIZE = 500             # 切片字数
CHUNK_OVERLAP = 60           # 重叠字数
TOP_K = 4                    # 召回条数
SCORE_THRESHOLD = 0.3        # 相似度阈值（bge 余弦相似度，按实测调整）
MAX_HISTORY = 10             # 多轮记忆条数（约 5 轮）

# ============ 路径 ============
PERSIST_DIR = "./data/chroma"   # 向量库持久化目录（自动创建）
DOC_DIR = "./docs"              # 原始部门资料目录
