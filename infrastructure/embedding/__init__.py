"""
Фабрика для создания эмбеддера с настройками из конфигурации.
"""

from typing import Optional
from config import settings
from .sentence_transformer_embedder import SentenceTransformerEmbedder


def create_embedder(
    model_name: Optional[str] = None,
    hf_token: Optional[str] = None,
    device: Optional[str] = None
) -> SentenceTransformerEmbedder:
    """
    Создает эмбеддер с настройками из config.
    Если параметры не указаны, используются значения из .env.
    """
    return SentenceTransformerEmbedder(
        model_name=model_name or settings.embedding_model,
        hf_token=hf_token or settings.hf_token,
        device=device
    )