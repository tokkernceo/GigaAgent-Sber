"""Команды оболочки: /help, /setup, /model, /clear, /sessions, /chat, /exit."""

import os
from typing import TYPE_CHECKING

from gigachat_cli.core.config import Config
from gigachat_cli.core.model import chat_manager

if TYPE_CHECKING:
    from gigachat_cli.screens.welcome import WelcomeScreen


HELP_TEXT = (
    "[green]/setup[/green]    — ввести токен GigaChat\n"
    "[green]/model[/green]    — выбрать модель\n"
    "[green]/chat[/green]     — перейти в чат\n"
    "[green]/clear[/green]    — очистить историю\n"
    "[green]/sessions[/green] — последние сессии\n"
    "[green]/help[/green]     — эта справка\n"
    "[green]/exit[/green]     — выход"
)


def handle_command(screen: "WelcomeScreen", cmd: str) -> bool:
    """Обработать команду. Возвращает True, если команда распознана."""
    log = screen.query_one("#log")

    if cmd in ("/exit", "/quit"):
        screen.app.exit()
        return True

    if cmd == "/help":
        log.write(HELP_TEXT)
        return True

    if cmd == "/setup":
        screen.ask_token()
        return True

    if cmd == "/model":
        screen.ask_model()
        return True

    if cmd == "/clear":
        log.write(f"[green]{chat_manager.clear_history()}[/green]")
        return True

    if cmd == "/sessions":
        store = screen.store
        if store is None:
            log.write("[yellow]Хранилище сессий отключено.[/yellow]")
            return True
        rows = store.recent()
        if not rows:
            log.write("[dim]Сохранённых сессий нет.[/dim]")
        else:
            for sid, title in rows:
                log.write(f"[cyan]{sid}[/cyan]  {title}")
        return True

    if cmd == "/chat":
        screen.app.push_screen("chat")
        return True

    return False