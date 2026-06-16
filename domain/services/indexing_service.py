"""
Сервис индексации — координирует:
- Сканирование файлов проекта
- Нарезку кода на чанки
- Генерацию эмбеддингов
- Сохранение в векторное хранилище
"""

import os
import re
from typing import List, Optional

from domain.repository import FileInfo, Repository
from domain.enums import Language, ChunkType
from domain.chunk import Chunk, ChunkMetadata
from ports.i_chunker import IChunker
from ports.i_embedder import IEmbedder
from ports.i_vector_store import IVectorStore


class IndexingService:
    """Сервис для индексации проектов."""

    def __init__(
        self,
        chunker: IChunker,
        embedder: IEmbedder,
        vector_store: IVectorStore,
    ):
        self._chunker = chunker
        self._embedder = embedder
        self._vector_store = vector_store

    def index_project(self, repo_path: str, repo_name: str) -> int:
        """Индексирует проект: сканирование → нарезка → эмбеддинги → сохранение."""
        files = self._find_project_files(repo_path)
        if not files:
            return 0

        chunks = self._chunk_files(files, repo_name)
        if not chunks:
            return 0

        self._embed_chunks(chunks)

        collection = Repository(name=repo_name).get_collection_name()
        if not self._vector_store.collection_exists(collection):
            self._vector_store.create_collection(collection, self._embedder.dimension)
        self._vector_store.upsert(collection, chunks)

        return len(chunks)

    def _find_project_files(self, repo_path: str) -> List[FileInfo]:
        """Собирает все .py и README файлы в папке проекта."""
        files = []
        readme_names = {'readme.md', 'readme.rst', 'readme.txt'}
        for root, dirs, filenames in os.walk(repo_path):
            dirs[:] = [d for d in dirs if not d.startswith('.') and d != '__pycache__']
            for filename in filenames:
                filepath = os.path.join(root, filename)
                rel_path = os.path.relpath(filepath, repo_path)

                if filename.endswith('.py'):
                    try:
                        with open(filepath, 'r', encoding='utf-8') as f:
                            content = f.read()
                    except Exception:
                        continue
                    files.append(FileInfo(
                        path=rel_path,
                        content=content,
                        language=Language.PYTHON,
                        size_bytes=len(content),
                        lines_count=content.count('\n') + 1,
                    ))
                elif filename.lower() in readme_names:
                    try:
                        with open(filepath, 'r', encoding='utf-8') as f:
                            content = f.read()
                    except Exception:
                        continue
                    prefixed = f"[ДОКУМЕНТАЦИЯ {rel_path}]\n{content}"
                    files.append(FileInfo(
                        path=rel_path,
                        content=prefixed,
                        language=Language.UNKNOWN,
                        size_bytes=len(content),
                        lines_count=content.count('\n') + 1,
                    ))
        return files

    def _chunk_files(self, files: List[FileInfo], repo_name: str) -> List[Chunk]:
        """Нарезает файлы на чанки + разбивает README по секциям."""
        all_chunks = []
        for file_info in files:
            if file_info.language == Language.UNKNOWN:
                readme_chunks = self._chunk_readme(
                    text=file_info.content,
                    file_path=file_info.path,
                    repo_name=repo_name,
                )
                all_chunks.extend(readme_chunks)
            else:
                chunks = self._chunker.chunk_file(file_info)
                for chunk in chunks:
                    chunk.metadata.repo_name = repo_name
                all_chunks.extend(chunks)
        return all_chunks

    def _chunk_readme(self, text: str, file_path: str, repo_name: str) -> List[Chunk]:
        """Разбивает README на секции по заголовкам ##."""
        chunks = []
        lines = text.split('\n')
        current_section_lines = []
        current_title = "Введение"
        line_num = 0
        section_start = 1

        for i, line in enumerate(lines):
            line_num = i + 1
            if re.match(r'^#{2,4}\s', line):
                if current_section_lines:
                    section_text = '\n'.join(current_section_lines)
                    chunks.append(Chunk(
                        text=f"[ДОКУМЕНТАЦИЯ {file_path} — {current_title}]\n{section_text}",
                        metadata=ChunkMetadata(
                            file_path=file_path,
                            repo_name=repo_name,
                            chunk_type=ChunkType.DOCUMENTATION,
                            start_line=section_start,
                            end_line=line_num - 1,
                            language=Language.UNKNOWN,
                        ),
                    ))
                current_title = line.strip('#').strip()
                current_section_lines = [line]
                section_start = line_num
            else:
                current_section_lines.append(line)

        if current_section_lines:
            section_text = '\n'.join(current_section_lines)
            chunks.append(Chunk(
                text=f"[ДОКУМЕНТАЦИЯ {file_path} — {current_title}]\n{section_text}",
                metadata=ChunkMetadata(
                    file_path=file_path,
                    repo_name=repo_name,
                    chunk_type=ChunkType.DOCUMENTATION,
                    start_line=section_start,
                    end_line=line_num,
                    language=Language.UNKNOWN,
                ),
            ))
        return chunks

    def _embed_chunks(self, chunks: List[Chunk]) -> None:
        """Генерирует эмбеддинги для всех чанков."""
        texts = [c.text for c in chunks]
        vectors = self._embedder.encode_batch(texts)
        for i, vec in enumerate(vectors):
            chunks[i].vector = vec
