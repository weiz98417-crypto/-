"""
向量数据库服务 - ChromaDB + 阿里百炼 text-embedding-v4
"""
import json
import time
from typing import List, Tuple, Optional
from pathlib import Path
from openai import OpenAI
import config


class VectorStore:
    """ChromaDB 向量存储封装，使用百炼 Embedding API"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        import chromadb
        from chromadb.config import Settings

        self.client = chromadb.PersistentClient(
            path=str(config.VECTOR_DB_DIR),
            settings=Settings(anonymized_telemetry=False)
        )

        self.embedding_client = OpenAI(
            api_key=config.EMBEDDING_API_KEY,
            base_url=config.EMBEDDING_BASE_URL,
        )
        self.embedding_model = config.EMBEDDING_MODEL_NAME
        self._initialized = True

    def _embed(self, texts: List[str]) -> List[List[float]]:
        """调用百炼 Embedding API，批量向量化。带重试。"""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                resp = self.embedding_client.embeddings.create(
                    model=self.embedding_model,
                    input=texts,
                )
                return [d.embedding for d in sorted(resp.data, key=lambda x: x.index)]
            except Exception as e:
                if attempt < max_retries - 1:
                    time.sleep(attempt + 1)
                else:
                    raise RuntimeError(f"Embedding API 失败: {e}")

    def _get_or_create_collection(self, doc_id: int, user_id: int = None):
        if user_id:
            collection_name = f"user_{user_id}_doc_{doc_id}"
        else:
            collection_name = f"doc_{doc_id}"
        return self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )

    def add_chunks(self, doc_id: int, chunks: List[str], user_id: int = None) -> List[str]:
        if not chunks:
            return []

        collection = self._get_or_create_collection(doc_id, user_id)
        embeddings = self._embed(chunks)
        ids = [f"chunk_{doc_id}_{i}" for i in range(len(chunks))]
        metadatas = [{"doc_id": doc_id, "chunk_index": i, "user_id": user_id} for i in range(len(chunks))]

        batch_size = 100
        for start in range(0, len(chunks), batch_size):
            end = start + batch_size
            collection.add(
                ids=ids[start:end],
                embeddings=embeddings[start:end],
                documents=chunks[start:end],
                metadatas=metadatas[start:end]
            )

        return ids

    def search(self, query: str, doc_id: int = None, top_k: int = 5, user_id: int = None) -> List[Tuple[str, float]]:
        query_embedding = self._embed([query])

        if doc_id:
            collection_name = f"user_{user_id}_doc_{doc_id}" if user_id else f"doc_{doc_id}"
            try:
                collection = self.client.get_collection(collection_name)
            except Exception:
                return []
            results = collection.query(
                query_embeddings=query_embedding,
                n_results=top_k
            )
        else:
            prefix = f"user_{user_id}_" if user_id else "doc_"
            all_collections = [c for c in self.client.list_collections() if c.name.startswith(prefix)]
            all_results = []
            for coll in all_collections:
                try:
                    result = coll.query(query_embeddings=query_embedding, n_results=top_k)
                    all_results.append(result)
                except Exception:
                    continue
            results = self._merge_results(all_results, top_k)

        if not results or not results.get("documents") or not results["documents"][0]:
            return []

        documents = results["documents"][0]
        distances = results.get("distances", [[]])[0]

        return [(doc, 1.0 - dist) for doc, dist in zip(documents, distances)]

    def _merge_results(self, all_results: list, top_k: int) -> dict:
        merged_docs = []
        merged_dists = []
        for result in all_results:
            if result.get("documents") and result["documents"][0]:
                merged_docs.extend(result["documents"][0])
                merged_dists.extend(result.get("distances", [[]])[0])

        paired = sorted(zip(merged_docs, merged_dists), key=lambda x: x[1])
        paired = paired[:top_k]

        return {
            "documents": [[p[0] for p in paired]],
            "distances": [[p[1] for p in paired]]
        }

    def delete_document(self, doc_id: int, user_id: int = None):
        collection_name = f"user_{user_id}_doc_{doc_id}" if user_id else f"doc_{doc_id}"
        try:
            self.client.delete_collection(collection_name)
        except Exception:
            pass

    def get_document_count(self, doc_id: int, user_id: int = None) -> int:
        collection_name = f"user_{user_id}_doc_{doc_id}" if user_id else f"doc_{doc_id}"
        try:
            collection = self.client.get_collection(collection_name)
            return collection.count()
        except Exception:
            return 0
