"""
Конфигурация проекта с использованием Pydantic Settings.
Все настройки загружаются при старте приложения.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Optional


class Settings(BaseSettings):
    """
    Настройки проекта.
    
    Значения читаются из .env файла при импорте этого модуля.
    """
    
    # ===== Hugging Face =====
    hf_token: Optional[str] = Field(
        default=None,
        description="Токен для доступа к Hugging Face (hf_xxxxx). Если не указан, доступ без аутентификации"
    )
    
            
        
    # ===== Модели эмбеддингов =====
    embedding_model: str = Field(
        default="intfloat/multilingual-e5-small",
        description="Имя модели для эмбеддингов"
    )
    
    # ===== Qdrant =====
    qdrant_host: str = Field(
        default="localhost",
        description="Хост Qdrant"
    )
    qdrant_port: int = Field(
        default=6333,
        description="Порт Qdrant (HTTP)"
    )
    
    # ===== LLM =====
    llm_provider: str = Field(
        default="ollama",
        description="Провайдер LLM: ollama, openai, local"
    )
    ollama_model: str = Field(
        default="qwen2.5-coder:1.5b",
        description="Модель Ollama. Лёгкие: qwen2.5-coder:1.5b (~1GB), llama3.2:3b (~2GB). Тяжёлые: codellama:7b (~4GB)"
    )
    ollama_host: str = Field(
        default="http://localhost:11434",
        description="Хост Ollama API"
    )
    
    # ===== Нарезка кода =====
    chunker_type: str = Field(
        default="ast",
        description="Тип чанкера: 'ast' — AST-ориентированный, 'fixed' — фиксированная нарезка"
    )
    chunk_max_tokens: int = Field(
        default=1500,
        description="Максимальный размер чанка в символах"
    )
    chunk_overlap: int = Field(
        default=200,
        description="Перекрытие между чанками (только для FixedSizeChunker)"
    )
    # ===== Поиск =====
    search_limit: int = Field(
        default=10,
        description="Количество результатов поиска"
    )
    min_score: float = Field(
        default=0.5,
        description="Минимальный порог релевантности"
    )
    # ===== Пути =====
    temp_repo_dir: str = Field(
        default="./temp_repos",
        description="Временная папка для клонирования репозиториев"
    )
    history_file: str = Field(
        default="./storage/chat_history.json",
        description="Файл с историей диалогов"
    )
    registry_file: str = Field(
        default="./storage/indexed_repos.json",
        description="Файл с реестром репозиториев"
    )

    # ===== Логи =====
    log_level: str = Field(
        default="INFO",
        description="Уровень логирования"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


# Создаем глобальный экземпляр настроек
# Он загрузится ОДИН РАЗ при импорте config
settings = Settings()


def get_settings() -> Settings:
    """Возвращает настройки (для внедрения зависимостей)."""
    return settings