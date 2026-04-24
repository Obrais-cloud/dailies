"""CLI entry point for dailies."""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import webbrowser
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.text import Text

from . import __version__
from .color import extract_palette
from .extract import ClipInfo, SceneFrame, extract_scenes, find_videos, probe_clip
from .report import generate_report
from .vision import caption_frame, check_ollama, find_vision_model

console = Console()


def _banner():
    console.print(
        Panel(
            Text("dailies", style="bold #e8a635", justify="center"),
            subtitle=f"v{__version__}",
            border_style="#333333",
            padding=(0, 2),
        )
    )


def cmd_report(args):
    _banner()

    folder = Path(args.folder).resolve()
    if not folder.is_dir():
        console.print(f"[red]Error:[/] {folder} is not a directory")
        sys.exit(1)

    # Find videos
    videos = find_videos(folder)
    if not videos:
        console.print(f"[yellow]No video files found in {folder}[/]")
        sys.exit(0)

    console.print(f"  [dim]Found[/] [bold]{len(videos)}[/] [dim]clips in[/] {folder.name}")

    # Check Ollama
    vision_model = None
    if not args.no_ai:
        host = args.ollama_host
        if check_ollama(host):
            vision_model = args.model or find_vision_model(host)
            if vision_model:
                console.print(f"  [dim]Vision model:[/] [bold #e8a635]{vision_model}[/]")
            else:
                console.print("  [dim]No vision model found — captions disabled[/]")
        else:
            console.print("  [dim]Ollama offline — captions disabled[/]")
    else:
        console.print("  [dim]AI captions disabled (--no-ai)[/]")

    console.print()

    # Work dir for thumbnails
    work_dir = Path(tempfile.mkdtemp(prefix="dailies_"))

    try:
        # Probe clips
        clips: list[ClipInfo] = []
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(bar_width=30),
            MofNCompleteColumn(),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("Probing clips", total=len(videos))
            for v in videos:
                clips.append(probe_clip(v))
                progress.advance(task)

        # Extract scenes
        scenes_by_clip: dict[str, list[SceneFrame]] = {}
        total_expected = len(clips) * args.max_scenes
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(bar_width=30),
            MofNCompleteColumn(),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("Extracting scenes", total=len(clips))
            for clip in clips:
                scenes = extract_scenes(
                    clip, work_dir,
                    threshold=args.threshold,
                    max_scenes=args.max_scenes,
                )
                scenes_by_clip[str(clip.path)] = scenes
                progress.advance(task)

        all_scenes = [s for scenes in scenes_by_clip.values() for s in scenes]
        console.print(f"  [dim]Extracted[/] [bold]{len(all_scenes)}[/] [dim]scene frames[/]")

        # Color palettes
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(bar_width=30),
            MofNCompleteColumn(),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("Extracting palettes", total=len(all_scenes))
            for scene in all_scenes:
                scene.palette = extract_palette(scene.thumbnail_path)
                progress.advance(task)

        # AI captions
        if vision_model:
            host = args.ollama_host
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(bar_width=30),
                MofNCompleteColumn(),
                TimeElapsedColumn(),
                console=console,
            ) as progress:
                task = progress.add_task("AI captioning", total=len(all_scenes))
                for scene in all_scenes:
                    scene.caption = caption_frame(scene.thumbnail_path, vision_model, host)
                    progress.advance(task)

        # Generate report
        output = Path(args.output) if args.output else folder / "dailies_report.html"
        generate_report(
            clips=clips,
            scenes_by_clip=scenes_by_clip,
            folder_name=folder.name,
            output_path=output,
            vision_model=vision_model,
        )

        console.print()
        console.print(f"  [bold #e8a635]✓[/] Report saved to [bold]{output}[/]")

        if args.open:
            webbrowser.open(str(output))

    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(
        prog="dailies",
        description="Automated dailies report generator for filmmakers.",
    )
    parser.add_argument("--version", action="version", version=f"dailies {__version__}")

    sub = parser.add_subparsers(dest="command")

    rpt = sub.add_parser("report", help="Generate a dailies report from a footage folder")
    rpt.add_argument("folder", help="Path to folder containing video files")
    rpt.add_argument("-o", "--output", help="Output HTML path (default: <folder>/dailies_report.html)")
    rpt.add_argument("-m", "--model", help="Ollama vision model to use (auto-detected by default)")
    rpt.add_argument("--ollama-host", default="http://localhost:11434", help="Ollama API host")
    rpt.add_argument("--no-ai", action="store_true", help="Skip AI captioning")
    rpt.add_argument("--threshold", type=float, default=0.3, help="Scene detection threshold (0-1, default 0.3)")
    rpt.add_argument("--max-scenes", type=int, default=8, help="Max scenes per clip (default 8)")
    rpt.add_argument("--open", action="store_true", help="Open report in browser after generation")
    rpt.set_defaults(func=cmd_report)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(0)

    args.func(args)
