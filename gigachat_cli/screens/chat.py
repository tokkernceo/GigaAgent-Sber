"""Экран чата: шапка, лог диалога, поле ввода, правки файлов."""

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Input, RichLog, Static
from textual.binding import Binding

from gigachat_cli.core.file_edit import FileEditError
from gigachat_cli.core.session import ChatSession
from gigachat_cli.widgets.file_review import FileReview
from gigachat_cli.widgets.message_input import MessageInput


class ChatScreen(Screen):
    """Чат в нашем оформлении."""

    CSS = """
    ChatScreen {
        background: #1e1e1e;
    }
    #header {
        height: 3;
        border: round #5c9ded;
        margin: 0 1;
        padding: 0 1;
        color: #d0d0d0;
    }
    #log {
        height: 1fr;
        margin: 0 1;
    }
    """

    BINDINGS = [
        Binding("ctrl+c", "cancel_or_quit", "Cancel/Quit", priority=True),
        Binding("escape", "back", "Назад", priority=True),
    ]

    def __init__(self, *, store=None, yolo: bool = False) -> None:
        super().__init__()
        self.session = ChatSession()
        self._store = store
        self._yolo = yolo

    def compose(self) -> ComposeResult:
        yield Static(self._header_text(), id="header")
        yield RichLog(id="log", markup=True, wrap=True)
        yield MessageInput(id="message-input")

    def _header_text(self) -> str:
        return f"GigaChat CLI  ·  Модель: {self.session.get_model()}  ·  {self.session.directory}"

    def on_mount(self) -> None:
        self.query_one("#log", RichLog).write("[dim]Чат готов. Введите сообщение.[/dim]")
        self.query_one(MessageInput).input.focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        text = event.value.strip()
        event.input.value = ""
        if not text:
            return

        # Выход из чата обратно на стартовый экран
        if text in ("/exit", "/quit", "/back"):
            self.app.pop_screen()
            return

        log = self.query_one("#log", RichLog)
        log.write(f"[bold cyan]› {text}[/bold cyan]")

        if text.startswith("/edit"):
            self.session.start(lambda: self._handle_edit(text))
            return
        if text.startswith("/fix"):
            self.session.start(lambda: self._handle_fix(text))
            return

        self.session.start(lambda: self._handle(text))

    async def _handle(self, text: str) -> None:
        log = self.query_one("#log", RichLog)
        is_cmd, cmd = self.session._commands.is_terminal_command(text)
        try:
            if is_cmd:
                ok, out, code = await self.session.execute_command(cmd)
                log.write(f"[dim]{out}[/dim]")
                return
            async for chunk in self.session.answer(text):
                if chunk.content:
                    log.write(chunk.content)
                if chunk.error:
                    log.write(f"[red]{chunk.error}[/red]")
                if chunk.is_final:
                    break
        except FileEditError as error:
            log.write(f"[red]{error}[/red]")
        except Exception as error:
            log.write(f"[red]Ошибка: {error}[/red]")
        finally:
            self.query_one(MessageInput).input.focus()

    async def _handle_edit(self, text: str) -> None:
        """Обработать /edit <путь> <задание>."""
        log = self.query_one("#log", RichLog)
        parts = text.split(maxsplit=2)
        if len(parts) < 3:
            log.write("[yellow]Использование: /edit <путь> <задание>[/yellow]")
            self.query_one(MessageInput).input.focus()
            return

        _, path, instruction = parts
        try:
            snapshot = self.session.snapshot(path)
            edit = await self.session.propose_edit(snapshot, instruction)
        except FileEditError as error:
            log.write(f"[red]{error}[/red]")
            self.query_one(MessageInput).input.focus()
            return

        diff = edit.diff()
        if not diff:
            log.write("[dim]Изменений нет.[/dim]")
            self.query_one(MessageInput).input.focus()
            return

        approved = await self.app.push_screen_wait(FileReview(diff, f"Правка {path}"))
        if approved:
            try:
                self.session.apply_edit(edit)
                log.write(f"[green]Файл {path} изменён. Откат: /fix или повторный /edit.[/green]")
            except FileEditError as error:
                log.write(f"[red]{error}[/red]")
        else:
            log.write("[dim]Правка отклонена.[/dim]")
        self.query_one(MessageInput).input.focus()

    async def _handle_fix(self, text: str) -> None:
        """Обработать /fix: запустить проверку и предложить откат при ошибке."""
        log = self.query_one("#log", RichLog)
        ok, out, code = await self.session.run_check()
        log.write(f"[dim]{out}[/dim]")
        if ok:
            log.write("[green]Проверка пройдена.[/green]")
            self.query_one(MessageInput).input.focus()
            return

        log.write("[yellow]Проверка не пройдена, предлагаю откат последней правки.[/yellow]")
        try:
            undo = self.session.undo_edit()
        except FileEditError:
            log.write("[dim]Нет активной правки для отката. Укажите файл через /edit.[/dim]")
            self.query_one(MessageInput).input.focus()
            return

        approved = await self.app.push_screen_wait(FileReview(undo.diff(), "Откат последней правки"))
        if approved:
            try:
                self.session.apply_edit(undo, previous_undo=undo)
                log.write("[green]Откат применён.[/green]")
            except FileEditError as error:
                log.write(f"[red]{error}[/red]")
        else:
            log.write("[dim]Откат отклонён.[/dim]")
        self.query_one(MessageInput).input.focus()

    def action_cancel_or_quit(self) -> None:
        if self.session.busy:
            self.session.cancel()
        else:
            self.app.exit()

    def action_back(self) -> None:
        """Вернуться на стартовый экран."""
        if self.session.busy:
            self.session.cancel()
        self.app.pop_screen()