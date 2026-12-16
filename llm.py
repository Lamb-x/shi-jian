# -*- coding: utf-8 -*-
"""大模型调用（OpenAI 兼容接口）。"""
from openai import OpenAI
import config

_client = OpenAI(api_key=config.LLM_API_KEY, base_url=config.LLM_BASE_URL)


def chat(messages, temperature=None):
    temperature = config.LLM_TEMPERATURE if temperature is None else temperature
    resp = _client.chat.completions.create(
        model=config.LLM_MODEL, messages=messages, temperature=temperature)
    return resp.choices[0].message.content
