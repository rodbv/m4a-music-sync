"""The timeline of one run: search, download, process, copy, eject."""

from contextlib import contextmanager

from rich.console import Console
from rich.panel import Panel
from rich.progress import BarColumn, Progress, TaskProgressColumn, TextColumn

STAGES = {
    "search": "Procurar",
    "download": "Baixar",
    "process": "Arrumar",
    "copy": "Copiar",
}
WAITING, ACTIVE, DONE = "[dim]○", "[yellow]●", "[green]✓"


class Timeline:
    def __init__(self, console=None):
        self.console = console or Console()
        self.progress = Progress(
            TextColumn("{task.fields[mark]}"),
            TextColumn("{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            # Song names can have brackets, which are not style marks.
            TextColumn("{task.fields[song]}", markup=False),
            console=self.console,
        )
        self.tasks = {
            stage: self.progress.add_task(f"{name:<9}", total=1, mark=WAITING, song="")
            for stage, name in STAGES.items()
        }

    def __enter__(self):
        self.progress.start()
        return self

    def __exit__(self, *_):
        self.progress.stop()

    def report(self, stage, song, done, total):
        finished = done >= total
        started = done or song or stage == "search"
        self.progress.update(
            self.tasks[stage],
            # A stage with nothing to do is complete.
            completed=done if total else 1,
            total=total or 1,
            mark=DONE if finished else ACTIVE if started else WAITING,
            song="" if finished else song,
        )

    @contextmanager
    def paused(self):
        """Stop drawing while the user answers a question."""
        self.progress.stop()
        try:
            yield
        finally:
            self.progress.start()

    def do_not_unplug(self):
        self.progress.print("[bold red]NÃO DESCONECTE O PLAYER: copiando as músicas")

    def show_ok_to_eject(self):
        self.console.print(
            Panel("PODE EJETAR O PLAYER", style="bold green", expand=False, padding=(1, 4))
        )
