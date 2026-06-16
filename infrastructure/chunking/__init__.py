"""
Пакет для нарезки кода на чанки.
"""

from .fixed_size_chunker import FixedSizeChunker
from .ast_chunker import ASTChunker

__all__ = ["FixedSizeChunker", "ASTChunker"]