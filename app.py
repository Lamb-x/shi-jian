# -*- coding: utf-8 -*-
"""Streamlit 交互界面。运行：streamlit run app.py"""
import streamlit as st
import config
from rag import ask
from ingest import rebuild
from retriever import get_collection

st.set_page_config(page_title="部门知识库智能问答助手", layout="wide")
st.title("企业部门知识库智能问答助手")

if "history" not in st.session_state:
    st.session_state.history = []

# 侧边栏：知识库管理
with st.sidebar:
    st.header("知识库管理")

    # 启动时自动构建知识库（云端文件系统是临时的，冷启动需要重建）
    if "kb_ready" not in st.session_state:
        with st.spinner("首次启动，正在构建知识库..."):
            try:
                if get_collection().count() == 0:
                    n = rebuild(config.DOC_DIR)
                    st.success(f"已自动构建知识库（{n} 个切片）")
            except Exception as e:
                st.error(f"知识库构建失败：{e}")
        st.session_state.kb_ready = True

    if st.button("手动重建知识库（docs 目录）"):
        with st.spinner("重建中..."):
            n = rebuild(config.DOC_DIR)
        st.success(f"已入库 {n} 个切片")
    st.caption("修改资料后，将文件放入 docs 目录并点击重建")

# 未配置 API Key 时给出提示
_missing = []
if not config.LLM_API_KEY:
    _missing.append("LLM_API_KEY")
if not config.EMBED_API_KEY:
    _missing.append("EMBED_API_KEY")
if _missing:
    st.warning("未检测到 " + ", ".join(_missing) + "，请在 Streamlit 的 Settings → Secrets 中设置。")

# 渲染历史
for msg in st.session_state.history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 输入与回答
q = st.chat_input("请输入您的问题（如：请假需要什么材料？）")
if q:
    with st.chat_message("user"):
        st.markdown(q)
    recent = st.session_state.history[-config.MAX_HISTORY:]
    with st.chat_message("assistant"):
        with st.spinner("思考中..."):
            answer, retrieved = ask(q, recent)
        st.markdown(answer)
        if retrieved:
            with st.expander("📎 查看来源"):
                for r in retrieved:
                    st.write(f"**{r['source']}**（相似度 {r['score']}）")
                    st.caption(r["text"][:200] + "…")
    st.session_state.history.append({"role": "user", "content": q})
    st.session_state.history.append({"role": "assistant", "content": answer})
