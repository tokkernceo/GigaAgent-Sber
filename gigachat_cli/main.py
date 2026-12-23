"""Приложение Textual: интерактивный интерфейс GigaChat CLI."""

from pathlib import Path

from textual.app import App

from gigachat_cli.core.sessions import SessionStore
from gigachat_cli.screens.chat import ChatScreen
from gigachat_cli.screens.welcome import WelcomeScreen


class Main(App):
    """Приложение GigaChat CLI."""

    SCREENS = {"chat": ChatScreen}

    def __init__(self, *, persist_sessions: bool = True, yolo: bool = False) -> None:
        """Инициализировать вывод с палитрой терминала."""
        super().__init__(ansi_color=True)
        self.theme = "ansi-dark"
        self._persist_sessions = persist_sessions
        self._yolo = yolo

    def on_mount(self) -> None:
        """Открыть стартовый экран."""
        store = (
            SessionStore(Path.home() / ".gigachat" / "sessions.sqlite3", Path.cwd())
            if self._persist_sessions
            else None
        )
        self.push_screen(WelcomeScreen(store=store, yolo=self._yolo))