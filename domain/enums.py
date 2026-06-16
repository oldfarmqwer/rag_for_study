from enum import Enum


class ChunkType(Enum):
    """Тип чанка (куска кода)."""
    FUNCTION = "function"
    CLASS = "class"
    IMPORT = "import"
    METHOD = "method"
    FILE_HEADER = "file_header"
    DOCUMENTATION = "documentation"
    UNKNOWN = "unknown"


class Language(Enum):
    """Языки программирования."""
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    RUST = "rust"
    GO = "go"
    JAVA = "java"
    UNKNOWN = "unknown"


class SearchStrategy(Enum):
    """Стратегии поиска."""
    VECTOR = "vector"
    HYBRID = "hybrid"
    KEYWORD = "keyword"


class LLMProvider(Enum):
    """Провайдеры LLM."""
    OLLAMA = "ollama"
    OPENAI = "openai"
    LOCAL = "local"