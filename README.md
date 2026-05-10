# AI Support Bot — RAG Service

ИИ-бот клиентской поддержки на основе RAG (Retrieval-Augmented Generation).
Отвечает на вопросы пользователей, опираясь на базу знаний компании.

## Архитектура

```
┌─────────────┐     ┌─────────────────────────────────────────┐     ┌──────────┐
│  Клиент /   │────▶│              RAG Service                 │────▶│  LLM API │
│ Telegram bot│     │                                          │     │(cloud.ru)│
└─────────────┘     │  presenter/   usecases/   infrastructure │     └──────────┘
                    └──────────────────┬──────────────────────-┘
                                       │
                    ┌──────────────────┼──────────────────────┐
                    ▼                  ▼                       ▼
                 Qdrant             Redis                   MinIO
              (векторная БД)    (сессии, TTL 30м)       (документы)
```

**Стек:** Python 3.12, FastAPI, Qdrant, Redis, MinIO, OpenAI-compatible API

**Структура сервиса** (`rag_service/`):
```
entities/          # доменные модели (QAPair, Source, ChatResult)
usecases/          # бизнес-логика (ChatUseCase, IngestUseCase)
infrastructure/
  llm/             # абстрактный LLMProvider + реализация OpenAI-compatible
  session_repository/   # Redis — история диалога
  vector_repository/    # Qdrant — векторный поиск
presenter/
  server.py        # class Server, FastAPI lifespan
  routers/         # HTTP-обработчики
main.py            # точка сборки зависимостей
```

## Требования

- Docker и Docker Compose
- API-ключ провайдера LLM (cloud.ru или любой OpenAI-compatible)

## Быстрый старт

### 1. Клонировать репозиторий

```bash
git clone <repo-url>
cd ai-support-bot
```

### 2. Создать файл переменных окружения

```bash
cp .env.example .env
```

Открыть `.env` и указать API-ключ:

```env
API_KEY=your_api_key_here
```

Остальные параметры можно оставить по умолчанию.

### 3. Запустить все сервисы

```bash
docker compose up --build
```

При первом запуске Docker скачает образы Qdrant, Redis и MinIO (~несколько минут).
Сервис будет готов, когда в логах появится строка `RAG service is ready.`

### 4. Проверить работоспособность

```bash
curl http://localhost:8000/health
```

Ожидаемый ответ:
```json
{"status": "ok", "vector_db": "ok", "session_store": "ok"}
```

### 5. Загрузить базу знаний

**Вариант А — напрямую в теле запроса:**
```bash
curl -X POST http://localhost:8000/documents/ingest \
  -H "Content-Type: application/json" \
  -d '{"text": "Текст базы знаний...", "source_name": "faq"}'
```

**Вариант Б — загрузить файл в MinIO, затем проиндексировать:**

1. Открыть консоль MinIO: [http://localhost:9001](http://localhost:9001)
   - Логин: `minioadmin`, пароль: `minioadmin`
2. В бакете `knowledge-base` загрузить текстовый файл (например, `faq.txt`)
3. Запустить индексацию:
```bash
curl -X POST http://localhost:8000/documents/ingest \
  -H "Content-Type: application/json" \
  -d '{"s3_key": "faq.txt"}'
```

Ответ содержит количество проиндексированных чанков:
```json
{"status": "success", "chunks_count": 42, "source_name": "faq.txt"}
```

### 6. Задать вопрос

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Как оформить возврат товара?"}'
```

Ответ:
```json
{
  "session_id": "uuid",
  "answer": "Для оформления возврата...",
  "suggested_questions": ["...", "...", "..."],
  "sources": [{"content": "...", "score": 0.85}]
}
```

Для продолжения диалога передавайте `session_id` из предыдущего ответа:
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "uuid", "message": "А какой срок?"}'
```

## API Reference

| Метод | Путь | Описание |
|-------|------|----------|
| `GET` | `/health` | Проверка состояния сервиса |
| `POST` | `/chat` | Отправить вопрос, получить ответ |
| `POST` | `/documents/ingest` | Загрузить текст в базу знаний |

Интерактивная документация (Swagger UI): [http://localhost:8000/docs](http://localhost:8000/docs)

## Конфигурация

Все параметры задаются через `.env`. Ключевые настройки:

| Переменная | По умолчанию | Описание |
|------------|-------------|----------|
| `API_KEY` | — | API-ключ LLM-провайдера (обязательно) |
| `API_BASE_URL` | `https://foundation-models.api.cloud.ru/v1` | Base URL провайдера |
| `LLM_MODEL` | `GigaChat/GigaChat-2-Max` | Модель для генерации ответов |
| `EMBEDDING_MODEL` | `Qwen/Qwen3-Embedding-0.6B` | Модель для эмбеддингов |
| `CHUNK_SIZE` | `500` | Размер чанка в символах |
| `TOP_K` | `5` | Количество чанков для контекста |
| `SESSION_TTL_SECONDS` | `1800` | TTL сессии (30 минут) |
| `MAX_HISTORY_PAIRS` | `3` | Пар вопрос-ответ в истории |
| `EMBEDDING_BATCH_SIZE` | `8` | Чанков за один запрос эмбеддингов |

## Подключение другого LLM-провайдера

Сервис поддерживает любой OpenAI-compatible API. Достаточно обновить `.env`:

```env
API_BASE_URL=https://api.openai.com/v1
API_KEY=sk-...
LLM_MODEL=gpt-4o
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSION=1536
```

Для нового провайдера с нестандартным API можно реализовать интерфейс `LLMProvider`
из [infrastructure/llm/base.py](rag_service/infrastructure/llm/base.py).

## Остановка

```bash
docker compose down          # остановить, сохранив данные
docker compose down -v       # остановить и удалить все данные
```
