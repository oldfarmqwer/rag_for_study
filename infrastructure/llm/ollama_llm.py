"""
Реализация LLM через Ollama.
"""

from typing import List, Optional
import requests
import json

from ports.i_llm import ILLM
from domain.query import SearchResult


class OllamaLLM(ILLM):
    """
    LLM через Ollama API.
    
    Подключается к локальному серверу Ollama (по умолчанию http://localhost:11434).
    Поддерживает любые модели, загруженные в Ollama (codellama, llama3, mistral и т.д.).
    """
    
    def __init__(
        self,
        model_name: str = "codellama:7b",
        host: str = "http://localhost:11434",
        timeout: int = 120,
    ):
        self._model_name = model_name
        self._host = host.rstrip("/")
        self._timeout = timeout
        self._max_context_length = 8192  # codellama:7b поддерживает до 16k
        
        try:
            response = requests.get(f"{self._host}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get("models", [])
                available = [m["name"] for m in models]
                if model_name in available:
                    print(f"[OllamaLLM] ✅ Модель {model_name} доступна")
                else:
                    print(f"[OllamaLLM] ⚠️ Модель {model_name} не найдена среди {available}")
                    print(f"[OllamaLLM]    Загрузите: ollama pull {model_name}")
            else:
                print(f"[OllamaLLM] ⚠️ Ollama ответил кодом {response.status_code}")
        except requests.exceptions.ConnectionError:
            print(f"[OllamaLLM] ⚠️ Ollama недоступен по адресу {self._host}")
            print(f"[OllamaLLM]    Убедитесь, что Ollama запущен: docker run -d -p 11434:11434 ollama/ollama")
        except Exception as e:
            print(f"[OllamaLLM] ⚠️ Ошибка подключения к Ollama: {e}")
    
    def generate(self, prompt: str) -> str:
        """
        Генерирует ответ на промпт через Ollama.
        """
        response = requests.post(
            f"{self._host}/api/generate",
            json={
                "model": self._model_name,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "num_predict": 4096,
                    "num_ctx": 32768,
                }
            },
            timeout=self._timeout,
        )
        
        if response.status_code != 200:
            return f"❌ Ошибка LLM: {response.status_code} - {response.text}"
        
        return response.json().get("response", "")
    
    def answer_with_context(self, question: str, chunks: List[SearchResult]) -> str:
        """Формирует ответ на основе найденных чанков кода."""
        context_parts = []
        for i, result in enumerate(chunks):
            chunk = result.chunk
            meta = chunk.metadata
            context_parts.append(
                f"--- Чанк {i+1}: {meta.file_path}:{meta.start_line}-{meta.end_line} "
                f"({meta.chunk_type.value}: {meta.function_name or meta.class_name or 'код'}) ---\n"
                f"{chunk.text}\n"
            )
        
        context = "\n".join(context_parts)
        
        prompt = f"""Ты — ассистент по анализу кода. Отвечай на вопросы на основе предоставленного кода.

Контекст (код из репозитория):
{context}

Вопрос: {question}

Ответь подробно, ссылаясь на конкретные функции, классы и строки кода.
Если в контексте недостаточно информации, так и скажи."""

        return self.generate(prompt)
    
    @property
    def max_context_length(self) -> int:
        return self._max_context_length
