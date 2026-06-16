"""
Парсер Python-кода с использованием встроенного модуля ast.
"""

import ast
from typing import Any, List, Optional, Tuple
from domain.enums import Language
from ports.i_parser import IParser
from utils.exceptions import ParseError


class PythonASTParser(IParser):
    """
    Парсер для Python с использованием ast.
    Умеет извлекать функции, классы, методы и их метаданные.
    """
    
    def parse(self, content: str, language: Language) -> ast.AST:
        """
        Парсит Python-код и возвращает AST.
        """
        if not self.supports_language(language):
            raise ParseError(f"Язык {language} не поддерживается")
        
        try:
            return ast.parse(content)
        except SyntaxError as e:
            raise ParseError(f"Ошибка синтаксиса: {e}")
    
    def supports_language(self, language: Language) -> bool:
        """Поддерживает только Python."""
        return language == Language.PYTHON
    
    def extract_functions(self, tree: ast.AST) -> List[dict]:
        """
        Извлекает все функции (на верхнем уровне и внутри классов).
        """
        functions = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # Извлекаем информацию о функции
                func_info = {
                    "name": node.name,
                    "start_line": node.lineno,
                    "end_line": node.end_lineno or node.lineno,
                    "docstring": ast.get_docstring(node),
                    "is_method": self._is_method(node, tree),
                    "class_name": self._get_class_name(node, tree),
                    "decorators": [d.id for d in node.decorator_list if isinstance(d, ast.Name)],
                    "params": [arg.arg for arg in node.args.args],
                    "returns": self._get_return_annotation(node),
                }
                functions.append(func_info)
        
        return functions
    
    def extract_classes(self, tree: ast.AST) -> List[dict]:
        """
        Извлекает все классы.
        """
        classes = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                class_info = {
                    "name": node.name,
                    "start_line": node.lineno,
                    "end_line": node.end_lineno or node.lineno,
                    "docstring": ast.get_docstring(node),
                    "bases": [b.id for b in node.bases if isinstance(b, ast.Name)],
                    "methods": [],
                }
                classes.append(class_info)
        
        return classes
    
    def extract_imports(self, tree: ast.AST, content: str) -> List[dict]:
        """Извлекает импорты из AST."""
        imports = []
        source_lines = content.splitlines()

        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                import_text = source_lines[node.lineno - 1]
                end_line = node.end_lineno or node.lineno
                if end_line > node.lineno:
                    import_text = "\n".join(source_lines[node.lineno - 1:end_line])

                imports.append({
                    "type": "import",
                    "name": None,
                    "start_line": node.lineno,
                    "end_line": end_line,
                    "docstring": None,
                    "text": import_text,
                })

        return imports

    def get_node_source(self, content: str, node: ast.AST) -> str:
        """
        Извлекает исходный код узла по номерам строк.
        """
        lines = content.splitlines()
        start = node.lineno - 1
        end = node.end_lineno or node.lineno
        return "\n".join(lines[start:end])
    
    def _is_method(self, node: ast.FunctionDef, tree: ast.AST) -> bool:
        """Проверяет, является ли функция методом класса."""
        for parent in ast.walk(tree):
            if isinstance(parent, ast.ClassDef):
                for child in parent.body:
                    if child is node:
                        return True
        return False
    
    def _get_class_name(self, node: ast.FunctionDef, tree: ast.AST) -> Optional[str]:
        """Возвращает имя класса, если функция является методом."""
        for parent in ast.walk(tree):
            if isinstance(parent, ast.ClassDef):
                for child in parent.body:
                    if child is node:
                        return parent.name
        return None
    
    def _get_return_annotation(self, node: ast.FunctionDef) -> Optional[str]:
        """Извлекает аннотацию возвращаемого типа."""
        if node.returns:
            if isinstance(node.returns, ast.Name):
                return node.returns.id
            elif isinstance(node.returns, ast.Attribute):
                return f"{node.returns.value.id}.{node.returns.attr}"
        return None