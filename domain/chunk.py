from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator
import uuid
from .enums import ChunkType, Language


class ChunkMetadata(BaseModel):
    """Метаданные чанка."""
    file_path: str = Field(description="Путь к файлу")
    repo_name: str = Field(description="Имя репозитория")
    chunk_type: ChunkType = Field(description="Тип чанка")
    start_line: int = Field(ge=1, description="Начальная строка")
    end_line: int = Field(ge=1, description="Конечная строка")
    language: Language = Field(description="Язык программирования")
    function_name: Optional[str] = Field(default=None, description="Имя функции")
    class_name: Optional[str] = Field(default=None, description="Имя класса")
    docstring: Optional[str] = Field(default=None, description="Докстринг")
    
    @field_validator('end_line')
    @classmethod
    def validate_line_range(cls, v: int, info) -> int:
        start_line = info.data.get('start_line')
        if start_line is not None and v < start_line:
            raise ValueError(f'end_line ({v}) must be >= start_line ({start_line})')
        return v


class Chunk(BaseModel):
    """Полный чанк: код + метаданные + вектор."""
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="UUID чанка")
    text: str = Field(description="Код")
    metadata: ChunkMetadata = Field(description="Метаданные")
    vector: Optional[List[float]] = Field(default=None, description="Вектор")
    created_at: datetime = Field(default_factory=datetime.now, description="Время создания")
    
    def to_vector_point(self) -> tuple:
        """Подготавливает данные для Qdrant."""
        return (
            self.id,
            self.vector,
            {
                "text": self.text,
                **self.metadata.model_dump(),
            }
        )
    
    @classmethod
    def from_vector_point(cls, point_id: str, vector: List[float], payload: Dict[str, Any]) -> "Chunk":
        """Восстанавливает чанк из Qdrant."""
        return cls(
            id=point_id,
            text=payload.get("text", ""),
            metadata=ChunkMetadata.model_validate(payload),
            vector=vector,
        )
    
