#!/usr/bin/env python3
"""
jazz.py — Read jazz.md, browse links with arrow keys, play with yt-dlp + mpv
"""

import re
import sys
import subprocess
from pathlib import Path

import yt_dlp
from rich.console import Console
from rich.markdown import Markdown
from rich.text import Text
from rich.panel import Panel
from rich import box
from rich.live import Live
from rich.table import Table
import readchar  # pip install readchar

JAZZ_FILE = Path("jazz.md")
console = Console()


def extract_links(md_text: str) -> list[dict]:
    """Pull out all markdown links: [label](url)"""
    pattern = r"\[([^\]]+)\]\((https?://[^\)]+)\)"
    matches = re.findall(pattern, md_text)
    return [{"label": label, "url": url} for label, url in matches]


def play_url(url: str):
    """Stream URL via yt-dlp → mpv (no download)."""
    console.print(f"\n[bold green]▶ Fetching stream...[/bold green] [dim]{url}[/dim]")
    try:
        ydl_opts = {"quiet": True, "no_warnings": True, "format": "bestaudio/best"}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            stream_url = info.get("url") or (info.get("formats") or [{}])[-1].get("url")
            title = info.get("title", "Unknown")

        console.print(f"[bold cyan]♫  Now playing:[/bold cyan] {title}")
        console.print("[dim]Press Ctrl+C or q in mpv to stop.[/dim]\n")
        subprocess.run(["mpv", "--no-video", stream_url])
    except yt_dlp.utils.DownloadError as e:
        console.print(f"[red]yt-dlp error:[/red] {e}")
    except FileNotFoundError:
        console.print("[red]mpv not found.[/red] Install it: brew install mpv / apt install mpv")
    except KeyboardInterrupt:
        console.print("\n[yellow]Playback interrupted.[/yellow]")


def build_table(links: list[dict], selected: int) -> Table:
    table = Table(
        box=box.SIMPLE,
        show_header=False,
        padding=(0, 1),
        expand=True,
    )
    table.add_column("", style="dim", width=3)
    table.add_column("Label")
    table.add_column("URL", style="dim")

    for i, link in enumerate(links):
        if i == selected:
            prefix = Text("▶", style="bold green")
            label = Text(link["label"], style="bold white on dark_green")
            url = Text(link["url"], style="green")
        else:
            prefix = Text("  ")
            label = Text(link["label"], style="white")
            url = Text(link["url"], style="dim blue")
        table.add_row(prefix, label, url)

    return table


def run():
    if not JAZZ_FILE.exists():
        console.print("[red]jazz.md not found in current directory.[/red]")
        sys.exit(1)

    md_text = JAZZ_FILE.read_text()
    links = extract_links(md_text)

    if not links:
        console.print("[yellow]No links found in jazz.md.[/yellow]")
        console.print(Markdown(md_text))
        sys.exit(0)

    # Show the markdown file first
    console.print(Panel(Markdown(md_text), title="[bold]jazz.md[/bold]", border_style="blue"))
    console.print(
        "\n[dim]↑ ↓  navigate   [bold white]Enter[/bold white] play   [bold white]q[/bold white] quit[/dim]\n"
    )

    selected = 0

    with Live(
        Panel(build_table(links, selected), title="[bold cyan]Select a track[/bold cyan]", border_style="cyan"),
        console=console,
        refresh_per_second=30,
        screen=False,
    ) as live:
        while True:
            key = readchar.readkey()

            if key in (readchar.key.UP, "k"):
                selected = (selected - 1) % len(links)
            elif key in (readchar.key.DOWN, "j"):
                selected = (selected + 1) % len(links)
            elif key in (readchar.key.ENTER, "\r", "\n"):
                live.stop()
                play_url(links[selected]["url"])
                live.start()
            elif key in ("q", "Q", readchar.key.CTRL_C):
                break

            live.update(
                Panel(build_table(links, selected), title="[bold cyan]Select a track[/bold cyan]", border_style="cyan")
            )

    console.print("\n[dim]Bye ♫[/dim]")


if __name__ == "__main__":
    run()