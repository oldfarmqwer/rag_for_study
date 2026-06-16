# 🔮 RAG-ассистент по коду

Семантический поиск и ответы на вопросы о кодовой базе с использованием RAG (Retrieval-Augmented Generation).

Обрабатывает **Python-файлы** (через AST — функции, классы, методы, импорты) и **README-документацию** (с разбивкой по секциям).

## Архитектура

```
                   ┌─────────────┐
                   │   Qdrant    │
                   │  (векторная │
                   │     БД)     │
                   └──────┬──────┘
                          │
┌─────────┐    ┌──────────▼───────┐    ┌──────────┐
│  CLI    │───►│    RAG Engine    │◄───│  Ollama  │
│(argparse)│   │                  │    │  (LLM)   │
└─────────┘    └──────────┬───────┘    └──────────┘
                          │
              ┌───────────▼───────────┐
              │  SentenceTransformer  │
              │  (embeddings)         │
              └───────────────────────┘
```

**Компоненты:**
- **ASTChunker** — нарезка Python-кода по функциям/классам/методам через `ast`
- **FixedSizeChunker** — альтернативная нарезка фиксированного размера (с перекрытием)
- **SentenceTransformerEmbedder** — превращение кода в векторы (модель `intfloat/multilingual-e5-small`)
- **OllamaEmbedder** — альтернативный эмбеддер через Ollama API
- **Qdrant** — векторное хранилище для быстрого поиска
- **OllamaLLM** — LLM для ответов на вопросы (модель `qwen2.5-coder:1.5b`)

**Принципы SOLID:**
| Принцип | Описание |
|---------|----------|
| **S**ingle Responsibility | Каждый класс отвечает за одну задачу |
| **O**pen/Closed | Новые парсеры/эмбеддеры добавляются без изменения существующих |
| **L**iskov | Любая реализация интерфейса взаимозаменяема |
| **I**nterface Segregation | Интерфейсы (порты) маленькие и специфичные |
| **D**ependency Inversion | Зависимость от абстракций (портов), а не конкретных реализаций |

## Быстрый старт

### Требования

