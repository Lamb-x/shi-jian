# -*- coding: utf-8 -*-
"""问答编排：检索 + 生成 + 溯源 + 多轮记忆。"""
from retriever import retrieve
from llm import chat
import prompt as P


def ask(question, history, top_k=None, threshold=None):
    """返回 (回答文本, 检索来源列表)。"""
    retrieved = retrieve(question, top_k, threshold)

    messages = [{"role": "system", "content": P.SYSTEM_PROMPT}]
    messages += history                       # 最近 N 轮历史
    messages.append({"role": "user",
                     "content": P.build_rag_prompt(question, retrieved)})

    answer = chat(messages)
    return answer, retrieved
