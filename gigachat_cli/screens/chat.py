"""Экран чата: шапка, лог с Markdown, спиннер, копирование, токены, скиллы."""

from rich.markdown import Markdown

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen, ModalScreen
from textual.widgets import Input, RichLog, Static, TextArea
from textual.binding import Binding

from gigachat_cli.core.file_edit import FileEditError
from gigachat_cli.core.session import ChatSession
from gigachat_cli.core.usage import count_tokens, format_balance, get_balance
from gigachat_cli.widgets.file_review import FileReview
from gigachat_cli.widgets.message_input import MessageInput

try:
    import pyperclip
except ImportError:
    pyperclip = None


SPINNER_FRAMES = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"


class AnswerScreen(ModalScreen):
    """Модальное окно с последним ответом для выделения и копирования."""

    CSS = """
    AnswerScreen {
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
    TextArea {
        height: 1fr;
    }
    """

    BINDINGS = [Binding("escape", "dismiss", "Закрыть")]

    def __init__(self, text: str) -> None:
        super().__init__()
        self._text = text

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Static("Ответ (выделите и Ctrl+C, Esc — закрыть)", id="title")
            yield TextArea(self._text, read_only=True, id="answer")

    def on_mount(self) -> None:
        self.query_one("#answer", TextArea).focus()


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
    #header-title {
        width: 1fr;
    }
    #spinner {
        width: 2;
        height: 1;
        color: #c792ea;
        display: none;
    }
    #spinner.visible {
        display: block;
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
        self._last_answer = ""
        self._spinner_timer = None
        self._spinner_index = 0

    def compose(self) -> ComposeResult:
        with Horizontal(id="header"):
            yield Static(self._header_text(), id="header-title")
            yield Static("", id="spinner")
        yield RichLog(id="log", markup=True, wrap=True)
        yield MessageInput(id="message-input")

    def _header_text(self, tokens: int | None = None) -> str:
        base = f"GigaChat CLI  ·  Модель: {self.session.get_model()}  ·  {self.session.directory}"
        if tokens is not None:
            base += f"  ·  Токенов: {tokens}"
        base += format_balance(get_balance())
        return base

    def _update_header(self, tokens: int | None = None) -> None:
        self.query_one("#header-title", Static).update(self._header_text(tokens))

    def on_mount(self) -> None:
        self._update_header()
        self.query_one("#log", RichLog).write("[dim]Чат готов. Введите сообщение.[/dim]")
        self.query_one(MessageInput).input.focus()

    def _start_spinner(self) -> None:
        spinner = self.query_one("#spinner", Static)
        spinner.add_class("visible")
        self._spinner_index = 0
        if self._spinner_timer is None:
            self._spinner_timer = self.set_interval(0.1, self._tick_spinner)

    def _tick_spinner(self) -> None:
        spinner = self.query_one("#spinner", Static)
        spinner.update(SPINNER_FRAMES[self._spinner_index % len(SPINNER_FRAMES)])
        self._spinner_index += 1

    def _stop_spinner(self) -> None:
        if self._spinner_timer is not None:
            self._spinner_timer.stop()
            self._spinner_timer = None
        spinner = self.query_one("#spinner", Static)
        spinner.remove_class("visible")
        spinner.update("")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        text = event.value.strip()
        event.input.value = ""
        if not text:
            return

        if text in ("/exit", "/quit", "/back"):
            self.app.pop_screen()
            return

        log = self.query_one("#log", RichLog)
        log.write(f"[bold cyan]› {text}[/bold cyan]")

        if text == "/copy":
            self._copy_last()
            return

        if text == "/answer":
            self._show_answer_area()
            return

        if text.startswith("/use "):
            name = text[5:].strip()
            skill = self.session.skills.get(name)
            if skill:
                self.session.skills.set_enabled(name, True)
                log.write(f"[green]Скилл '{name}' включён для этого чата.[/green]")
            else:
                log.write(f"[red]Скилл '{name}' не найден.[/red]")
            self.query_one(MessageInput).input.focus()
            return

        if text == "/skills":
            skills = self.session.skills.list()
            if not skills:
                log.write("[dim]Скиллов нет.[/dim]")
            else:
                for s in skills:
                    mark = "●" if s.enabled else "○"
                    log.write(f"[cyan]{mark}[/cyan] {s.name} — {s.description}")
            self.query_one(MessageInput).input.focus()
            return

        if text.startswith("/skill on "):
            name = text[10:].strip()
            ok = self.session.skills.set_enabled(name, True)
            log.write(f"[green]Скилл '{name}' включён.[/green]" if ok else f"[red]Скилл '{name}' не найден.[/red]")
            self.query_one(MessageInput).input.focus()
            return

        if text.startswith("/skill off "):
            name = text[11:].strip()
            ok = self.session.skills.set_enabled(name, False)
            log.write(f"[yellow]Скилл '{name}' выключен.[/yellow]" if ok else f"[red]Скилл '{name}' не найден.[/red]")
            self.query_one(MessageInput).input.focus()
            return

        if text.startswith("/edit"):
            self._start_spinner()
            self.session.start(lambda: self._handle_edit(text))
            return
        if text.startswith("/fix"):
            self._start_spinner()
            self.session.start(lambda: self._handle_fix(text))
            return

        tokens = count_tokens(text)
        self._update_header(tokens)
        self._start_spinner()
        self.session.start(lambda: self._handle(text))

    def _copy_last(self) -> None:
        log = self.query_one("#log", RichLog)
        if not self._last_answer:
            log.write("[yellow]Нечего копировать.[/yellow]")
        elif pyperclip is None:
            log.write("[red]pyperclip не установлен. Выполните: pip install pyperclip[/red]")
        else:
            try:
                pyperclip.copy(self._last_answer)
                log.write("[green]Последний ответ скопирован в буфер обмена.[/green]")
            except Exception as error:
                log.write(f"[red]Не удалось скопировать: {error}[/red]")
        self.query_one(MessageInput).input.focus()

    def _show_answer_area(self) -> None:
        if not self._last_answer:
            self.query_one("#log", RichLog).write("[yellow]Нет ответа для показа.[/yellow]")
            self.query_one(MessageInput).input.focus()
            return
        self.app.push_screen(AnswerScreen(self._last_answer))

    async def _handle(self, text: str) -> None:
        log = self.query_one("#log", RichLog)
        is_cmd, cmd = self.session._commands.is_terminal_command(text)
        try:
            if is_cmd:
                ok, out, code = await self.session.execute_command(cmd)
                log.write(f"[dim]{out}[/dim]")
                self._update_header()
                return

            buffer = []
            async for chunk in self.session.answer(text):
                if chunk.content:
                    buffer.append(chunk.content)
                if chunk.error:
                    if buffer:
                        answer = "".join(buffer)
                        self._last_answer = answer
                        log.write(Markdown(answer))
                        buffer.clear()
                    log.write(f"[red]{chunk.error}[/red]")
                if chunk.is_final:
                    break
            if buffer:
                answer = "".join(buffer)
                self._last_answer = answer
                log.write(Markdown(answer))
        except FileEditError as error:
            log.write(f"[red]{error}[/red]")
        except Exception as error:
            log.write(f"[red]Ошибка: {error}[/red]")
        finally:
            self._stop_spinner()
            self.query_one(MessageInput).input.focus()

    async def _handle_edit(self, text: str) -> None:
        log = self.query_one("#log", RichLog)
        parts = text.split(maxsplit=2)
        if len(parts) < 3:
            log.write("[yellow]Использование: /edit <путь> <задание>[/yellow]")
            self._stop_spinner()
            self.query_one(MessageInput).input.focus()
            return

        _, path, instruction = parts
        try:
            snapshot = self.session.snapshot(path)
            edit = await self.session.propose_edit(snapshot, instruction)
        except FileEditError as error:
            log.write(f"[red]{error}[/red]")
            self._stop_spinner()
            self.query_one(MessageInput).input.focus()
            return
        except OSError as error:
            log.write(f"[red]Ошибка: {error}[/red]")
            self._stop_spinner()
            self.query_one(MessageInput).input.focus()
            return

        diff = edit.diff()
        self._stop_spinner()
        if not diff:
            log.write("[dim]Изменений нет.[/dim]")
            self.query_one(MessageInput).input.focus()
            return

        self._pending_edit = edit
        self.app.push_screen(
            FileReview(diff, f"Правка {path}"),
            callback=self._on_edit_review,
        )

    def _on_edit_review(self, approved: bool | None) -> None:
        log = self.query_one("#log", RichLog)
        edit = self._pending_edit
        self._pending_edit = None
        if approved and edit is not None:
            try:
                self.session.apply_edit(edit)
                log.write("[green]Правка применена.[/green]")
            except FileEditError as error:
                log.write(f"[red]{error}[/red]")
            except OSError as error:
                log.write(f"[red]Ошибка записи: {error}[/red]")
        else:
            log.write("[dim]Правка отклонена.[/dim]")
        self.query_one(MessageInput).input.focus()

    async def _handle_fix(self, text: str) -> None:
        log = self.query_one("#log", RichLog)
        undo = None
        try:
            ok, out, code = await self.session.run_check()
            log.write(f"[dim]{out}[/dim]")
            if ok:
                log.write("[green]Проверка пройдена.[/green]")
                return
            log.write("[yellow]Проверка не пройдена, предлагаю откат.[/yellow]")
            try:
                undo = self.session.undo_edit()
            except FileEditError:
                log.write("[dim]Нет активной правки для отката.[/dim]")
                return
        finally:
            self._stop_spinner()

        self._pending_undo = undo
        self.app.push_screen(
            FileReview(undo.diff(), "Откат последней правки"),
            callback=self._on_undo_review,
        )

    def _on_undo_review(self, approved: bool | None) -> None:
        log = self.query_one("#log", RichLog)
        undo = self._pending_undo
        self._pending_undo = None
        if approved and undo is not None:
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
        if self.session.busy:
            self.session.cancel()
        self.app.pop_screen()