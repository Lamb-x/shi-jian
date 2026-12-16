# -*- coding: utf-8 -*-
"""Streamlit 交互界面。运行：streamlit run app.py"""
import random
import streamlit as st
import streamlit.components.v1 as components
import config
from rag import ask
from ingest import rebuild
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
    "面试一般有几轮？",
    "试用期一般多久？",
    "公积金缴存比例是多少？",
    "代码怎么提交到仓库？",
    "怎么申请服务器权限？",
    "设备怎么申请报废？",
]

st.set_page_config(page_title="企业部门知识库智能问答助手", page_icon="💬", layout="wide")

# ---------- 明亮主题美化 ----------
st.markdown("""
<style>
    .block-container {padding-top: 2rem; padding-bottom: 4rem; max-width: 920px;}
    h1 {color: #1E40AF; font-weight: 700;}
    /* 微信风格聊天气泡：助手左白、用户右绿 */
    [data-testid="stChatMessage"] {box-shadow: none; background: transparent;}
    [data-testid="stChatMessageContent"] {flex-grow: 0 !important; max-width: 72%; padding: 8px 14px; margin: 0 !important;}
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) [data-testid="stChatMessageContent"] {
        background: #FFFFFF; border: 1px solid #E5E5E5; border-radius: 4px 16px 16px 16px;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {flex-direction: row-reverse !important;}
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
        background: #95EC69; border-radius: 16px 4px 16px 16px;
    }
    .stButton button {border-radius: 10px; border: 1px solid #E5E7EB; font-weight: 500;}
    .stButton button:hover {border-color: #3B82F6; color: #3B82F6;}
    [data-testid="stBottom"] .stButton > button {height: 3rem; display: flex; align-items: center; justify-content: center;}
    /* 思考中的三点闪烁动画 */
    .typing-dots {display: inline-flex; gap: 5px; align-items: center; padding: 6px 2px;}
    .typing-dots span {width: 8px; height: 8px; border-radius: 50%; background: #9CA3AF; animation: typing-blink 1.4s infinite both;}
    .typing-dots span:nth-child(2) {animation-delay: 0.2s;}
    .typing-dots span:nth-child(3) {animation-delay: 0.4s;}
    @keyframes typing-blink {0%, 80%, 100% {opacity: 0.25;} 40% {opacity: 1;}}
</style>
""", unsafe_allow_html=True)

st.title("💬 企业部门知识库智能问答助手")

if "rounds" not in st.session_state:
    st.session_state.rounds = []
if "preset" not in st.session_state:
    st.session_state.preset = random.sample(PRESET_POOL, 3)


def render_sources(sources):
    """在回答下方渲染来源引用。"""
    seen = set()
    for s in sources:
        name = s.get("source", "未知")
        if name not in seen:
            seen.add(name)
            st.caption(f"（来源）《{name}》")


def scroll_to_bottom():
    """回答后自动滚动到底部，显示最新消息。"""
    components.html(
        """
        <script>
            setTimeout(function () {
                const doc = window.parent.document;
                const el = doc.querySelector('[data-testid="stMain"]') ||
                           doc.querySelector('section.main') ||
                           doc.querySelector('.main');
                if (el) {
                    el.scrollTop = el.scrollHeight;
                } else {
                    window.parent.scrollTo(0, doc.body.scrollHeight);
                }
            }, 100);
        </script>
        """,
        height=0,
    )


# ---------- 启动时自动构建知识库（云端冷启动需要） ----------
if "kb_ready" not in st.session_state:
    try:
        if get_collection().count() == 0:
            with st.spinner("正在加载知识库..."):
                rebuild(config.DOC_DIR)
    except Exception:
        pass
    st.session_state.kb_ready = True

# 未配置密钥时给出提示
_missing = [k for k in ("LLM_API_KEY", "EMBED_API_KEY") if not getattr(config, k)]
if _missing:
    st.warning("未检测到 " + "、".join(_missing) + "，请先在设置中配置密钥。")

# ---------- 欢迎语（作为助手消息，始终显示在最上方） ----------
q = None
with st.chat_message("assistant"):
    st.markdown("你好，我是**企业部门知识库智能问答助手**，基于部门知识库为你解答规章制度、业务流程与操作规范等问题，涵盖考勤打卡、请假休假、办公用品申领、会议室预订、入离职办理、印章使用、差旅报销、设备报修、访客门禁、公务用车等。")
    if not st.session_state.rounds:
        st.markdown("请点击下方预置问题快速体验，或直接输入你的问题。")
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
        if rnd["sources"]:
            render_sources(rnd["sources"])

# 有对话时自动滚动到底部
if st.session_state.rounds:
    scroll_to_bottom()

# ---------- 底部：新对话按钮 + 输入框 ----------
with st.bottom:
    c_new, c_input = st.columns([1, 6])
    with c_new:
        if st.button("➕ 新对话", key="new_chat", use_container_width=True, help="开启新对话"):
            st.session_state.rounds = []
            st.session_state.pop("preset", None)
            st.rerun()
    with c_input:
        placeholder = "继续对话..." if st.session_state.rounds else "请输入你的问题"
        typed = st.chat_input(placeholder, submit_mode="stop")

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
        answer_slot = st.empty()
        answer_slot.markdown(
            '<div class="typing-dots"><span></span><span></span><span></span></div>',
            unsafe_allow_html=True,
        )
        answer, retrieved = ask(q, recent)
        answer_slot.markdown(answer)
        if retrieved:
            render_sources(retrieved)

    st.session_state.rounds.append({"q": q, "a": answer, "sources": retrieved})
    st.rerun()
