"""
Модели для работы с Git-репозиториями (Pydantic версия).
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from .enums import Language


class FileInfo(BaseModel):
    """Информация об одном файле в репозитории."""
    
    path: str = Field(description="Путь к файлу")
    content: str = Field(description="Содержимое файла")
    language: Language = Field(description="Язык программирования")
    size_bytes: int = Field(ge=0, description="Размер в байтах")
    lines_count: int = Field(ge=0, description="Количество строк")
    last_commit_hash: Optional[str] = Field(default=None, description="Хеш последнего коммита")


class Repository(BaseModel):
    """Модель Git-репозитория."""
    
    name: str = Field(description="Уникальное имя репозитория")
    url: Optional[str] = Field(default=None, description="URL для клонирования")
    path: Optional[str] = Field(default=None, description="Локальный путь")
    languages: Optional[List[Language]] = Field(default=None, description="Языки в репозитории")
    last_indexed: Optional[datetime] = Field(default=None, description="Дата последней индексации")
    chunks_count: int = Field(default=0, ge=0, description="Количество чанков")
    branch: str = Field(default="main", description="Активная ветка")
    
    def get_collection_name(self) -> str:
        """Возвращает имя коллекции в Qdrant."""
        safe_name = self.name.replace("/", "_").replace("-", "_")
        return f"repo_{safe_name}"