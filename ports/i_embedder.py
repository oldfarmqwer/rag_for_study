"""
Интерфейс для эмбеддера.
"""

from abc import ABC, abstractmethod
from typing import List


class IEmbedder(ABC):
    """
    Интерфейс эмбеддера.
    """
    
    @abstractmethod
    def encode(self, text: str) -> List[float]:
        """
        Превращает один текст в вектор.
        
        Args:
            text: Входной текст
            
        Returns:
            Вектор (список чисел с плавающей точкой)
        """
        pass
    
    @abstractmethod
    def encode_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Превращает много текстов в векторы.
        Args:
            texts: Список текстов
            
        Returns:
            Список векторов
        """
        pass
    
    @property
    @abstractmethod
    def dimension(self) -> int:
        """
        Размерность вектора. Зависит от модели.
        """
        pass
    
    @property
    @abstractmethod
    def model_name(self) -> str:
        """Имя модели."""
        pass