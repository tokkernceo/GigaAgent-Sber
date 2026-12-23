"""Приветственная панель: лого слева, информация справа, общая рамка."""

from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import Static

LOGO = r"""
        .-+++-.        
     :*+. .=*###*:     
    ##.  -####-####.   
  .*#.     .+-*###*#.  
  .##:    .-###### -.  
  .#############*.  .  
  .*##########*:  .-.  
    .######=..   .#.   
     .=:.   ..-*#:     
        .-++=-.        
"""


class WelcomePanel(Horizontal):
    """Панель: лого слева, приветствие справа, общая рамка."""

    def __init__(self, model: str, session_id: str, *, id: str = "welcome") -> None:
        super().__init__(id=id)
        self._model = model
        self._session_id = session_id

    def compose(self) -> ComposeResult:
        yield Static(LOGO, id="logo-in-panel")
        yield Static(self._info_text(), id="welcome-text")

    def _info_text(self) -> str:
        cwd = Path.cwd()
        return (
            "Привет, Вы GigaChat CLI\n"
            "Отправьте /help для получения информации\n"
            "\n"
            f"Директория: {str(cwd)[:38]}\n"
            f"Сессия:     {self._session_id[:38]}\n"
            f"Модель:     {self._model}"
        )

    def update_info(self, model: str, session_id: str | None = None) -> None:
        """Обновить текст панели без пересоздания виджета."""
        self._model = model
        if session_id is not None:
            self._session_id = session_id
        self.query_one("#welcome-text", Static).update(self._info_text())