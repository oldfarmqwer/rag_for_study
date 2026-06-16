"""
Интерфейс для чанкера (нарезчика кода).
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any
from domain.chunk import Chunk
from domain.repository import FileInfo


class IChunker(ABC):
    """
    Интерфейс чанкера.
    
    Разные стратегии нарезки кода:
    - по AST (умная, нарезка по функциям/классам)
    - по фиксированному размеру (простая, но может разорвать функцию)
    - семантическая (на основе смысловых границ)
    """
    
    @abstractmethod
    def chunk_file(self, file_info: FileInfo) -> List[Chunk]:
        """
        Разбивает файл на чанки.
        
        Args:
            file_info: Информация о файле (путь, содержимое, язык)
            
        Returns:
            Список чанков для этого файла
        """
        pass
    
    @abstractmethod
    def chunk_text(self, text: str, metadata: Dict[str, Any]) -> List[Chunk]:
        """
        Разбивает произвольный текст на чанки.
        
        Используется, когда нужно проиндексировать не-код (README, документацию).
        
        Args:
            text: Текст для разбиения
            metadata: Базовые метаданные (к ним добавится информация о чанке)
            
        Returns:
            Список чанков
        """
        pass
    
    @property
    @abstractmethod
    def max_chunk_size(self) -> int:
        """Максимальный размер чанка в токенах (примерно 500-2000)."""
        pass