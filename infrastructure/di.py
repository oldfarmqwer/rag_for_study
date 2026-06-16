"""
DI-контейнер — фабрика компонентов с ленивой загрузкой.
"""

from typing import Optional
from config import settings
from ports.i_embedder import IEmbedder
from ports.i_vector_store import IVectorStore
from ports.i_chunker import IChunker
from ports.i_llm import ILLM
from ports.i_parser import IParser
from domain.services.indexing_service import IndexingService
from domain.services.search_service import SearchService
from domain.services.chat_service import ChatService


class Container:
    """Контейнер зависимостей с ленивой инициализацией."""

    def __init__(self):
        self._embedder: Optional[IEmbedder] = None
        self._vector_store: Optional[IVectorStore] = None
        self._chunker: Optional[IChunker] = None
        self._llm: Optional[ILLM] = None
        self._parser: Optional[IParser] = None
        self._indexing_service: Optional[IndexingService] = None
        self._search_service: Optional[SearchService] = None
        self._chat_service: Optional[ChatService] = None

    def get_parser(self) -> IParser:
        if self._parser is None:
            from infrastructure.parsing.python_ast_parser import PythonASTParser
            self._parser = PythonASTParser()
        return self._parser

    def get_embedder(self) -> IEmbedder:
        if self._embedder is None:
            from infrastructure.embedding.sentence_transformer_embedder import SentenceTransformerEmbedder
            print("🧠 Загрузка эмбеддера через SentenceTransformer...")
            self._embedder = SentenceTransformerEmbedder(
                model_name=settings.embedding_model,
                hf_token=settings.hf_token,
            )
        return self._embedder

    def get_vector_store(self) -> IVectorStore:
        if self._vector_store is None:
            from infrastructure.vector_store.qdrant_store import QdrantStore
            self._vector_store = QdrantStore(
                host=settings.qdrant_host,
                port=settings.qdrant_port,
            )
        return self._vector_store

    def get_chunker(self) -> IChunker:
        if self._chunker is None:
            from infrastructure.chunking.ast_chunker import ASTChunker
            parser = self.get_parser()
            self._chunker = ASTChunker(
                parser=parser,
                max_chunk_size=settings.chunk_max_tokens,
            )
        return self._chunker

    def get_llm(self) -> ILLM:
        if self._llm is None:
            from infrastructure.llm.ollama_llm import OllamaLLM
            self._llm = OllamaLLM(
                model_name=settings.ollama_model,
                host=settings.ollama_host,
                timeout=300,
            )
        return self._llm

    def get_indexing_service(self) -> IndexingService:
        if self._indexing_service is None:
            self._indexing_service = IndexingService(
                chunker=self.get_chunker(),
                embedder=self.get_embedder(),
                vector_store=self.get_vector_store(),
            )
        return self._indexing_service

    def get_search_service(self) -> SearchService:
        if self._search_service is None:
            self._search_service = SearchService(
                embedder=self.get_embedder(),
                vector_store=self.get_vector_store(),
            )
        return self._search_service

    def get_chat_service(self) -> ChatService:
        if self._chat_service is None:
            self._chat_service = ChatService(
                search_service=self.get_search_service(),
                llm=self.get_llm(),
            )
        return self._chat_service


# Глобальный экземпляр контейнера
container = Container()
