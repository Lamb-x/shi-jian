# -*- coding: utf-8 -*-
"""大模型调用（OpenAI 兼容接口）。"""
from openai import OpenAI
import config

_client = None


def _get_client():
    global _client
    if _client is None:
        if not config.LLM_API_KEY:
            raise ValueError("未配置 LLM_API_KEY，请在 Streamlit 的 Settings → Secrets 中设置")
        _client = OpenAI(api_key=config.LLM_API_KEY, base_url=config.LLM_BASE_URL)
    return _client


def chat(messages, temperature=None):
    temperature = config.LLM_TEMPERATURE if temperature is None else temperature
    resp = _get_client().chat.completions.create(
        model=config.LLM_MODEL, messages=messages, temperature=temperature)
    return resp.choices[0].message.content
