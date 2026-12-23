"""Модальное окно подтверждения правки файла: diff и выбор."""

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Static, Button


class FileReview(ModalScreen[bool]):
    """Показать diff и вернуть True/False по выбору пользователя."""

    DEFAULT_CSS = """
    FileReview {
        align: center middle;
    }
    #dialog {
        width: 90%;
        height: 80%;
        border: round #5c9ded;
        background: #1e1e1e;
        padding: 1 2;
    }
    #title {
        color: #c792ea;
        text-style: bold;
    }
    #diff {
        height: 1fr;
        overflow-y: auto;
        color: #d0d0d0;
    }
    #buttons {
        height: auto;
        align-horizontal: right;
    }
    Button {
        margin-left: 1;
    }
    """

    def __init__(self, diff: str, title: str = "Предлагаемая правка") -> None:
        super().__init__()
        self._diff = diff
        self._title = title

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Static(self._title, id="title")
            yield Static(self._diff, id="diff")
            with Horizontal(id="buttons"):
                yield Button("Применить (y)", id="apply", variant="success")
                yield Button("Отмена (n)", id="cancel", variant="error")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "apply")

    def key_y(self) -> None:
        self.dismiss(True)

    def key_n(self) -> None:
        self.dismiss(False)

    def key_escape(self) -> None:
        self.dismiss(False)