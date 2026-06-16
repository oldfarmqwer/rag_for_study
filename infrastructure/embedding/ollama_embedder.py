"""
Эмбеддер на основе Ollama API.

Не требует скачивания моделей через Hugging Face — использует модели,
загруженные в локальный Ollama (all-minilm, nomic-embed-text и т.д.).
"""

from typing import List, Optional
import requests

from ports.i_embedder import IEmbedder
from utils.exceptions import EmbeddingError


class OllamaEmbedder(IEmbedder):
    """
    Эмбеддер через Ollama API.
    
    Подключается к локальному серверу Ollama (http://localhost:11434).
    Не требует интернета после скачивания модели.
    """
    
    def __init__(
        self,
        model_name: str = "all-minilm:l6-v2",
        host: str = "http://localhost:11434",
    ):
        self._model_name = model_name
        self._host = host.rstrip("/")
        self._dimension = None
        
        print(f"[OllamaEmbedder] Подключение к {self._host}...")
        try:
            # Тестовый запрос для определения размерности
            resp = requests.post(
                f"{self._host}/api/embed",
                json={"model": model_name, "input": "test"},
                timeout=30
            )
            if resp.status_code == 200:
                data = resp.json()
                self._dimension = len(data["embeddings"][0])
                print(f"[OllamaEmbedder] ✅ Модель {model_name} доступна")
                print(f"[OllamaEmbedder]    Размерность: {self._dimension}")
            else:
                print(f"[OllamaEmbedder] ⚠️ Ошибка: {resp.status_code} - {resp.text}")
        except requests.exceptions.ConnectionError:
            print(f"[OllamaEmbedder] ⚠️ Ollama недоступен по адресу {self._host}")
        except Exception as e:
            print(f"[OllamaEmbedder] ⚠️ Ошибка: {e}")
    
    def encode(self, text: str) -> List[float]:
        """Создаёт эмбеддинг для одного текста."""
        resp = requests.post(
            f"{self._host}/api/embed",
            json={"model": self._model_name, "input": text},
            timeout=30
        )
        if resp.status_code != 200:
            raise EmbeddingError(f"Ошибка Ollama: {resp.status_code} - {resp.text}")
        return resp.json()["embeddings"][0]
    
    def encode_batch(self, texts: List[str]) -> List[List[float]]:
        """Создаёт эмбеддинги для нескольких текстов за один запрос."""
        resp = requests.post(
            f"{self._host}/api/embed",
            json={"model": self._model_name, "input": texts},
            timeout=60
        )
        if resp.status_code != 200:
            raise EmbeddingError(f"Ошибка Ollama: {resp.status_code} - {resp.text}")
        return resp.json()["embeddings"]
    
    @property
    def dimension(self) -> int:
        if self._dimension is None:
            raise RuntimeError(
                f"Не удалось определить размерность модели {self._model_name}. "
                f"Убедитесь, что Ollama доступен по адресу {self._host} "
                f"и модель {self._model_name} загружена."
            )
        return self._dimension
    
    @property
    def model_name(self) -> str:
        return self._model_name
