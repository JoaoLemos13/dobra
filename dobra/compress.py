"""
dobra.compress
Encoda um video 4K em resolucao menor com codec eficiente (AV1, H.265 ou H.264).
Usa NVENC quando disponivel para encoding acelerado por GPU.
"""
from __future__ import annotations
import os
import subprocess
from pathlib import Path

import click
from rich.console import Console

from dobra.utils import probe_video, ensure_dir, Timer, format_size

console = Console()


# Mapeia cada codec logico aos encoders FFmpeg (CPU e GPU).
# Builds comuns do FFmpeg no Windows (gyan.dev essentials) trazem
# libaom-av1 (encoder de referencia) mas nao libsvtav1. Usamos libaom-av1
# como padrao de CPU para AV1 e cairmos no NVENC quando disponivel.
CODEC_PRESETS = {
    "av1": {
        "cpu_encoder": "libaom-av1",   # funciona na build gyan.dev essentials
        "gpu_encoder": "av1_nvenc",    # RTX serie 40+ ou Blackwell (RTX 50)
        "pix_fmt": "yuv420p",          # 8-bit; libaom tambem aceita 10-bit
    },
    "h265": {
        "cpu_encoder": "libx265",
        "gpu_encoder": "hevc_nvenc",
        "pix_fmt": "yuv420p",
    },
    "h264": {
        "cpu_encoder": "libx264",
        "gpu_encoder": "h264_nvenc",
        "pix_fmt": "yuv420p",
    },
}


def _detect_available_encoders() -> set[str]:
    """
    Pergunta ao FFmpeg quais encoders ele tem. Cache o resultado.
    Serve para escolher dinamicamente o encoder certo e dar erro claro
    quando o usuario pede um que a build nao suporta.
    """
    import subprocess as _sp
    out = _sp.run(["ffmpeg", "-hide_banner", "-encoders"],
                  capture_output=True, text=True, check=False).stdout
    names = set()
    for line in out.splitlines():
        parts = line.strip().split()
        if len(parts) >= 2 and parts[0][:1] in {"V", "A", "S"}:
            names.add(parts[1])
    return names


_AVAILABLE_ENCODERS: set[str] | None = None


def _pick_encoder(codec: str, prefer_gpu: bool) -> tuple[str, str]:
    """Retorna (encoder_name, 'gpu'|'cpu'). Levanta ValueError se nenhum disponivel."""
    global _AVAILABLE_ENCODERS
    if _AVAILABLE_ENCODERS is None:
        _AVAILABLE_ENCODERS = _detect_available_encoders()
    cfg = CODEC_PRESETS[codec]

    order = []
    if prefer_gpu:
        order = [(cfg["gpu_encoder"], "gpu"), (cfg["cpu_encoder"], "cpu")]
    else:
        order = [(cfg["cpu_encoder"], "cpu"), (cfg["gpu_encoder"], "gpu")]

    # Fallback adicional para AV1 em CPU: se libaom-av1 ausente, tenta libsvtav1
    if codec == "av1":
        order.append(("libsvtav1", "cpu"))

    for enc, kind in order:
        if enc in _AVAILABLE_ENCODERS:
            return enc, kind

    raise ValueError(
        f"Nenhum encoder disponivel para codec '{codec}'. "
        f"Tentados: {[e for e, _ in order]}. "
        f"Reinstale o FFmpeg (build gyan.dev full tem mais encoders)."
    )


