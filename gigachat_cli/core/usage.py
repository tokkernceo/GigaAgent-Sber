"""Подсчёт токенов запроса и остатка токенов через официальный SDK GigaChat."""

import os
from typing import Optional

from gigachat import GigaChat

from gigachat_cli.core.model import chat_manager


def _get_sdk_client() -> Optional[GigaChat]:
    """Создать клиент официального SDK GigaChat с теми же настройками."""
    api_key = os.getenv("GIGACHAT_API_KEY")
    if not api_key:
        return None
    try:
        from gigachat_cli.core.model import GigaChatManager

        ssl_settings = GigaChatManager._get_ssl_settings()
        return GigaChat(
            credentials=api_key,
            model=chat_manager.get_current_model(),
            scope="GIGACHAT_API_PERS",
            timeout=30,
            **ssl_settings,
        )
    except Exception:
        return None


def count_tokens(text: str) -> Optional[int]:
    """Вернуть количество токенов в строке или None при ошибке."""
    try:
        client = _get_sdk_client()
        if client is None:
            return None
        result = client.tokens_count(
            input_=[text],
            model=chat_manager.get_current_model(),
        )
        # SDK возвращает объект TokensCount или список; поддержим оба варианта
        if hasattr(result, "tokens") and result.tokens:
            return int(result.tokens[0].tokens)
        if isinstance(result, list) and result:
            first = result[0]
            return int(getattr(first, "tokens", 0)) if not isinstance(first, dict) else int(first.get("tokens", 0))
    except Exception:
        return None
    return None


def get_balance() -> Optional[dict]:
    """Вернуть остаток токенов по моделям или None при ошибке."""
    try:
        client = _get_sdk_client()
        if client is None:
            return None
        balance = client.get_balance()
        if balance is None:
            return None
        if hasattr(balance, "model_dump"):
            return balance.model_dump()
        if isinstance(balance, dict):
            return balance
    except Exception:
        return None
    return None


def format_balance(balance: Optional[dict]) -> str:
    """Короткая строка остатка для шапки."""
    if not balance:
        return ""
    items = balance.get("balance") or []
    parts = []
    for item in items:
        usage = item.get("usage")
        value = item.get("value")
        if usage and value is not None:
            parts.append(f"{usage}: {value}")
    return "  ·  " + ", ".join(parts) if parts else ""