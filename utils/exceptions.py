"""
Исключения для проекта.
"""


class ParseError(Exception):
    """Ошибка парсинга кода."""
    pass


class ChunkingError(Exception):
    """Ошибка нарезки кода на чанки."""
    pass


class EmbeddingError(Exception):
    """Ошибка генерации эмбеддингов."""
    pass


class RepositoryError(Exception):
    """Ошибка работы с репозиторием."""
    pass


class ConfigError(Exception):
    """Ошибка конфигурации."""
    pass
