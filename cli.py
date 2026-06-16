"""
CLI-интерфейс для RAG-ассистента по коду.

Использование:
  python cli.py index <repo_path>      — проиндексировать репозиторий
  python cli.py search <query>          — поиск по коду
  python cli.py ask <question>          — задать вопрос (нужна LLM)
  python cli.py chat <repo_path>            — чат по проекту (автоиндексация)
  python cli.py chat <repo_path> -n name   — чат с именем проекта
  python cli.py list                    — список проиндексированных репозиториев
  python cli.py delete <repo_name>      — удалить репозиторий из индекса
"""

import argparse
import sys
import os

from config import settings
from domain.repository import Repository
from domain.enums import ChunkType
from infrastructure.di import container


# ─── Команды ───

def cmd_index(args):
    """Индексирует репозиторий через сервис индексации."""
    repo_path = args.repo_path
    repo_name = args.name or os.path.basename(os.path.normpath(repo_path))

    if not os.path.isdir(repo_path):
        print(f"❌ Путь '{repo_path}' не существует или не является папкой")
        return 1

    print(f"📦 Индексация репозитория: {repo_name}")
    print(f"   Путь: {repo_path}")

    indexing_service = container.get_indexing_service()
    chunks_count = indexing_service.index_project(repo_path, repo_name)

    if chunks_count == 0:
        print("❌ Файлы для анализа не найдены")
        return 1

    collection = Repository(name=repo_name).get_collection_name()
    print(f"\n✅ Репозиторий '{repo_name}' проиндексирован!")
    print(f"   Коллекция: {collection}")
    print(f"   Чанков: {chunks_count}")
    return 0


def cmd_search(args):
    """Поиск по коду через сервис поиска."""
    print(f"🔍 Поиск: '{args.query}'", file=sys.stderr)
    if args.repo:
        print(f"   Репозиторий: {args.repo}", file=sys.stderr)

    search_service = container.get_search_service()
    results = search_service.search(args.query, args.repo, args.limit)

    if not results:
        print("❌ Ничего не найдено")
        return 1

    print(f"\n📋 Результаты ({len(results)}):\n")
    for i, result in enumerate(results):
        chunk = result.chunk
        meta = chunk.metadata
        icon = {
            ChunkType.FUNCTION: "⚡",
            ChunkType.CLASS: "📦",
            ChunkType.METHOD: "🔧",
            ChunkType.IMPORT: "📥",
        }.get(meta.chunk_type, "📄")

        print(f"  {icon} [{meta.chunk_type.value}] "
              f"{meta.function_name or meta.class_name or '—'}")
        print(f"      📁 {meta.file_path}:{meta.start_line}-{meta.end_line}")
        print(f"      📦 {meta.repo_name}  (score: {result.score:.3f})")

        lines = chunk.text.split('\n')[:4]
        for line in lines:
            print(f"      │ {line}")
        if len(chunk.text.split('\n')) > 4:
            print(f"      │ …")
        print()
    return 0


def cmd_ask(args):
    """Задать вопрос с контекстом через сервис чата."""
    print(f"💬 Вопрос: {args.question}", file=sys.stderr)

    chat_service = container.get_chat_service()
    answer = chat_service.ask(args.question, args.repo, limit=7)

    print(f"\n📋 Ответ:\n{answer}\n")
    return 0


