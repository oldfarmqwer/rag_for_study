"""
Реализация векторного хранилища на базе Qdrant.
"""

from typing import List, Optional, Dict, Any
from qdrant_client import QdrantClient
from qdrant_client.models import (
    VectorParams,
    Distance,
    PointStruct,
    Filter,
    FilterSelector,
    FieldCondition,
    MatchValue,
)

from ports.i_vector_store import IVectorStore
from domain.chunk import Chunk, ChunkMetadata
from domain.query import SearchResult


class QdrantStore(IVectorStore):
    """
    Векторное хранилище на базе Qdrant.
    """

    def __init__(self, host: str = "localhost", port: int = 6333):
        self._client = QdrantClient(host=host, port=port)
        print(f"[QdrantStore] Подключен к {host}:{port}")

        try:
            self._client.get_collections()
            print("[QdrantStore] ✅ Qdrant доступен")
        except Exception as e:
            print(f"[QdrantStore] ⚠️ Ошибка подключения: {e}")

    @property
    def client(self) -> QdrantClient:
        """Доступ к QdrantClient для обратной совместимости (deprecated)."""
        return self._client

    def create_collection(self, name: str, vector_size: int) -> None:
        if self.collection_exists(name):
            print(f"[QdrantStore] Коллекция {name} уже существует")
            return

        self._client.create_collection(
            collection_name=name,
            vectors_config=VectorParams(
                size=vector_size,
                distance=Distance.COSINE,
            ),
        )
        print(f"[QdrantStore] ✅ Создана коллекция {name}")

    def upsert(self, collection: str, chunks: List[Chunk]) -> None:
        if not chunks:
            return

        if not self.collection_exists(collection):
            raise ValueError(f"Коллекция {collection} не существует")

        points = []
        for chunk in chunks:
            if chunk.vector is None:
                raise ValueError(f"Чанк {chunk.id} не имеет вектора")

            points.append(
                PointStruct(
                    id=chunk.id,
                    vector=chunk.vector,
                    payload={
                        "text": chunk.text,
                        **chunk.metadata.model_dump(),
                    }
                )
            )

        self._client.upsert(
            collection_name=collection,
            points=points,
        )
        print(f"[QdrantStore] ✅ Добавлено {len(points)} точек в {collection}")

    def search(
        self,
        collection: str,
        vector: List[float],
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """
        Ищет похожие чанки. Возвращает SearchResult с оценкой релевантности.
        """
        if not self.collection_exists(collection):
            return []

        # Строим фильтр для Qdrant
        qdrant_filter = None
        if filters:
            conditions = []
            for key, value in filters.items():
                conditions.append(
                    FieldCondition(
                        key=key,
                        match=MatchValue(value=value)
                    )
                )
            qdrant_filter = Filter(must=conditions)

        results = self._client.query_points(
            collection_name=collection,
            query=vector,
            limit=limit,
            query_filter=qdrant_filter,
        )

        search_results = []
        for scored_point in results.points:
            payload = scored_point.payload
            metadata = ChunkMetadata.model_validate(payload)

            chunk = Chunk(
                id=scored_point.id,
                text=payload.get("text", ""),
                metadata=metadata,
                vector=scored_point.vector,
            )

            search_results.append(
                SearchResult(
                    chunk=chunk,
                    score=scored_point.score if hasattr(scored_point, 'score') else 0.0,
                )
            )

        return search_results

    def delete(self, collection: str, filter_condition: Dict[str, Any]) -> int:
        if not self.collection_exists(collection):
            return 0

        conditions = []
        for key, value in filter_condition.items():
            conditions.append(
                FieldCondition(
                    key=key,
                    match=MatchValue(value=value)
                )
            )
        qdrant_filter = Filter(must=conditions)

        # Сначала считаем, сколько точек будет удалено
        count_result = self._client.count(
            collection_name=collection,
            count_filter=qdrant_filter,
        )
        deleted_count = count_result.count

        self._client.delete(
            collection_name=collection,
            points_selector=FilterSelector(filter=qdrant_filter),
        )
        return deleted_count

    def collection_exists(self, name: str) -> bool:
        collections = self._client.get_collections().collections
        return any(c.name == name for c in collections)

    def delete_collection(self, name: str) -> None:
        """Удаляет коллекцию целиком."""
        if self.collection_exists(name):
            self._client.delete_collection(collection_name=name)
            print(f"[QdrantStore] ✅ Удалена коллекция {name}")

    def get_collections(self) -> List[Dict[str, Any]]:
        """
        Возвращает список всех коллекций с метаинформацией.
        """
        collections_info = self._client.get_collections().collections
        result = []
        for c in collections_info:
            try:
                info = self._client.get_collection(c.name)
                result.append({
                    "name": c.name,
                    "points_count": info.points_count,
                    "vector_size": info.config.params.vectors.size,
                })
            except Exception:
                result.append({
                    "name": c.name,
                    "points_count": 0,
                    "vector_size": 0,
                })
        return result

