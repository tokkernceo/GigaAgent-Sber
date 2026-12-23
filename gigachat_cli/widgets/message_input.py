"""Поле ввода с выпадающим автодополнением путей для !команд."""

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Input, OptionList
from textual.widgets.option_list import Option

from gigachat_cli.core.command import CommandUtils
from gigachat_cli.core.file import FileUtils, complete_path_argument


class MessageInput(Vertical):
    """Поле ввода + выпадающий список подсказок файлов."""

    DEFAULT_CSS = """
    MessageInput {
        height: auto;
        dock: bottom;
        margin: 0 1;
    }
    #prompt {
        width: 100%;
    }
    #completions {
        display: none;
        height: auto;
        max-height: 8;
        border: round #5c9ded;
        background: #252526;
    }
    #completions.visible {
        display: block;
    }
    """

    def __init__(self, *, id: str = "message-input") -> None:
        super().__init__(id=id)
        self._commands = CommandUtils()
        self._files = FileUtils(self._commands)

    def compose(self) -> ComposeResult:
        yield Input(placeholder="Сообщение или !команда...", id="prompt")
        yield OptionList(id="completions")

    def on_mount(self) -> None:
        self.query_one("#prompt", Input).focus()

    @property
    def input(self) -> Input:
        return self.query_one("#prompt", Input)

    def on_input_changed(self, event: Input.Changed) -> None:
        text = event.value
        options = self.query_one("#completions", OptionList)

        if not self._files.should_show_files(text):
            options.remove_class("visible")
            return

        names, _, _ = self._files.get_files_for_completion(text)
        if not names:
            options.remove_class("visible")
            return

        options.clear_options()
        for name in names[:20]:
            options.add_option(Option(name))
        options.add_class("visible")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        options = self.query_one("#completions", OptionList)
        # Enter перехватываем только когда реально открыт список подсказок для файловой команды
        if "visible" in options.classes and self._files.should_show_files(self.input.value):
            event.stop()
            self._apply_selected()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self._apply_selected()

    def _apply_selected(self) -> None:
        options = self.query_one("#completions", OptionList)
        highlighted = options.highlighted
        if highlighted is None:
            return
        name = options.get_option_at_index(highlighted).prompt
        text = self.input.value
        self.input.value = complete_path_argument(text, str(name))
        self.input.cursor_position = len(self.input.value)
        options.remove_class("visible")

    def action_escape(self) -> None:
        self.query_one("#completions", OptionList).remove_class("visible")
        self.input.focus()