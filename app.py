# -*- coding: utf-8 -*-
"""Streamlit 交互界面。运行：streamlit run app.py"""
import os
import streamlit as st
import config
from rag import ask
from ingest import rebuild, add_file, delete_file
from retriever import get_collection

# 示例问题（首次访问时展示，点击直接提问）
EXAMPLE_QUESTIONS = ["办公用品怎么申领？", "年假有多少天？", "会议室怎么预约？"]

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

    st.subheader("📤 上传资料（新增/覆盖修改）")
    uploaded = st.file_uploader("支持 PDF / Word / TXT / MD", type=["pdf", "docx", "txt", "md"])
    if uploaded is not None:
        if st.session_state.get("last_upload") != uploaded.name:
            try:
                dest = os.path.join(config.DOC_DIR, uploaded.name)
                with open(dest, "wb") as f:
                    f.write(uploaded.getbuffer())
                delete_file(uploaded.name)  # 同名先删旧，实现覆盖修改
                n = add_file(dest)
                st.success(f"已上传《{uploaded.name}》，入库 {n} 个切片")
                st.session_state.last_upload = uploaded.name
            except Exception as e:
                st.error(f"上传失败：{e}")

    st.subheader("🗑 删除资料")
    sources = set()
    try:
        for m in get_collection().get(include=["metadatas"])["metadatas"]:
            sources.add(m.get("source", "未知"))
    except Exception:
        pass
    if sources:
        to_del = st.selectbox("选择要删除的资料", sorted(sources))
        if st.button("删除选中资料"):
            n = delete_file(to_del)
            st.success(f"已删除《{to_del}》（{n} 个切片）")
            st.rerun()
    else:
        st.caption("知识库为空")

    st.divider()
    st.subheader("🔄 全量重建")
    if st.button("重建知识库（docs 目录）"):
        with st.spinner("重建中..."):
            n = rebuild(config.DOC_DIR)
        st.success(f"已入库 {n} 个切片")

# 未配置 API Key 时给出提示
_missing = []
if not config.LLM_API_KEY:
    _missing.append("LLM_API_KEY")
if not config.EMBED_API_KEY:
    _missing.append("EMBED_API_KEY")
if _missing:
    st.warning("未检测到 " + ", ".join(_missing) + "，请在 Streamlit 的 Settings → Secrets 中设置。")

# 示例问题（首次访问、无对话历史时展示在顶部）
q = None
if not st.session_state.history:
    st.markdown("### 💡 试试这些问题（点击直接提问）")
    cols = st.columns(len(EXAMPLE_QUESTIONS))
    for i, eq in enumerate(EXAMPLE_QUESTIONS):
        if cols[i].button(eq, key=f"eg_{i}", use_container_width=True):
            q = eq

# 渲染历史
for msg in st.session_state.history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 输入框
typed = st.chat_input("请输入您的问题（如：请假需要什么材料？）")
q = q or typed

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
