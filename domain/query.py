"""
Модели для поисковых запросов и результатов.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from .chunk import Chunk
from .enums import SearchStrategy


class SearchQuery(BaseModel):
    """Модель поискового запроса."""
    
    text: str = Field(min_length=1, description="Текст вопроса")
    repo_name: str = Field(description="Имя репозитория для поиска")
    limit: int = Field(default=10, ge=1, le=100, description="Количество результатов")
    strategy: SearchStrategy = Field(default=SearchStrategy.VECTOR, description="Стратегия поиска")
    filters: Optional[Dict[str, Any]] = Field(default=None, description="Дополнительные фильтры")
    min_score: float = Field(default=0.0, ge=0.0, le=1.0, description="Минимальный порог релевантности")


class SearchResult(BaseModel):
    """Результат поиска - один найденный чанк с оценкой."""
    
    chunk: Chunk = Field(description="Найденный чанк")
    score: float = Field(ge=0.0, le=1.0, description="Оценка релевантности")
    reason: Optional[str] = Field(default=None, description="Почему релевантен")
    
    def __lt__(self, other: "SearchResult") -> bool:
        """Сортировка по возрастанию score."""
        return self.score < other.score