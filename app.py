# -*- coding: utf-8 -*-
"""Streamlit 交互界面。运行：streamlit run app.py"""
import os
import json
import random
import streamlit as st
import streamlit.components.v1 as components
import config
from rag import ask
from ingest import rebuild, add_file, delete_file
from retriever import get_collection

# 预置问题池（每次进入随机抽取 3 个展示）
PRESET_POOL = [
    "新员工入职要准备哪些材料？",
    "请假需要什么材料？",
    "会议室怎么预订？",
    "年假有多少天？",
    "办公用品怎么申领？",
    "差旅住宿标准是多少？",
    "加班怎么申请？",
    "设备坏了怎么报修？",
    "忘带工卡怎么办？",
    "公务用车怎么申请？",
    "盖章需要谁审批？",
    "离职需要归还什么？",
]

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

if "rounds" not in st.session_state:
    st.session_state.rounds = []
if "preset" not in st.session_state:
    st.session_state.preset = random.sample(PRESET_POOL, 3)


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


def render_sources(sources):
    """在回答下方渲染来源引用。"""
    seen = set()
    for s in sources:
        name = s.get("source", "未知")
        if name not in seen:
            seen.add(name)
            st.caption(f"（来源）《{name}》")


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

# ---------- 欢迎语 + 预置问题（首次访问时展示） ----------
q = None
if not st.session_state.rounds:
    st.markdown("""
你好，我是**企业部门知识库智能问答助手**，基于部门知识库为你解答规章制度、业务流程与操作规范等问题，涵盖考勤打卡、请假休假、办公用品申领、会议室预订、入离职办理、印章使用、差旅报销、设备报修、访客门禁、公务用车等。

请直接输入你的问题，或点击下方预置问题快速体验。
""")
    cols = st.columns(len(st.session_state.preset))
    for i, eq in enumerate(st.session_state.preset):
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
            render_sources(rnd["sources"])

# ---------- 新对话按钮（输入框上方右侧） ----------
_, c_new = st.columns([6, 1])
with c_new:
    if st.button("➕ 新对话", key="new_chat", use_container_width=True, help="开启新对话"):
        st.session_state.rounds = []
        st.session_state.pop("preset", None)
        st.rerun()

# ---------- 输入框（固定在底部） ----------
placeholder = "继续对话..." if st.session_state.rounds else "请输入你的问题"
typed = st.chat_input(placeholder)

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
            render_sources(retrieved)

    st.session_state.rounds.append({"q": q, "a": answer, "sources": retrieved})
