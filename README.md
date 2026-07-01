# DualMind Chat Agent

**Python-агент для диалога с LLM с сохранением контекста.** Поддерживает два режима: думающую модель Claude Sonnet (Anthropic) и обычную модель OpenAI. Оба провайдера работают через [ProxyAPI](https://proxyapi.ru).

---

## Описание

DualMind Chat Agent — это лёгкий консольный чат-бот на Python, который:

- ведёт **многоходовый диалог** и помнит историю сообщений;
- переключается между **думающей** и **обычной** моделью при запуске;
- в режиме thinking показывает **размышления модели** и финальный ответ отдельными блоками;
- загружает API-ключ из `.env` без хардкода секретов.

| Режим | Провайдер | Модель по умолчанию | Особенности |
|-------|-----------|---------------------|-------------|
| **1 — Думающая** (по умолчанию) | Anthropic | `claude-sonnet-4-5` | Extended thinking, вывод «Размышление» + «Ответ» |
| **2 — Обычная** | OpenAI | `o4-mini` | Chat Completions API, быстрые ответы |

---

## Возможности

- Класс `TextAgent` с единым интерфейсом `generate_response()`
- Хранение `conversation_history` между запросами
- Корректная передача блоков `thinking` в историю для многоходового диалога с Claude
- Автоматическое отключение `temperature` для моделей серии o1/o3/o4
- Интерактивный выбор режима при старте
- Тестовый скрипт `test_agent.py` для проверки Anthropic API

---

## Структура проекта

```
dual-llm-text-agent/
├── text_agent.py      # Основной модуль: класс TextAgent и интерактивный чат
├── test_agent.py      # Тестовый запрос к Claude с thinking
├── load_env.py        # Загрузка переменных из .env
├── requirements.txt   # Зависимости
├── .env.example       # Шаблон для API-ключа
└── README.md
```

---

## Быстрый старт

### 1. Клонирование и окружение

```bash
git clone https://github.com/nifontovoleg/dual-llm-text-agent.git
cd dual-llm-text-agent

python -m venv .venv

# Windows
.venv\Scripts\Activate.ps1

# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Настройка API-ключа

Скопируйте шаблон и укажите ключ от ProxyAPI:

```bash
copy .env.example .env   # Windows
# cp .env.example .env   # Linux / macOS
```

В `.env`:

```env
OPENAI_API_KEY=ваш_ключ_proxyapi
```

> Один ключ ProxyAPI используется для обоих режимов (OpenAI и Anthropic endpoints).

### 3. Запуск чата

```bash
python text_agent.py
```

При старте выберите режим:

```
Выберите режим работы:
  1 — Думающая модель (Claude) [по умолчанию]
  2 — Обычная модель (OpenAI)

Режим [1]:
```

Пустой ввод завершает диалог.

---

## Пример вывода (думающая модель)

```
Вы: Привет!

=== Размышление ===
The user greeted me in Russian with "Привет!" which means "Hello!"...

=== Ответ ===
Привет! Как дела? Чем могу помочь?
```

---

## Использование в коде

```python
from text_agent import TextAgent

# Думающая модель (Claude)
agent = TextAgent(mode="thinking")
reply = agent.generate_response("Расскажи про Python")
print(reply)

# Обычная модель (OpenAI)
agent = TextAgent(mode="regular", model="o4-mini")
reply = agent.generate_response("Привет!")
print(reply)

# Сброс истории
agent.clear_history()
```

### Параметры `TextAgent`

| Параметр | Тип | По умолчанию | Описание |
|----------|-----|--------------|----------|
| `api_key` | `str \| None` | из `.env` | API-ключ ProxyAPI |
| `mode` | `"thinking"` \| `"regular"` | `"thinking"` | Режим работы |
| `model` | `str \| None` | зависит от режима | Имя модели |

### Методы

| Метод | Описание |
|-------|----------|
| `generate_response(user_message)` | Отправить сообщение и получить ответ |
| `add_message(role, content)` | Добавить сообщение в историю вручную |
| `clear_history()` | Очистить историю диалога |

---

## Тест Anthropic API

Отдельный скрипт для проверки Claude с thinking:

```bash
python test_agent.py
```

Выведет полный объект ответа через `pprint`.

---

## Зависимости

| Пакет | Назначение |
|-------|------------|
| `openai` | OpenAI Chat Completions API |
| `anthropic` | Anthropic Messages API (Claude + thinking) |
| `python-dotenv` | Загрузка `.env` |

---

## API endpoints (ProxyAPI)

| Режим | Base URL |
|-------|----------|
| OpenAI | `https://api.proxyapi.ru/openai/v1` |
| Anthropic | `https://api.proxyapi.ru/anthropic` |

---

## Теги

`python` · `openai` · `anthropic` · `claude` · `chatbot` · `llm` · `ai-agent` · `conversational-ai` · `proxyapi` · `thinking-model` · `chat-completions`

---

## Лицензия

MIT
