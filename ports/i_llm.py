"""
Интерфейс для языковой модели (LLM).
"""

from abc import ABC, abstractmethod
from typing import List
from domain.query import SearchResult


class ILLM(ABC):
    """
    Интерфейс LLM.
    """
    
    @abstractmethod
    def generate(self, prompt: str) -> str:
        """
        Генерирует ответ на промпт.
        
        Args:
            prompt: Полный промпт для модели
            
        Returns:
            Сгенерированный ответ
        """
        pass
    
    @abstractmethod
    def answer_with_context(self, question: str, chunks: List[SearchResult]) -> str:
        """
        Формирует ответ на вопрос на основе найденных чанков кода.
        
        Args:
            question: Вопрос пользователя
            chunks: Найденные релевантные чанки
            
        Returns:
            Сгенерированный ответ
        """
        pass
    
    @property
    @abstractmethod
    def max_context_length(self) -> int:
        """Максимальная длина контекста в токенах."""
        pass