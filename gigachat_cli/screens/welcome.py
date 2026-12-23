"""Стартовый экран: лого, панель, оболочка команд и ввод токена."""

from pathlib import Path
import uuid

import os
from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Input, RichLog
from textual.binding import Binding

from gigachat_cli.core.config import Config
from gigachat_cli.handlers.commands import handle_command
from gigachat_cli.widgets.welcome_panel import WelcomePanel


class WelcomeScreen(Screen):
    """Стартовый экран GigaChat CLI."""

    CSS = """
    WelcomeScreen {
        background: #1e1e1e;
    }
    #welcome {
        border: round #5c9ded;
        padding: 0 1;
        margin: 0 1;
        height: auto;
        color: #d0d0d0;
    }
    #logo-in-panel {
        color: #c792ea;
        width: auto;
        margin-right: 2;
    }
    #welcome-text {
        width: 1fr;
    }
    #log {
        height: 1fr;
        margin: 0 1;
    }
    #prompt {
        dock: bottom;
        margin: 0 1;
    }
    """

    BINDINGS = [Binding("ctrl+c", "quit", "Quit", priority=True)]

    def __init__(self, *, store=None, yolo: bool = False) -> None:
        super().__init__()
        self.store = store
        self.yolo = yolo
        self.session_id = str(uuid.uuid4())
        self.model = Config().get_model()

    def compose(self) -> ComposeResult:
        yield WelcomePanel(self.model, self.session_id)
        yield RichLog(id="log", markup=True, wrap=True)
        yield Input(placeholder="Введите команду (/help, /setup, /chat, /exit)...", id="prompt")

    def on_mount(self) -> None:
        self.query_one("#log", RichLog).write(
            "[dim]Сессия запущена. Введите /help для списка команд.[/dim]"
        )
        self.query_one("#prompt", Input).focus()

    def refresh_panel(self) -> None:
        """Перерисовать панель с актуальной моделью."""
        old = self.query_one(WelcomePanel)
        old.remove()
        self.mount(WelcomePanel(self.model, self.session_id), before="#log")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "token":
            self._finish_token(event.value.strip())
            return
        if event.input.id == "model":
            self._finish_model(event.value.strip())
            return

        cmd = event.value.strip()
        event.input.value = ""
        if not cmd:
            return

        log = self.query_one("#log", RichLog)
        log.write(f"[bold cyan]› {cmd}[/bold cyan]")

        if handle_command(self, cmd):
            self.query_one("#prompt", Input).focus()
            return

        log.write(f"[dim]Неизвестная команда: {cmd}[/dim]")
        self.query_one("#prompt", Input).focus()

    def ask_token(self) -> None:
        """Показать поле для ввода токена (ввод скрыт)."""
        log = self.query_one("#log", RichLog)
        log.write("[yellow]Введите Authorization Key (ввод скрыт):[/yellow]")
        token_input = Input(password=True, placeholder="Authorization Key...", id="token")
        self.mount(token_input, before="#prompt")
        token_input.focus()

    def _finish_token(self, token: str) -> None:
        log = self.query_one("#log", RichLog)
        try:
            self.query_one("#token", Input).remove()
        except Exception:
            pass
        if not token:
            log.write("[red]Токен не введён.[/red]")
            self.query_one("#prompt", Input).focus()
            return

        os.environ["GIGACHAT_API_KEY"] = token
        self.model = Config().get_model()
        self.refresh_panel()
        log.write(f"[green]Токен сохранён в GIGACHAT_API_KEY. Модель: {self.model}[/green]")
        self.query_one("#prompt", Input).focus()

    def ask_model(self) -> None:
        """Показать поле для ввода модели."""
        log = self.query_one("#log", RichLog)
        log.write(f"[yellow]Текущая модель: {self.model}. Введите новую (например, GigaChat-2-Pro):[/yellow]")
        model_input = Input(placeholder="GigaChat-2-Pro", id="model")
        self.mount(model_input, before="#prompt")
        model_input.focus()

    def _finish_model(self, model: str) -> None:
        log = self.query_one("#log", RichLog)
        try:
            self.query_one("#model", Input).remove()
        except Exception:
            pass
        if not model:
            log.write("[red]Модель не изменена.[/red]")
            self.query_one("#prompt", Input).focus()
            return
        Config().set_model(model)
        self.model = model
        self.refresh_panel()
        log.write(f"[green]Модель сохранена: {model}[/green]")
        self.query_one("#prompt", Input).focus()