def compress_video(
    input_path: Path,
    output_path: Path,
    codec: str = "av1",
    target_height: int = 1080,
    crf: int = 28,
    preset: str = "medium",
    use_gpu: bool = False,
) -> dict:
    """
    Encoda `input_path` em `output_path` reduzindo a resolucao para `target_height`.
    Preserva o aspect ratio (escala pela altura). Devolve um dict com antes/depois.
    """
    input_path = Path(input_path).resolve()
    output_path = Path(output_path).resolve()
    ensure_dir(output_path.parent)

    if codec not in CODEC_PRESETS:
        raise ValueError(f"Codec nao suportado: {codec}. Use: {list(CODEC_PRESETS)}")

    info_before = probe_video(input_path)
    cfg = CODEC_PRESETS[codec]
    encoder, enc_kind = _pick_encoder(codec, prefer_gpu=use_gpu)

    # scale=-2:ALTURA mantem proporcao garantindo largura par
    vf_scale = f"scale=-2:{target_height}:flags=lanczos"

    cmd = [
        "ffmpeg", "-y",
        "-hide_banner", "-loglevel", "error", "-stats",
        "-i", str(input_path),
        "-vf", vf_scale,
        "-c:v", encoder,
        "-pix_fmt", cfg["pix_fmt"],
    ]

    if enc_kind == "gpu":
        # NVENC usa CQ em vez de CRF
        cmd += ["-cq", str(crf), "-preset", "p5"]
    elif encoder == "libaom-av1":
        # libaom exige -b:v 0 para CRF puro (senao vira "target bitrate")
        cmd += ["-crf", str(crf), "-b:v", "0", "-cpu-used", "4"]
    else:
        cmd += ["-crf", str(crf), "-preset", preset]

    # Compatibilidade MP4 com players nativos (Media Player, Quicktime):
    # - faststart: moove o moov atom pro inicio do arquivo
    # - yuv420p para AV1: alguns players nao reproduzem 10-bit
    if encoder in {"libaom-av1", "av1_nvenc"}:
        cmd += ["-pix_fmt", "yuv420p"]  # forca 8-bit mesmo que o preset peca 10-bit
    cmd += ["-movflags", "+faststart"]

    cmd += [
        "-c:a", "aac", "-b:a", "128k",
        str(output_path),
    ]

    console.print(f"[cyan]Encoding[/cyan] {input_path.name}")
    console.print(
        f"  [dim]codec:[/dim] {codec} | [dim]encoder:[/dim] {encoder} ({enc_kind}) | "
        f"[dim]altura:[/dim] {target_height}p | [dim]crf:[/dim] {crf}"
    )

    with Timer("encode") as t:
        subprocess.run(cmd, check=True)

    info_after = probe_video(output_path)
    ratio = info_before.size_mb / info_after.size_mb if info_after.size_mb > 0 else 0

    console.print(
        f"[green]OK[/green] "
        f"{format_size(info_before.size_mb)} -> {format_size(info_after.size_mb)} "
        f"([bold]{ratio:.1f}x[/bold] menor, {t.elapsed:.1f}s)"
    )

    return {
        "before": {
            "resolution": info_before.resolution,
            "size_mb": info_before.size_mb,
            "codec": info_before.codec,
            "duration_sec": info_before.duration_sec,
            "fps": info_before.fps,
        },
        "after": {
            "resolution": info_after.resolution,
            "size_mb": info_after.size_mb,
            "codec": info_after.codec,
        },
        "ratio": ratio,
        "encode_time_sec": t.elapsed,
    }


@click.command()
@click.option("--input", "-i", "input_path", required=True,
              type=click.Path(exists=True, path_type=Path))
@click.option("--output", "-o", "output_path", required=True,
              type=click.Path(path_type=Path))
@click.option("--codec", default=os.getenv("DOBRA_CODEC", "av1"),
              help="Codec: av1 | h265 | h264")
@click.option("--height", default=int(os.getenv("DOBRA_TARGET_HEIGHT", "1080")),
              help="Altura alvo em pixels")
@click.option("--crf", default=int(os.getenv("DOBRA_CRF", "28")),
              help="CRF (18-32, menor = melhor)")
@click.option("--preset", default=os.getenv("DOBRA_PRESET", "medium"),
              help="Preset de velocidade do encoder")
@click.option("--gpu", is_flag=True, help="Usa encoder NVENC (GPU)")
def main(input_path, output_path, codec, height, crf, preset, gpu):
    """Comprime um video reduzindo resolucao e trocando codec."""
    compress_video(input_path, output_path, codec, height, crf, preset, gpu)


if __name__ == "__main__":
    main()
