"""
dobra.utils
Helpers para FFmpeg, IO, benchmarks e logging bonitinho no terminal.
"""
from __future__ import annotations
import json
import os
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from rich.console import Console

load_dotenv()

console = Console()


@dataclass
class VideoInfo:
    """Metadados de um video, obtidos via ffprobe."""
    path: Path
    width: int
    height: int
    duration_sec: float
    fps: float
    codec: str
    bitrate_kbps: int
    size_mb: float

    @property
    def resolution(self) -> str:
        return f"{self.width}x{self.height}"


def probe_video(path: Path) -> VideoInfo:
    """Roda ffprobe no arquivo e devolve um VideoInfo tipado."""
    path = Path(path).resolve()
    if not path.exists():
        raise FileNotFoundError(path)

    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height,avg_frame_rate,codec_name,bit_rate,duration",
        "-show_entries", "format=duration,bit_rate,size",
        "-of", "json",
        str(path),
    ]
    out = subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
    data = json.loads(out)
    stream = data["streams"][0]
    fmt = data["format"]

    num, den = stream["avg_frame_rate"].split("/")
    fps = float(num) / float(den) if float(den) != 0 else 0

    return VideoInfo(
        path=path,
        width=int(stream["width"]),
        height=int(stream["height"]),
        duration_sec=float(fmt.get("duration", stream.get("duration", 0))),
        fps=fps,
        codec=stream.get("codec_name", "unknown"),
        bitrate_kbps=int(int(fmt.get("bit_rate", 0)) / 1000) if fmt.get("bit_rate") else 0,
        size_mb=int(fmt.get("size", 0)) / (1024 * 1024),
    )


def ensure_dir(p: Path) -> Path:
    """Garante que a pasta exista, criando-a se precisar."""
    p = Path(p)
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_env(key: str, default: Optional[str] = None) -> str:
    """Le variavel do ambiente (.env ja foi carregado)."""
    return os.getenv(key, default) if default is not None else os.getenv(key, "")


class Timer:
    """Context manager simples para medir tempo de execucao."""
    def __init__(self, label: str = ""):
        self.label = label
        self.elapsed = 0.0

    def __enter__(self):
        self._start = time.perf_counter()
        return self

    def __exit__(self, *args):
        self.elapsed = time.perf_counter() - self._start

    def __str__(self) -> str:
        return f"{self.label}: {self.elapsed:.2f}s"


def format_size(mb: float) -> str:
    """Formata bytes em MB ou GB legivel."""
    if mb < 1024:
        return f"{mb:.1f} MB"
    return f"{mb / 1024:.2f} GB"
