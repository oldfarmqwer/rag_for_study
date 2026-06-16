"""ASTChunker — нарезка кода по AST-узлам.

Использует IParser для нарезки кода:
- Для поддерживаемых языков — нарезка по функциям, классам, методам
- Для неподдерживаемых — fallback на нарезку по строкам
"""

from typing import List, Dict, Any, Optional
from domain.chunk import Chunk, ChunkMetadata
from domain.repository import FileInfo
from domain.enums import ChunkType, Language
from ports.i_chunker import IChunker
from ports.i_parser import IParser
from utils.exceptions import ParseError


class ASTChunker(IChunker):
    """Нарезка кода по AST-узлам (функциям, классам, методам)."""

    def __init__(
        self,
        parser: IParser,
        max_chunk_size: int = 1500,
        max_lines: int = 100,
    ):
        self._parser = parser
        self._max_chunk_size = max_chunk_size
        self._max_lines = max_lines

    def chunk_file(self, file_info: FileInfo) -> List[Chunk]:
        if self._parser.supports_language(file_info.language):
            return self._chunk_with_ast(file_info)
        else:
            return self._chunk_fallback(file_info)

    def chunk_text(self, text: str, metadata: Dict[str, Any]) -> List[Chunk]:
        chunks = []
        lines = text.splitlines()
        language = metadata.get("language", Language.UNKNOWN)
        if not isinstance(language, Language):
            language = Language.UNKNOWN

        current_chunk_lines = []
        current_size = 0

        for i, line in enumerate(lines):
            line_len = len(line) + 1

            if current_size + line_len > self._max_chunk_size and current_chunk_lines:
                chunk_text = "\n".join(current_chunk_lines)
                chunk_metadata = ChunkMetadata(
                    file_path=metadata.get("file_path", "unknown"),
                    repo_name=metadata.get("repo_name", "unknown"),
                    chunk_type=ChunkType.UNKNOWN,
                    start_line=i - len(current_chunk_lines) + 1,
                    end_line=i,
                    language=language,
                )
                chunks.append(Chunk(text=chunk_text, metadata=chunk_metadata))

                current_chunk_lines = [line]
                current_size = line_len
            else:
                current_chunk_lines.append(line)
                current_size += line_len

        # Последний чанк
        if current_chunk_lines:
            chunk_text = "\n".join(current_chunk_lines)
            chunk_metadata = ChunkMetadata(
                file_path=metadata.get("file_path", "unknown"),
                repo_name=metadata.get("repo_name", "unknown"),
                chunk_type=ChunkType.UNKNOWN,
                start_line=len(lines) - len(current_chunk_lines) + 1,
                end_line=len(lines),
                language=language,
            )
            chunks.append(Chunk(text=chunk_text, metadata=chunk_metadata))

        return chunks

    @property
    def max_chunk_size(self) -> int:
        return self._max_chunk_size

    @property
    def parser(self) -> IParser:
        return self._parser

    def _chunk_with_ast(self, file_info: FileInfo) -> List[Chunk]:
        try:
            tree = self._parser.parse(file_info.content, file_info.language)
        except ParseError as e:
            print(f"[ASTChunker] ⚠️ Не удалось распарсить {file_info.path}: {e}")
            print(f"[ASTChunker]    Использую fallback-нарезку")
            return self._chunk_fallback(file_info)

        chunks: List[Chunk] = []
        lines = file_info.content.splitlines()

        ast_nodes = self._extract_ast_nodes(file_info.content, tree)

        # Если нет значимых узлов — fallback
        if not ast_nodes:
            return self._chunk_fallback(file_info)

        ast_nodes.sort(key=lambda n: n["start_line"])

        last_end = 1
        for node in ast_nodes:
            if node["start_line"] > last_end:
                gap_chunks = self._create_gap_chunk(
                    file_info=file_info,
                    lines=lines,
                    start_line=last_end,
                    end_line=node["start_line"] - 1,
                )
                chunks.extend(gap_chunks)

            chunk = self._create_chunk_from_node(
                file_info=file_info,
                node=node,
                lines=lines,
            )
            if chunk:
                chunks.append(chunk)

            last_end = node["end_line"] + 1

        if last_end <= len(lines):
            gap_chunks = self._create_gap_chunk(
                file_info=file_info,
                lines=lines,
                start_line=last_end,
                end_line=len(lines),
            )
            chunks.extend(gap_chunks)

        return chunks

    def _extract_ast_nodes(self, content: str, tree: Any) -> List[Dict[str, Any]]:
        nodes = []

        for func in self._parser.extract_functions(tree):
            node = {
                "type": ChunkType.METHOD if func.get("is_method") else ChunkType.FUNCTION,
                "name": func["name"],
                "start_line": func["start_line"],
                "end_line": func["end_line"],
                "docstring": func.get("docstring"),
                "class_name": func.get("class_name"),
                "decorators": func.get("decorators", []),
            }
            nodes.append(node)

        for cls in self._parser.extract_classes(tree):
            node = {
                "type": ChunkType.CLASS,
                "name": cls["name"],
                "start_line": cls["start_line"],
                "end_line": cls["end_line"],
                "docstring": cls.get("docstring"),
                "bases": cls.get("bases", []),
            }
            nodes.append(node)

        try:
            import_nodes = self._parser.extract_imports(tree, content)
            for imp in import_nodes:
                nodes.append({
                    "type": ChunkType.IMPORT,
                    "name": imp.get("name"),
                    "start_line": imp["start_line"],
                    "end_line": imp["end_line"],
                    "docstring": None,
                })
        except Exception:
            pass

        return nodes

    def _create_chunk_from_node(
        self,
        file_info: FileInfo,
        node: Dict[str, Any],
        lines: List[str],
    ) -> Optional[Chunk]:
        try:
            start = node["start_line"] - 1
            end = node["end_line"]
            chunk_text = "\n".join(lines[start:end])

            if not chunk_text.strip():
                return None

            chunk_type = node["type"]

            metadata = ChunkMetadata(
                file_path=file_info.path,
                repo_name="",
                chunk_type=chunk_type,
                start_line=node["start_line"],
                end_line=node["end_line"],
                language=file_info.language,
                function_name=node.get("name") if chunk_type in (ChunkType.FUNCTION, ChunkType.METHOD) else None,
                class_name=node.get("class_name"),
                docstring=node.get("docstring"),
            )

            return Chunk(text=chunk_text, metadata=metadata)

        except Exception as e:
            print(f"[ASTChunker] ⚠️ Ошибка создания чанка из узла {node.get('name')}: {e}")
            return None

    def _create_gap_chunk(
        self,
        file_info: FileInfo,
        lines: List[str],
        start_line: int,
        end_line: int,
    ) -> List[Chunk]:
        if start_line > end_line:
            return []

        start = start_line - 1
        chunk_text = "\n".join(lines[start:end_line])

        if not chunk_text.strip():
            return []

        if len(chunk_text) > self._max_chunk_size:
            return self._split_large_gap(
                file_info=file_info,
                text=chunk_text,
                base_start_line=start_line,
                lines=lines[start:end_line],
            )

        metadata = ChunkMetadata(
            file_path=file_info.path,
            repo_name="",
            chunk_type=ChunkType.FILE_HEADER,
            start_line=start_line,
            end_line=end_line,
            language=file_info.language,
        )

        return [Chunk(text=chunk_text, metadata=metadata)]

    def _split_large_gap(
        self,
        file_info: FileInfo,
        text: str,
        base_start_line: int,
        lines: List[str],
    ) -> List[Chunk]:
        chunks = []
        current_lines = []
        current_size = 0
        line_offset = 0

        for i, line in enumerate(lines):
            line_len = len(line) + 1
            if current_size + line_len > self._max_chunk_size and current_lines:
                chunk_text = "\n".join(current_lines)
                metadata = ChunkMetadata(
                    file_path=file_info.path,
                    repo_name="",
                    chunk_type=ChunkType.FILE_HEADER,
                    start_line=base_start_line + line_offset - len(current_lines) + 1,
                    end_line=base_start_line + line_offset,
                    language=file_info.language,
                )
                chunks.append(Chunk(text=chunk_text, metadata=metadata))
                current_lines = [line]
                current_size = line_len
            else:
                current_lines.append(line)
                current_size += line_len
            line_offset += 1

        if current_lines:
            chunk_text = "\n".join(current_lines)
            metadata = ChunkMetadata(
                file_path=file_info.path,
                repo_name="",
                chunk_type=ChunkType.FILE_HEADER,
                start_line=base_start_line + line_offset - len(current_lines),
                end_line=base_start_line + line_offset,
                language=file_info.language,
            )
            chunks.append(Chunk(text=chunk_text, metadata=metadata))

        return chunks

    def _chunk_fallback(self, file_info: FileInfo) -> List[Chunk]:
        chunks: List[Chunk] = []
        lines = file_info.content.splitlines()

        current_block: List[str] = []
        current_size = 0
        block_start_line = 1
        line_count = 0

        for i, line in enumerate(lines):
            line_len = len(line) + 1
            is_separator = line.strip() == ""

            if is_separator and current_block:
                # Пустая строка — завершаем блок
                block_text = "\n".join(current_block)
                chunk = self._create_fallback_chunk(
                    file_info=file_info,
                    text=block_text,
                    start_line=block_start_line,
                    end_line=block_start_line + len(current_block) - 1,
                )
                chunks.append(chunk)
                current_block = []
                current_size = 0
                block_start_line = i + 2
                line_count = 0
            elif current_size + line_len > self._max_chunk_size and current_block:
                # Превышен размер — сохраняем блок
                block_text = "\n".join(current_block)
                chunk = self._create_fallback_chunk(
                    file_info=file_info,
                    text=block_text,
                    start_line=block_start_line,
                    end_line=block_start_line + len(current_block) - 1,
                )
                chunks.append(chunk)
                current_block = [line]
                current_size = line_len
                block_start_line = i + 1
                line_count = 1
            else:
                current_block.append(line)
                current_size += line_len
                line_count += 1

        # Последний блок
        if current_block:
            block_text = "\n".join(current_block)
            chunk = self._create_fallback_chunk(
                file_info=file_info,
                text=block_text,
                start_line=block_start_line,
                end_line=block_start_line + len(current_block) - 1,
            )
            chunks.append(chunk)

        return chunks

    def _create_fallback_chunk(
        self,
        file_info: FileInfo,
        text: str,
        start_line: int,
        end_line: int,
    ) -> Chunk:
        """Создаёт чанк для fallback-нарезки."""
        metadata = ChunkMetadata(
            file_path=file_info.path,
            repo_name="",
            chunk_type=ChunkType.UNKNOWN,
            start_line=start_line,
            end_line=end_line,
            language=file_info.language,
        )
        return Chunk(text=text, metadata=metadata)

    def _count_lines(self, text: str) -> int:
        """Подсчитывает количество строк."""
        return text.count("\n")
