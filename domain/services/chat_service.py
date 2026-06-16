"""
Сервис чата — объединяет поиск + LLM для ответов на вопросы.
"""

from typing import List, Optional

from domain.chunk import Chunk
from domain.enums import ChunkType
from ports.i_llm import ILLM
from .search_service import SearchService


SYSTEM_PROMPT = """Ты — ассистент по анализу кода. Отвечай на русском языке.

ВАЖНЫЕ ПРАВИЛА:
1. Отвечай ТОЛЬКО на основе кода и документации из контекста ниже
2. Если в контексте нет информации — скажи: "В предоставленном коде нет информации по этому вопросу"
3. НЕ выдумывай то, чего нет в контексте
4. Ссылайся на конкретные файлы, функции, классы и документацию из контекста
5. Если в контексте есть README или документация — обязательно используй её для ответа
6. Будь кратким и точным"""


class ChatService:
    """Сервис для ответов на вопросы по коду."""

    def __init__(
        self,
        search_service: SearchService,
        llm: ILLM,
    ):
        self._search_service = search_service
        self._llm = llm

    def ask(
        self,
        question: str,
        repo_name: Optional[str] = None,
        limit: int = 7,
        fallback_to_readme: bool = True,
    ) -> str:
        """Задаёт вопрос и возвращает ответ с контекстом из кода."""
        chunks = self._search_service.search_chunks(question, repo_name, limit=limit)

        if not chunks and fallback_to_readme:
            # Пробуем найти README
            readme_chunks = self._search_service.search_chunks(
                "README документация проект", repo_name, limit=3
            )
            chunks = [c for c in readme_chunks
                     if c.metadata.chunk_type == ChunkType.DOCUMENTATION]

        if not chunks:
            return "❌ Не найдено релевантного кода"

        context = self._search_service.build_context(chunks)

        prompt = f"""{SYSTEM_PROMPT}

Контекст (код из репозитория):
{context}

Вопрос: {question}

Ответ:"""

        return self._llm.generate(prompt)
