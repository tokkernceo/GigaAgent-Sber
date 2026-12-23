# screens/welcome.py
from textual.app import ComposeResult
from textual.screen import Screen
from textual.containers import Horizontal, Vertical
from textual.widgets import Static, Input, RichLog
from textual.binding import Binding
from pathlib import Path
import uuid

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
    """Лого слева, приветствие справа, общая рамка."""

    def __init__(self, model: str, session_id: str) -> None:
        super().__init__(id="welcome")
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


class WelcomeScreen(Screen):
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

    def __init__(self) -> None:
        super().__init__()
        self.session_id = str(uuid.uuid4())
        self.model = "not set"

    def compose(self) -> ComposeResult:
        yield WelcomePanel(self.model, self.session_id)
        yield RichLog(id="log", markup=True, wrap=True)
        yield Input(placeholder="Введите команду (/help, /setup, /exit)...", id="prompt")

    def on_mount(self) -> None:
        self.query_one("#log", RichLog).write(
            "[dim]Сессия запущена. Введите /help для списка команд.[/dim]"
        )
        self.query_one("#prompt", Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        cmd = event.value.strip()
        self.query_one("#prompt", Input).value = ""
        if not cmd:
            return
        log = self.query_one("#log", RichLog)
        log.write(f"[bold cyan]› {cmd}[/bold cyan]")

        if cmd in ("/exit", "/quit"):
            self.app.exit()
        elif cmd == "/help":
            log.write(
                "[green]/setup[/green]  — ввести токен GigaChat\n"
                "[green]/model[/green]  — выбрать модель\n"
                "[green]/chat[/green]   — перейти в чат\n"
                "[green]/clear[/green]  — очистить историю\n"
                "[green]/exit[/green]   — выход"
            )
        elif cmd == "/setup":
            self._ask_token()
        elif cmd == "/chat":
            self.app.push_screen("chat")
        else:
            log.write(f"[dim]Неизвестная команда: {cmd}[/dim]")
        self.query_one("#prompt", Input).focus()

    def _ask_token(self) -> None:
        """Маскированный ввод токена через Input(password=True)."""
        log = self.query_one("#log", RichLog)
        log.write("[yellow]Введите Authorization Key (ввод скрыт):[/yellow]")
        token_input = Input(password=True, placeholder="Authorization Key...", id="token")
        self.mount(token_input)
        token_input.focus()

        def on_submit(event: Input.Submitted) -> None:
            token = event.value.strip()
            token_input.remove()
            if not token:
                log.write("[red]Токен не введён.[/red]")
                return
            import os
            os.environ["GIGACHAT_API_KEY"] = token
            self.model = "GigaChat-2"
            self.app.query_one(WelcomePanel).remove()
            self.mount(WelcomePanel(self.model, self.session_id), before="#log")
            log.write("[green]Токен сохранён в GIGACHAT_API_KEY, модель: GigaChat-2[/green]")
            self.query_one("#prompt", Input).focus()

        token_input.submit = on_submit  