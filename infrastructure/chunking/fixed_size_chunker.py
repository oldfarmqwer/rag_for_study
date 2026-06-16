"""
Простая нарезка текста на чанки фиксированного размера.
"""

from typing import List, Dict, Any
from domain.chunk import Chunk, ChunkMetadata
from domain.repository import FileInfo
from domain.enums import ChunkType, Language
from ports.i_chunker import IChunker


class FixedSizeChunker(IChunker):
    """Нарезчик текста на чанки фиксированного размера."""
    
    def __init__(self, chunk_size: int = 1000, overlap: int = 200):
        self._chunk_size = chunk_size
        self._overlap = overlap
    
    def chunk_file(self, file_info: FileInfo) -> List[Chunk]:
        """Разбивает файл на чанки."""
        content = file_info.content
        
        if len(content) <= self._chunk_size:
            return self._create_single_chunk(file_info, content)
        
        chunks = []
        start = 0
        
        while start < len(content):
            end = min(start + self._chunk_size, len(content))
            chunk_text = content[start:end]
            
            chunk = self._create_chunk(
                file_info=file_info,
                text=chunk_text,
                start_line=self._count_lines(content[:start]) + 1,
                end_line=self._count_lines(content[:end]),
            )
            chunks.append(chunk)
            
            start += self._chunk_size - self._overlap
        
        return chunks

    def chunk_text(self, text: str, metadata: Dict[str, Any]) -> List[Chunk]:
        """Разбивает произвольный текст на чанки."""
        chunks = []
        lines = text.splitlines()
    
        language = metadata.get("language", Language.UNKNOWN)
        if not isinstance(language, Language):
            language = Language.UNKNOWN
    
        current_chunk_lines = []
        current_size = 0
        chunk_start_line = 1
    
        for i, line in enumerate(lines):
            line_len = len(line) + 1
        
            if current_size + line_len > self._chunk_size and current_chunk_lines:
                chunk_text = "\n".join(current_chunk_lines)
                chunk_metadata = ChunkMetadata(
                    file_path=metadata.get("file_path", "unknown"),
                    repo_name=metadata.get("repo_name", "unknown"),
                    chunk_type=ChunkType.UNKNOWN,
                    start_line=chunk_start_line,
                    end_line=chunk_start_line + len(current_chunk_lines) - 1,
                    language=language,
                )
                chunks.append(Chunk(text=chunk_text, metadata=chunk_metadata))
            
                # Overlap: оставляем последние строки для перекрытия
                overlap_lines = []
                overlap_size = 0
                for cl in reversed(current_chunk_lines):
                    if overlap_size + len(cl) + 1 > self._overlap:
                        break
                    overlap_lines.insert(0, cl)
                    overlap_size += len(cl) + 1
            
                current_chunk_lines = overlap_lines + [line] if overlap_lines else [line]
                current_size = overlap_size + line_len if overlap_lines else line_len
                chunk_start_line = i + 1 - len(current_chunk_lines) + 1
            else:
                if not current_chunk_lines:
                    chunk_start_line = i + 1
                current_chunk_lines.append(line)
                current_size += line_len
    
        if current_chunk_lines:
            chunk_text = "\n".join(current_chunk_lines)
            chunk_metadata = ChunkMetadata(
                file_path=metadata.get("file_path", "unknown"),
                repo_name=metadata.get("repo_name", "unknown"),
                chunk_type=ChunkType.UNKNOWN,
                start_line=chunk_start_line,
                end_line=chunk_start_line + len(current_chunk_lines) - 1,
                language=language,
            )
            chunks.append(Chunk(text=chunk_text, metadata=chunk_metadata))
    
        return chunks

    def _create_single_chunk(self, file_info: FileInfo, content: str) -> List[Chunk]:
        """Создаёт один чанк для маленького файла."""
        return [
            self._create_chunk(
                file_info=file_info,
                text=content,
                start_line=1,
                end_line=content.count("\n") + 1,
            )
        ]
    
    def _create_chunk(
        self,
        file_info: FileInfo,
        text: str,
        start_line: int,
        end_line: int,
    ) -> Chunk:
        """Создаёт чанк с метаданными (ID генерируется автоматически)."""
        metadata = ChunkMetadata(
            file_path=file_info.path,
            repo_name="",
            chunk_type=ChunkType.UNKNOWN,
            start_line=start_line,
            end_line=end_line,
            language=file_info.language,
        )
        return Chunk(
            text=text,
            metadata=metadata,
        )
    
    def _count_lines(self, text: str) -> int:
        return text.count("\n")

    @property
    def max_chunk_size(self) -> int:
        return self._chunk_size