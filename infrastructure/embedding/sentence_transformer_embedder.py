"""
Реализация эмбеддера с поддержкой токена Hugging Face.
"""

from typing import List, Optional
from sentence_transformers import SentenceTransformer

from ports.i_embedder import IEmbedder


class SentenceTransformerEmbedder(IEmbedder):
    """
    Эмбеддер на основе sentence-transformers.
    Модель загружается локально, интернет не требуется после первого скачивания.
    """
    
    def __init__(
        self,
        model_name: str,
        hf_token: Optional[str] = None,
        device: Optional[str] = None
    ):
        self._model_name = model_name
        self._device = device

        # Аутентификация в Hugging Face — только если есть токен
        if hf_token:
            try:
                from huggingface_hub import login
                print("[Embedder] Аутентификация в Hugging Face...")
                login(hf_token, add_to_git_credential=False)
                print("[Embedder] ✅ Аутентификация успешна")
            except Exception as e:
                print(f"[Embedder] ⚠️ Не удалось аутентифицироваться: {e}")
                print(f"[Embedder]    Продолжаем без аутентификации — модель должна быть в локальном кэше")
                print(f"[Embedder] Загрузка модели {model_name}...")
        try:
            # Пробуем загрузить локально (без интернета)
            self._model = SentenceTransformer(model_name, device=device, local_files_only=True)
        except OSError:
            # Если модель не найдена локально — загружаем из интернета
            print(f"[Embedder] ⚠️ Модель не найдена локально, пробуем скачать...")
            try:
                self._model = SentenceTransformer(model_name, device=device)
            except Exception as e:
                print(f"[Embedder] ❌ Ошибка загрузки модели: {e}")
                print(f"[Embedder]    Убедитесь, что модель '{model_name}' скачана локально")
                print(f"[Embedder]    Или подключите интернет для первой загрузки")
                raise
        except Exception as e:
            print(f"[Embedder] ❌ Ошибка загрузки модели: {e}")
            print(f"[Embedder]    Убедитесь, что модель '{model_name}' скачана локально")
            print(f"[Embedder]    Или подключите интернет для первой загрузки")
            raise

        self._dimension = self._model.get_embedding_dimension()
        print(f"[Embedder] ✅ Модель загружена ({self._dimension}d)")
    
    def encode(self, text: str) -> List[float]:
        vector = self._model.encode(text).tolist()
        return vector
    
    def encode_batch(self, texts: List[str]) -> List[List[float]]:
        vectors = self._model.encode(texts).tolist()
        return vectors
    
    @property
    def dimension(self) -> int:
        return self._dimension
    
    @property
    def model_name(self) -> str:
        return self._model_name
    
    @property
    def device(self) -> str:
        return str(self._model.device)