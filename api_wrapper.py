"""Обёртки для API-вызовов OpenAI и Anthropic с retry, таймаутами и логированием."""

from __future__ import annotations

import logging
import time
from functools import wraps
from typing import Any, Callable, TypeVar

import anthropic
import httpx
from openai import (
    APIConnectionError,
    APITimeoutError,
    AuthenticationError,
    InternalServerError,
    OpenAI,
    RateLimitError,
)

logger = logging.getLogger(__name__)

T = TypeVar("T")

DEFAULT_MAX_RETRIES = 3
DEFAULT_TIMEOUT = 30.0
DEFAULT_BACKOFF_FACTOR = 2.0

RETRYABLE_OPENAI = (
    APIConnectionError,
    APITimeoutError,
    RateLimitError,
    InternalServerError,
)

RETRYABLE_ANTHROPIC = (
    anthropic.APIConnectionError,
    anthropic.APITimeoutError,
    anthropic.RateLimitError,
    anthropic.InternalServerError,
)


def configure_logging(level: int = logging.INFO) -> None:
    """Настраивает базовое логирование, если оно ещё не настроено."""
    if not logging.getLogger().handlers:
        logging.basicConfig(
            level=level,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )


def _get_status_code(exc: Exception) -> int | None:
    status_code = getattr(exc, "status_code", None)
    if status_code is not None:
        return int(status_code)

    response = getattr(exc, "response", None)
    if response is not None:
        return getattr(response, "status_code", None)

    return None


def _is_retryable(exc: Exception, retryable_types: tuple[type[Exception], ...]) -> bool:
    if isinstance(exc, retryable_types):
        return True

    if isinstance(exc, (httpx.TimeoutException, httpx.NetworkError, TimeoutError, ConnectionError)):
        return True

    status_code = _get_status_code(exc)
    if status_code in {429, 500, 502, 503, 504}:
        return True

    return False


def _is_auth_error(exc: Exception) -> bool:
    if isinstance(exc, (AuthenticationError, anthropic.AuthenticationError)):
        return True

    status_code = _get_status_code(exc)
    return status_code == 401


def _describe_error(exc: Exception) -> str:
    status_code = _get_status_code(exc)
    if status_code is not None:
        return f"{type(exc).__name__} (HTTP {status_code}): {exc}"
    return f"{type(exc).__name__}: {exc}"


def api_call_wrapper(
    *,
    max_retries: int = DEFAULT_MAX_RETRIES,
    timeout: float = DEFAULT_TIMEOUT,
    backoff_factor: float = DEFAULT_BACKOFF_FACTOR,
    provider: str = "api",
    retryable_types: tuple[type[Exception], ...] = (),
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Декоратор для API-вызовов с retry и экспоненциальной задержкой."""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            last_exception: Exception | None = None

            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as exc:
                    last_exception = exc

                    if _is_auth_error(exc):
                        logger.error(
                            "[%s] Ошибка аутентификации, повтор невозможен: %s",
                            provider,
                            _describe_error(exc),
                        )
                        raise

                    if not _is_retryable(exc, retryable_types):
                        logger.error(
                            "[%s] Неповторяемая ошибка: %s",
                            provider,
                            _describe_error(exc),
                        )
                        raise

                    if attempt >= max_retries:
                        logger.error(
                            "[%s] Исчерпаны попытки (%d): %s",
                            provider,
                            max_retries,
                            _describe_error(exc),
                        )
                        break

                    delay = backoff_factor ** attempt
                    logger.warning(
                        "[%s] Попытка %d/%d не удалась (%s). Повтор через %.1f с...",
                        provider,
                        attempt + 1,
                        max_retries + 1,
                        _describe_error(exc),
                        delay,
                    )
                    time.sleep(delay)

            assert last_exception is not None
            raise last_exception

        return wrapper

    return decorator


@api_call_wrapper(provider="anthropic", retryable_types=RETRYABLE_ANTHROPIC)
def create_anthropic_message(client: anthropic.Anthropic, **kwargs: Any) -> Any:
    """Обёртка над client.messages.create."""
    return client.messages.create(**kwargs)


@api_call_wrapper(provider="openai", retryable_types=RETRYABLE_OPENAI)
def create_openai_chat_completion(client: OpenAI, **kwargs: Any) -> Any:
    """Обёртка над client.chat.completions.create."""
    return client.chat.completions.create(**kwargs)


def create_anthropic_client(api_key: str, *, timeout: float = DEFAULT_TIMEOUT) -> anthropic.Anthropic:
    """Создаёт Anthropic-клиент с таймаутом."""
    return anthropic.Anthropic(
        api_key=api_key,
        base_url="https://api.proxyapi.ru/anthropic",
        timeout=timeout,
    )


def create_openai_client(api_key: str, *, timeout: float = DEFAULT_TIMEOUT) -> OpenAI:
    """Создаёт OpenAI-клиент с таймаутом."""
    return OpenAI(
        api_key=api_key,
        base_url="https://api.proxyapi.ru/openai/v1",
        timeout=timeout,
    )
