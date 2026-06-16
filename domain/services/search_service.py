"""
Сервис поиска — координирует:
- Векторизацию запроса
- Поиск по векторному хранилищу
- Построение контекста для LLM
"""

from typing import List, Optional

from domain.repository import Repository
from domain.chunk import Chunk
from domain.query import SearchResult
from domain.enums import ChunkType
from ports.i_embedder import IEmbedder
from ports.i_vector_store import IVectorStore


class SearchService:
    """Сервис для поиска по проиндексированным проектам."""

    def __init__(
        self,
        embedder: IEmbedder,
        vector_store: IVectorStore,
    ):
        self._embedder = embedder
        self._vector_store = vector_store

    def search(
        self,
        query: str,
        repo_name: Optional[str] = None,
        limit: int = 5,
    ) -> List[SearchResult]:
        """Выполняет поиск по запросу."""
        query_vector = self._embedder.encode(query)

        if repo_name:
            collections = [Repository(name=repo_name).get_collection_name()]
        else:
            collections = [c["name"] for c in self._vector_store.get_collections()
                          if c["name"].startswith("repo_")]

        all_results = []
        for collection in collections:
            filters = {"repo_name": repo_name} if repo_name else None
            results = self._vector_store.search(
                collection, query_vector, limit=limit, filters=filters
            )
            all_results.extend(results)

        # Сортируем по убыванию score и обрезаем
        all_results.sort(reverse=True)
        return all_results[:limit]

    def build_context(self, chunks: List[Chunk]) -> str:
        """Строит контекст из чанков для LLM."""
        parts = []
        for i, chunk in enumerate(chunks):
            meta = chunk.metadata
            if meta.chunk_type == ChunkType.DOCUMENTATION:
                header = f"[Документация] {meta.file_path}"
            else:
                header = f"[Чанк {i+1}] {meta.file_path}:{meta.start_line}-{meta.end_line}"
                if meta.function_name:
                    header += f" | функция: {meta.function_name}"
                if meta.class_name:
                    header += f" | класс: {meta.class_name}"
            parts.append(f"{header}\n{chunk.text}")
        return "\n\n".join(parts)

    def search_chunks(
        self,
        query: str,
        repo_name: Optional[str] = None,
        limit: int = 5,
    ) -> List[Chunk]:
        """Поиск с возвратом только чанков (без score) для обратной совместимости."""
        results = self.search(query, repo_name, limit)
        return [r.chunk for r in results]
