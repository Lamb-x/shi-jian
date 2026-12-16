# -*- coding: utf-8 -*-
"""Streamlit 交互界面。运行：streamlit run app.py"""
import os
import json
import streamlit as st
import streamlit.components.v1 as components
import config
from rag import ask
from ingest import rebuild, add_file, delete_file
from retriever import get_collection

# 示例问题（首次访问时展示，点击直接提问）
EXAMPLE_QUESTIONS = ["办公用品怎么申领？", "年假有多少天？", "会议室怎么预约？"]

st.set_page_config(page_title="企业部门知识库智能问答助手", page_icon="💬", layout="wide")

# ---------- 明亮主题美化 ----------
st.markdown("""
<style>
    .block-container {padding-top: 2rem; padding-bottom: 4rem; max-width: 920px;}
    h1 {color: #1E40AF; font-weight: 700;}
    [data-testid="stChatMessage"] {border-radius: 16px; box-shadow: 0 1px 4px rgba(0,0,0,0.05);}
    .stButton button {border-radius: 10px; border: 1px solid #E5E7EB; font-weight: 500;}
    .stButton button:hover {border-color: #3B82F6; color: #3B82F6;}
    [data-testid="stExpander"] {border: 1px solid #E5E7EB; border-radius: 10px;}
</style>
""", unsafe_allow_html=True)

st.title("💬 企业部门知识库智能问答助手")
st.caption("基于知识库的智能问答，随时为你解答制度、流程与业务问题")

if "rounds" not in st.session_state:
    st.session_state.rounds = []


def render_action_bar(text):
    """在回答下方渲染 朗读 / 复制 / 分享 小按钮（浏览器 JS 实现）。"""
    text_json = json.dumps(text, ensure_ascii=False).replace("</", "<\\/")
    html = f"""
    <div style="display:flex; gap:8px; align-items:center;">
        <button onclick="speakText()" style="border:1px solid #E5E7EB;background:#fff;color:#374151;border-radius:8px;padding:3px 12px;font-size:13px;cursor:pointer;">🔊 朗读</button>
        <button onclick="copyText()" style="border:1px solid #E5E7EB;background:#fff;color:#374151;border-radius:8px;padding:3px 12px;font-size:13px;cursor:pointer;">📋 复制</button>
        <button onclick="shareText()" style="border:1px solid #E5E7EB;background:#fff;color:#374151;border-radius:8px;padding:3px 12px;font-size:13px;cursor:pointer;">📤 分享</button>
        <span id="msg" style="font-size:12px;color:#3B82F6;"></span>
    </div>
    <script>
    const answerText = {text_json};
    function flash(m) {{
        const el = document.getElementById('msg');
        el.textContent = m;
        setTimeout(() => {{ el.textContent = ''; }}, 1500);
    }}
    function copyText() {{
        function legacy() {{
            const ta = document.createElement('textarea');
            ta.value = answerText;
            document.body.appendChild(ta);
            ta.select();
            try {{ document.execCommand('copy'); flash('已复制'); }}
            catch(e) {{ flash('复制失败'); }}
            document.body.removeChild(ta);
        }}
        if (navigator.clipboard && navigator.clipboard.writeText) {{
            navigator.clipboard.writeText(answerText).then(() => flash('已复制')).catch(legacy);
        }} else {{
            legacy();
        }}
    }}
    function speakText() {{
        if (!window.speechSynthesis) {{ flash('当前浏览器不支持朗读'); return; }}
        window.speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(answerText);
        u.lang = 'zh-CN';
        window.speechSynthesis.speak(u);
        flash('朗读中');
    }}
    function shareText() {{
        if (navigator.share) {{
            navigator.share({{ text: answerText }}).catch(() => {{}});
        }} else {{
            copyText();
        }}
    }}
    </script>
    """
    components.html(html, height=44)


