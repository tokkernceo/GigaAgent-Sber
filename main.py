from textual.app import App, ComposeResult
from textual.containers import Vertical, Horizontal
from textual.widgets import Static, Input, RichLog
from textual.binding import Binding
from textual.reactive import reactive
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

MODEL = "not set"
SESSION_ID = str(uuid.uuid4())


class WelcomePanel(Static):
    """Приветственная панель"""

    def render(self) -> str:
        cwd = Path.cwd()
        return (
            "╭──────────────────────────────────────────────────────╮\n"
            "│     Привет, Вы GigaChat CLI                          │\n"
            "│     Отправьте /help для получения инфомрации         │\n"
            "│                                                      │\n"
           f"│  Директория: {str(cwd)[:40]:<40}│\n"
           f"│  Сессия:     {SESSION_ID[:40]:<40}│\n"
           f"│  Модель:     {MODEL:<40}│\n"
            "╰──────────────────────────────────────────────────────╯"
        )


class GigaChatCLI(App):
    CSS = """
    Screen {
        background: #1e1e1e;
    }
    #logo {
        color: #c792ea;
        padding: 0 1;
    }
    #welcome {
        border: round #5c9ded;
        padding: 0 1;
        margin: 0 1;
        color: #d0d0d0;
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

    BINDINGS = [
        Binding("ctrl+c", "quit", "Quit", priority=True),
    ]

    def compose(self) -> ComposeResult:
        yield Static(LOGO, id="logo")
        yield WelcomePanel(id="welcome")
        yield RichLog(id="log", markup=True, wrap=True)
        yield Input(placeholder="Введите команду (/help, /setup, /exit)...", id="prompt")

    def on_mount(self) -> None:
        self.query_one("#log", RichLog).write(
            "[dim]Сессия запущена. Введите /help для списка команд.[/dim]"
        )
        self.query_one("#prompt", Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        cmd = event.value.strip()
        prompt = self.query_one("#prompt", Input)
        prompt.value = ""

        if not cmd:
            return

        log = self.query_one("#log", RichLog)
        log.write(f"[bold cyan]› {cmd}[/bold cyan]")

        if cmd in ("/exit", "/quit"):
            self.exit()
        elif cmd == "/help":
            log.write(
                "[green]/setup[/green]  — настроить токен и модель\n"
                "[green]/help[/green]   — эта справка\n"
                "[green]/exit[/green]   — выход"
            )
        elif cmd == "/setup":
            log.write("[yellow]Настройка[/yellow]")
        else:
            log.write(f"[dim]Неизвестная команда: {cmd}[/dim]")
        prompt.focus()


if __name__ == "__main__":
    GigaChatCLI().run()