- Python 3.13+
- [Qdrant](https://qdrant.tech/) (векторная БД)
- [Ollama](https://ollama.com/) (опционально, для ответов на вопросы)

### Установка и запуск

```bash
# 1. Установка зависимостей
uv sync

# 2. Запуск Qdrant и Ollama (через Docker)
docker compose up -d

# 3. Скачать модель для эмбеддингов (первый запуск — нужен интернет)
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('intfloat/multilingual-e5-small')"

# 4. Скачать модель для Ollama (нужно сделать самостоятельно!)
#    Зайдите в контейнер и выполните pull:
docker compose exec ollama ollama pull qwen2.5-coder:1.5b
#    Или, если Ollama запущен локально:
#    ollama pull qwen2.5-coder:1.5b

# 5. Индексация репозитория
python cli.py index . --name my_project

# 6. Поиск
python cli.py search "функция аутентификации"

# 7. Интерактивный чат
python cli.py chat .
```

> **Важно:** Модель для Ollama нужно загрузить **вручную** через `ollama pull`. В отличие от эмбеддингов, которые скачиваются автоматически через SentenceTransformer, Ollama требует явной команды для загрузки модели в контейнер.

## Команды CLI

| Команда | Описание | Аргументы |
|---------|----------|-----------|
| `index <path>` | Индексировать репозиторий | `--name, -n` — имя проекта |
| `search <query>` | Поиск по коду | `--repo, -r` — фильтр; `--limit, -l` — макс. результатов |
| `ask <question>` | Вопрос с контекстом (нужна LLM) | `--repo, -r` — фильтр |
| `chat <path>` | Интерактивный чат по проекту | `--name, -n` — имя проекта |
| `list` | Список проиндексированных | — |
| `delete <name>` | Удалить из индекса | — |

### Примеры

```bash
# Индексация с явным именем
python cli.py index ./my-project --name my_project

# Поиск с фильтром по репозиторию и лимитом
python cli.py search "класс Database" --repo my_project --limit 10

# Вопрос с контекстом
python cli.py ask "как работает класс Database?"

# Интерактивный чат (с автоиндексацией, если ещё не проиндексирован)
python cli.py chat ./my-project -n app

# Список проиндексированных
python cli.py list

# Удаление из индекса
python cli.py delete my_project
```

## Конфигурация

Все настройки задаются через переменные окружения или `.env` файл:

| Переменная | По умолчанию | Описание |
|------------|-------------|----------|
| `EMBEDDING_MODEL` | `intfloat/multilingual-e5-small` | Модель эмбеддингов |
| `HF_TOKEN` | — | Токен Hugging Face (опционально) |
| `QDRANT_HOST` | `localhost` | Хост Qdrant |
| `QDRANT_PORT` | `6333` | Порт Qdrant |
| `OLLAMA_MODEL` | `qwen2.5-coder:1.5b` | Модель Ollama |
| `OLLAMA_HOST` | `http://localhost:11434` | Хост Ollama |
| `CHUNKER_TYPE` | `ast` | Тип чанкера (`ast` / `fixed`) |
| `CHUNK_MAX_TOKENS` | `1500` | Макс. размер чанка в символах |
| `SEARCH_LIMIT` | `10` | Лимит результатов поиска |
| `MIN_SCORE` | `0.5` | Мин. порог релевантности |

## Docker Compose

```bash
# Запуск всего стека (Qdrant + Ollama)
docker compose up -d
```

## Структура проекта

```
rag/
├── cli.py                    # CLI-интерфейс (argparse)
├── config.py                 # Конфигурация (Pydantic Settings)
├── domain/                   # Доменные модели и бизнес-логика
│   ├── chunk.py              # Чанк кода + метаданные
│   ├── enums.py              # ChunkType, Language, SearchStrategy
│   ├── query.py              # SearchQuery, SearchResult
│   ├── repository.py         # Repository, FileInfo
│   └── services/             # Сервисы-оркестраторы
│       ├── indexing_service.py   # Индексация проектов
│       ├── search_service.py     # Поиск по коду
│       └── chat_service.py       # Ответы на вопросы (RAG)
├── ports/                    # Интерфейсы (порты/абстракции)
│   ├── i_chunker.py          #   чанкер
│   ├── i_embedder.py         #   эмбеддер
│   ├── i_llm.py              #   LLM
│   ├── i_parser.py           #   парсер AST
│   └── i_vector_store.py     #   векторное хранилище
├── infrastructure/           # Реализации
│   ├── di.py                 #   DI-контейнер
│   ├── chunking/
│   │   ├── ast_chunker.py    #     AST-нарезка (функции/классы)
│   │   └── fixed_size_chunker.py  #     Нарезка фикс. размера
│   ├── embedding/
│   │   ├── sentence_transformer_embedder.py  #  SentenceTransformer
│   │   └── ollama_embedder.py               #  Ollama API
│   ├── parsing/
│   │   └── python_ast_parser.py  #     Парсер Python через ast
│   ├── llm/
│   │   └── ollama_llm.py     #     Ollama API
│   └── vector_store/
│       └── qdrant_store.py   #     Qdrant
├── utils/
│   └── exceptions.py         # Исключения (ParseError и др.)
├── docker-compose.yml        # Qdrant + Ollama
├── Dockerfile                # Контейнер приложения
└── pyproject.toml            # Зависимости и метаданные
```

## Как это работает

### 1. Индексация
1. Сканирование `.py` и `README` файлов в проекте
2. Парсинг Python-файлов через `ast` в AST-дерево
3. Нарезка на чанки: по функциям, классам, методам, импортам
4. README разбивается по секциям (заголовки ##)
5. Генерация эмбеддингов через SentenceTransformer
6. Сохранение в Qdrant (векторная БД)

### 2. Поиск
1. Запрос пользователя превращается в вектор той же моделью
2. Поиск ближайших векторов в Qdrant (косинусная близость)
3. Возврат релевантных чанков с оценкой релевантности

### 3. Ответ на вопрос (RAG)
1. Поиск релевантных чанков
2. Формирование контекста для LLM
3. Отправка промпта в Ollama
4. Возврат сгенерированного ответа