# ---------- 侧边栏：知识库管理 ----------
with st.sidebar:
    st.header("📚 知识库管理")

    if "kb_ready" not in st.session_state:
        with st.spinner("正在构建知识库..."):
            try:
                if get_collection().count() == 0:
                    n = rebuild(config.DOC_DIR)
                    st.success(f"已构建知识库，共 {n} 个片段")
            except Exception as e:
                st.error(f"知识库构建失败：{e}")
        st.session_state.kb_ready = True

    st.subheader("📤 上传资料")
    uploaded = st.file_uploader("选择文件", type=["pdf", "docx", "txt", "md"])
    if uploaded is not None:
        if st.session_state.get("last_upload") != uploaded.name:
            try:
                dest = os.path.join(config.DOC_DIR, uploaded.name)
                with open(dest, "wb") as f:
                    f.write(uploaded.getbuffer())
                delete_file(uploaded.name)
                add_file(dest)
                st.success(f"已上传《{uploaded.name}》")
                st.session_state.last_upload = uploaded.name
            except Exception as e:
                st.error(f"上传失败：{e}")

    st.subheader("🗑️ 删除资料")
    sources = set()
    try:
        for m in get_collection().get(include=["metadatas"])["metadatas"]:
            sources.add(m.get("source", "未知"))
    except Exception:
        pass
    if sources:
        to_del = st.selectbox("选择资料", sorted(sources))
        if st.button("删除选中资料"):
            delete_file(to_del)
            st.success(f"已删除《{to_del}》")
            st.rerun()
    else:
        st.caption("知识库暂无资料")

    st.divider()
    if st.button("🔄 重建知识库"):
        with st.spinner("重建中..."):
            n = rebuild(config.DOC_DIR)
        st.success(f"已重建，共 {n} 个片段")

# 未配置密钥时给出提示
_missing = [k for k in ("LLM_API_KEY", "EMBED_API_KEY") if not getattr(config, k)]
if _missing:
    st.warning("未检测到 " + "、".join(_missing) + "，请先在设置中配置密钥。")

# ---------- 示例问题（首次访问时展示） ----------
q = None
if not st.session_state.rounds:
    st.markdown("#### 💡 试试这些问题")
    cols = st.columns(len(EXAMPLE_QUESTIONS))
    for i, eq in enumerate(EXAMPLE_QUESTIONS):
        if cols[i].button(eq, key=f"eg_{i}", use_container_width=True):
            q = eq

# ---------- 渲染历史（用户右侧 / 回答左侧） ----------
for i, rnd in enumerate(st.session_state.rounds):
    with st.chat_message("user"):
        st.markdown(rnd["q"])
    with st.chat_message("assistant"):
        st.markdown(rnd["a"])
        bar_col, del_col = st.columns([12, 1])
        with bar_col:
            render_action_bar(rnd["a"])
        with del_col:
            if st.button("🗑️", key=f"del_{i}", help="删除这轮对话"):
                del st.session_state.rounds[i]
                st.rerun()
        if rnd["sources"]:
            with st.expander("📎 查看来源"):
                for s in rnd["sources"]:
                    st.write(f"**{s['source']}**")
                    st.caption(s["text"][:200] + "…")

# ---------- 输入框 ----------
typed = st.chat_input("请输入你的问题")
q = q or typed

# ---------- 回答流程 ----------
if q:
    with st.chat_message("user"):
        st.markdown(q)

    flat = []
    for rnd in st.session_state.rounds:
        flat += [{"role": "user", "content": rnd["q"]},
                 {"role": "assistant", "content": rnd["a"]}]
    recent = flat[-config.MAX_HISTORY:]

    with st.chat_message("assistant"):
        with st.spinner("思考中..."):
            answer, retrieved = ask(q, recent)
        st.markdown(answer)
        render_action_bar(answer)
        if retrieved:
            with st.expander("📎 查看来源"):
                for s in retrieved:
                    st.write(f"**{s['source']}**")
                    st.caption(s["text"][:200] + "…")

    st.session_state.rounds.append({"q": q, "a": answer, "sources": retrieved})
