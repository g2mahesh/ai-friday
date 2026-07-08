"""
File-based vector store using real embeddings from the GenAI embeddings API.
Vectors and metadata are persisted as JSON. Similarity via cosine distance.
"""
import os
import json
import math
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

from config import GENAI_BASE_URL, GENAI_API_KEY, EMBEDDING_MODEL


def _get_embedding(text: str) -> list[float]:
    response = requests.post(
        f"{GENAI_BASE_URL}/embeddings",
        headers={"Authorization": f"Bearer {GENAI_API_KEY}", "Content-Type": "application/json"},
        json={"model": EMBEDDING_MODEL, "input": text},
        verify=False,
    )
    response.raise_for_status()
    return response.json()["data"][0]["embedding"]


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    mag = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(x * x for x in b))
    return dot / mag if mag else 0.0


class VectorStore:
    def __init__(self, store_path: str):
        self.store_path = store_path if store_path.endswith(".json") else store_path + ".json"
        self.documents: list[dict] = []  # [{text, embedding, **meta}]
        self._load()

    def _load(self):
        if os.path.exists(self.store_path):
            with open(self.store_path, "r", encoding="utf-8") as f:
                self.documents = json.load(f)

    def _save(self):
        with open(self.store_path, "w", encoding="utf-8") as f:
            json.dump(self.documents, f)

    def add(self, text: str, meta: dict = {}):
        try:
            embedding = _get_embedding(text)
            self.documents.append({"text": text, "embedding": embedding, **meta})
            self._save()
        except Exception as e:
            print(f"[VectorStore] Skipping add — embedding failed: {e}")

    def search(self, query: str, top_k: int = 3, threshold: float = 0.75) -> list[str]:
        if not self.documents:
            return []
        try:
            query_vec = _get_embedding(query)
        except Exception:
            return []

        scored = [
            (_cosine(query_vec, doc["embedding"]), doc["text"])
            for doc in self.documents
            if "embedding" in doc
        ]
        scored = [(s, t) for s, t in scored if s >= threshold]
        scored.sort(reverse=True)
        return [t for _, t in scored[:top_k]]