def cmd_chat(args):
    """Интерактивный чат с ассистентом по выбранному проекту."""
    repo_path = args.repo_path
    repo_name = args.name or os.path.basename(os.path.normpath(repo_path))

    if not os.path.isdir(repo_path):
        print(f"❌ Путь '{repo_path}' не существует или не является папкой")
        return 1

    # Проверяем, проиндексирован ли уже проект
    vector_store = container.get_vector_store()
    collection = Repository(name=repo_name).get_collection_name()

    if not vector_store.collection_exists(collection):
        print(f"📦 Проект '{repo_name}' ещё не проиндексирован. Индексируем...")
        print(f"   Путь: {repo_path}")

        indexing_service = container.get_indexing_service()
        chunks_count = indexing_service.index_project(repo_path, repo_name)

        if chunks_count == 0:
            print("❌ Файлы для анализа не найдены")
            return 1

        print(f"✅ Проект '{repo_name}' проиндексирован! ({chunks_count} чанков)")
    else:
        print(f"✅ Проект '{repo_name}' уже проиндексирован")
        try:
            collections_info = vector_store.get_collections()
            for c in collections_info:
                if c["name"] == collection:
                    print(f"   Чанков: {c['points_count']}")
                    break
        except Exception:
            pass

    print()
    print("🔮 RAG-ассистент по коду — интерактивный режим")
    print(f"   Проект: {repo_name} ({repo_path})")
    print("   Введите вопрос или 'exit' для выхода")
    print()

    search_service = container.get_search_service()
    chat_service = container.get_chat_service()

    while True:
        try:
            sys.stdout.write("💬 > ")
            sys.stdout.flush()
            question = sys.stdin.readline().strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 До свидания!")
            break

        if not question:
            continue
        if question.lower() in ('exit', 'quit', 'q'):
            print("👋 До свидания!")
            break

        print("   🤖 Думаю...")
        sys.stdout.flush()
        try:
            answer = chat_service.ask(question, repo_name, limit=7)
            print(f"\n{answer}\n")
        except Exception as e:
            print(f"\n   ❌ Ошибка: {e}\n")


def cmd_list(args):
    """Список проиндексированных репозиториев."""
    vector_store = container.get_vector_store()
    collections_info = vector_store.get_collections()
    repo_collections = [c for c in collections_info if c["name"].startswith("repo_")]

    if not repo_collections:
        print("📭 Нет проиндексированных репозиториев")
        return 0

    print(f"📚 Проиндексированные репозитории:\n")
    for c in repo_collections:
        name = c["name"].replace("repo_", "").replace("_", "/", 1)
        count = c["points_count"]
        vec_size = c["vector_size"]
        print(f"  📦 {name}")
        print(f"      Чанков: {count} | Размерность: {vec_size}")
        print()
    return 0


def cmd_delete(args):
    """Удаляет репозиторий из индекса."""
    vector_store = container.get_vector_store()
    collection = Repository(name=args.repo_name).get_collection_name()

    if vector_store.collection_exists(collection):
        vector_store.delete_collection(collection)
        print(f"✅ Репозиторий '{args.repo_name}' удалён из индекса")
    else:
        print(f"❌ Репозиторий '{args.repo_name}' не найден")
        return 1
    return 0


# ─── CLI Entry Point ───

def main():
    parser = argparse.ArgumentParser(
        description="🔮 RAG-ассистент по коду — семантический поиск и ответы на вопросы",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры:
  python cli.py index ./my-project --name my_project
  python cli.py search "как работает аутентификация"
  python cli.py ask "напиши тест для класса Calculator"
  python cli.py chat ./my-project          — чат по проекту (с автоиндексацией)
  python cli.py chat ./my-project -n app   — чат с указанием имени проекта
  python cli.py list
  python cli.py delete my_project
        """
    )

    subparsers = parser.add_subparsers(dest="command")

    # index
    idx = subparsers.add_parser("index", help="Индексировать репозиторий")
    idx.add_argument("repo_path", help="Путь к локальному репозиторию")
    idx.add_argument("--name", "-n", help="Имя репозитория")

    # search
    s = subparsers.add_parser("search", help="Поиск по коду")
    s.add_argument("query", help="Текст запроса")
    s.add_argument("--repo", "-r", help="Фильтр по репозиторию")
    s.add_argument("--limit", "-l", type=int, default=5)

    # ask
    a = subparsers.add_parser("ask", help="Задать вопрос с контекстом")
    a.add_argument("question", help="Вопрос")
    a.add_argument("--repo", "-r", help="Фильтр по репозиторию")

    # chat
    c = subparsers.add_parser("chat", help="Интерактивный чат по проекту (автоиндексация)")
    c.add_argument("repo_path", help="Путь к папке проекта для анализа")
    c.add_argument("--name", "-n", help="Имя проекта (по умолчанию — имя папки)")

    # list
    subparsers.add_parser("list", help="Список репозиториев")

    # delete
    d = subparsers.add_parser("delete", help="Удалить из индекса")
    d.add_argument("repo_name", help="Имя репозитория")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    commands = {
        "index": cmd_index,
        "search": cmd_search,
        "ask": cmd_ask,
        "chat": cmd_chat,
        "list": cmd_list,
        "delete": cmd_delete,
    }

    return commands[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
