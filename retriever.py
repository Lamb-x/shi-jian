# -*- coding: utf-8 -*-
"""向量库管理与相似度检索（使用 Embedding API，无需本地模型/torch）。"""
import chromadb
from openai import OpenAI
import config

_embed_client = None


def _get_embed_client():
    global _embed_client
    if _embed_client is None:
        if not config.EMBED_API_KEY:
            raise ValueError("未配置 EMBED_API_KEY，请在 Streamlit 的 Settings → Secrets 中设置")
        _embed_client = OpenAI(api_key=config.EMBED_API_KEY,
                               base_url=config.EMBED_BASE_URL)
    return _embed_client


def embed(texts):
    """调用 Embedding API，返回向量列表（与输入顺序一致）。"""
    if isinstance(texts, str):
        texts = [texts]
    resp = _get_embed_client().embeddings.create(
        model=config.EMBED_MODEL, input=texts)
    data = sorted(resp.data, key=lambda d: d.index)
    return [d.embedding for d in data]


def _client():
    return chromadb.PersistentClient(path=config.PERSIST_DIR)


def get_collection():
    return _client().get_or_create_collection(
        "knowledge", metadata={"hnsw:space": "cosine"})


def retrieve(query, top_k=None, threshold=None):
    """返回命中的知识片段列表：[{text, source, score}]"""
    top_k = top_k or config.TOP_K
    threshold = threshold if threshold is not None else config.SCORE_THRESHOLD
    col = get_collection()
    q_emb = embed([query])
    res = col.query(query_embeddings=q_emb, n_results=top_k,
                    include=["documents", "metadatas", "distances"])
    out = []
    # cosine 空间下 distance = 1 - similarity
    for doc, meta, dist in zip(res["documents"][0],
                               res["metadatas"][0],
                               res["distances"][0]):
        sim = 1 - dist
        if sim >= threshold:
            out.append({"text": doc, "source": meta.get("source", "未知"),
                        "score": round(sim, 4)})
    return out
