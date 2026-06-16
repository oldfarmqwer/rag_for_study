"""
Интерфейс для парсера кода.
"""

from abc import ABC, abstractmethod
from typing import Any, List
from domain.enums import Language


class IParser(ABC):
    """
    Интерфейс парсера.
    """
    
    @abstractmethod
    def parse(self, content: str, language: Language) -> Any:
        """
        Парсит код и возвращает AST.
        
        Args:
            content: Исходный код
            language: Язык программирования
            
        Returns:
            AST (структура зависит от парсера)
            
        Raises:
            ParseError: Если не удалось распарсить код
        """
        pass
    
    @abstractmethod
    def supports_language(self, language: Language) -> bool:
        """
        Проверяет, поддерживает ли парсер указанный язык.
        """
        pass

    @abstractmethod
    def extract_functions(self, tree: Any) -> List[dict]:
        """
        Извлекает функции из AST.

        Args:
            tree: AST дерево

        Returns:
            Список словарей с информацией о функциях
        """
        pass

    @abstractmethod
    def extract_classes(self, tree: Any) -> List[dict]:
        """
        Извлекает классы из AST.

        Args:
            tree: AST дерево

        Returns:
            Список словарей с информацией о классах
        """
        pass

    @abstractmethod
    def extract_imports(self, tree: Any, content: str) -> List[dict]:
        """
        Извлекает импорты из AST.

        Args:
            tree: AST дерево
            content: Исходный код (для определения границ импортов)

        Returns:
            Список словарей с информацией об импортах
        """
        pass

