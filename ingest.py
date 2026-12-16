# -*- coding: utf-8 -*-
"""知识库构建：文档解析、切片、向量化入库与维护。"""
import os
import re
from pathlib import Path
import chromadb
import config
from retriever import get_collection, embed


# ---------- 1) 文档解析 ----------
def parse_file(path):
    ext = Path(path).suffix.lower()
    if ext in (".txt", ".md"):
        return Path(path).read_text(encoding="utf-8")
    if ext == ".pdf":
        from pypdf import PdfReader
        return "\n".join((p.extract_text() or "")
                         for p in PdfReader(path).pages)
    if ext == ".docx":
        import docx
        return "\n".join(p.text for p in docx.Document(path).paragraphs
                         if p.text.strip())
    raise ValueError(f"暂不支持格式: {ext}")


# ---------- 2) 切片 ----------
def split_text(text, chunk_size=None, overlap=None):
    chunk_size = chunk_size or config.CHUNK_SIZE
    overlap = overlap or config.CHUNK_OVERLAP

    chunks, cur = [], ""
    for line in text.split("\n"):
        s = line.strip()
        if not s:
            continue
        # 标题行（#/##/### 等）作为分段边界，保证每个主题独立成块、FAQ 问答不被拆开
        if re.match(r"^\s*#{1,4}\s", line):
            if cur:
                chunks.append(cur)
            cur = s
            continue
        if len(cur) + len(s) + 1 <= chunk_size:
            cur = (cur + "\n" + s).strip()
        else:
            if cur:
                chunks.append(cur)
            cur = s
    if cur:
        chunks.append(cur)

    # 仍超长的块，按字符带重叠再切
    result = []
    for c in chunks:
        if len(c) <= chunk_size:
            result.append(c)
        else:
            s = 0
            while s < len(c):
                result.append(c[s:s + chunk_size])
                s += chunk_size - overlap
    return result


# ---------- 3) 入库 ----------
def add_file(path):
    text = parse_file(path)
    src = Path(path).name
    chunks = split_text(text)
    if not chunks:
        return 0
    col = get_collection()
    ids = [f"{src}#{i}" for i in range(len(chunks))]
    embs = embed(chunks)
    col.add(ids=ids, documents=chunks,
            metadatas=[{"source": src}] * len(chunks),
            embeddings=embs)
    return len(chunks)


def add_dir(doc_dir):
    total = 0
    for f in sorted(os.listdir(doc_dir)):
        fp = os.path.join(doc_dir, f)
        if os.path.isfile(fp):
            try:
                total += add_file(fp)
                print(f"[入库] {f}")
            except Exception as e:
                print(f"[跳过] {f}: {e}")
    return total


# ---------- 4) 删除 / 重建 ----------
def delete_file(source):
    col = get_collection()
    res = col.get(where={"source": source})
    if res["ids"]:
        col.delete(ids=res["ids"])
        return len(res["ids"])
    return 0


def rebuild(doc_dir):
    """清空并重建整个知识库。"""
    try:
        chromadb.PersistentClient(path=config.PERSIST_DIR).delete_collection("knowledge")
    except Exception:
        pass
    return add_dir(doc_dir)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "rebuild":
        print("重建知识库 ...")
        print("入库切片数:", rebuild(config.DOC_DIR))
    elif len(sys.argv) > 1 and sys.argv[1] == "add":
        n = add_dir(config.DOC_DIR)
        print(f"增量入库 {n} 个切片")
    else:
        print("用法:")
        print("  python ingest.py rebuild   # 清空并重建")
        print("  python ingest.py add       # 增量入库")
