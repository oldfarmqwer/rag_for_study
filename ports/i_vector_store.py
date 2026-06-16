from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from domain.chunk import Chunk
from domain.query import SearchResult


class IVectorStore(ABC):
    """Интерфейс векторного хранилища."""
    
    @abstractmethod
    def create_collection(self, name: str, vector_size: int) -> None:
        """Создаёт коллекцию для хранения векторов."""
        pass

    @abstractmethod
    def upsert(self, collection: str, chunks: List[Chunk]) -> None:
        """Добавляет или обновляет чанки в коллекции."""
        pass
    
    @abstractmethod
    def search(
        self, 
        collection: str, 
        vector: List[float], 
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """Ищет чанки, похожие на данный вектор. Возвращает результаты с оценкой релевантности."""
        pass

    @abstractmethod
    def delete(self, collection: str, filter_condition: Dict[str, Any]) -> int:
        """Удаляет чанки из коллекции по фильтру."""
        pass

    @abstractmethod
    def collection_exists(self, name: str) -> bool:
        """Проверяет, существует ли коллекция."""
        pass

    @abstractmethod
    def delete_collection(self, name: str) -> None:
        """Удаляет коллекцию целиком."""
        pass

    @abstractmethod
    def get_collections(self) -> List[Dict[str, Any]]:
        """Возвращает список всех коллекций с метаинформацией (имя, размерность, количество точек)."""
        pass
