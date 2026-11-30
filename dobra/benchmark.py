"""
dobra.benchmark
Comparacao sistematica entre pipelines: Original | AV1 direto | Dobra.

Metricas:
  - VMAF (libvmaf via FFmpeg)
  - SSIM
  - PSNR
  - Tamanho em MB
  - Tempo de encode
"""
from __future__ import annotations
import json
import subprocess
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from dobra.compress import compress_video
from dobra.utils import probe_video, ensure_dir, format_size

console = Console()


def run_vmaf(reference: Path, distorted: Path) -> dict:
    """
    Roda libvmaf e extrai o score do stderr do FFmpeg.

    libvmaf exige mesma resolucao nos dois inputs. Esta funcao escala
    automaticamente o `distorted` ao tamanho do `reference` antes de
    comparar, usando Lanczos. Isso evita erros 'Failed to configure
    input pad' quando as resolucoes nao batem.

    libvmaf imprime algo como 'VMAF score: 95.3' no stderr ao final.
    """
    import re
    ref_info = probe_video(reference)

    # Filter chain: escala distorted (stream 0) para tamanho do reference,
    # depois junta com reference (stream 1) e passa pro libvmaf.
    filter_chain = (
        f"[0:v]scale={ref_info.width}:{ref_info.height}:flags=lanczos,"
        f"fps={ref_info.fps:.6f}[d];"
        f"[d][1:v]libvmaf"
    )

    cmd = [
        "ffmpeg", "-hide_banner",
        "-i", str(distorted),
        "-i", str(reference),
        "-lavfi", filter_chain,
        "-f", "null", "-",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    stderr = result.stderr + result.stdout

    match = re.search(r"VMAF\s+score:\s*([\d.]+)", stderr)
    if match:
        score = float(match.group(1))
        return {
            "vmaf_mean": round(score, 2),
            "vmaf_min": round(score, 2),
            "vmaf_max": round(score, 2),
        }

    # Debug: se nao achou, salva as ultimas linhas pra diagnostico
    debug_path = Path("results") / "_vmaf_debug.log"
    try:
        debug_path.parent.mkdir(parents=True, exist_ok=True)
        debug_path.write_text(stderr[-3000:], encoding="utf-8")
    except Exception:
        pass

    return {"vmaf_mean": 0, "vmaf_min": 0, "vmaf_max": 0}


def _parse_ffmpeg_metric(stderr: str, key: str) -> float:
    """Extrai metrica numerica de uma linha tipo 'Y:35.123 U:... All:40.1'."""
    for line in stderr.splitlines():
        if key in line:
            try:
                parts = line.split(key)[1].strip().split()
                return float(parts[0].replace(",", "."))
            except (IndexError, ValueError):
                continue
    return 0.0


def run_psnr_ssim(reference: Path, distorted: Path) -> dict:
    """Calcula PSNR e SSIM frame-a-frame via FFmpeg."""
    cmd_psnr = [
        "ffmpeg", "-hide_banner", "-loglevel", "info",
        "-i", str(distorted), "-i", str(reference),
        "-lavfi", "psnr", "-f", "null", "-",
    ]
    res_psnr = subprocess.run(cmd_psnr, capture_output=True, text=True)
    psnr_avg = _parse_ffmpeg_metric(res_psnr.stderr, "average:")

    cmd_ssim = [
        "ffmpeg", "-hide_banner", "-loglevel", "info",
        "-i", str(distorted), "-i", str(reference),
        "-lavfi", "ssim", "-f", "null", "-",
    ]
    res_ssim = subprocess.run(cmd_ssim, capture_output=True, text=True)
    ssim_avg = _parse_ffmpeg_metric(res_ssim.stderr, "All:")

    return {"psnr_db": psnr_avg, "ssim": ssim_avg}


def upscale_to_match(distorted_lr: Path, reference_hr: Path, output: Path):
    """
    Re-escala `distorted_lr` ate a resolucao de `reference_hr` com Lanczos
    para medir qualidade comparavel. (Para o MVP; v0.2 usara o modelo SR.)
    """
    ref = probe_video(reference_hr)
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(distorted_lr),
        "-vf", f"scale={ref.width}:{ref.height}:flags=lanczos",
        "-c:v", "libx264", "-crf", "18",
        str(output),
    ]
    subprocess.run(cmd, check=True)


def trim_video(input_path: Path, output_path: Path, duration_sec: float) -> Path:
    """Corta os primeiros N segundos do video (copia stream, sem reencode)."""
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-ss", "0", "-i", str(input_path),
        "-t", str(duration_sec),
        "-c", "copy",
        str(output_path),
    ]
    subprocess.run(cmd, check=True)
    return output_path


def run_benchmark(
    reference: Path,
    results_dir: Path = Path("results"),
    max_duration_sec: float | None = None,
    use_gpu: bool = True,
    codec: str = "h265",
) -> list[dict]:
    """
    Compara 3 pipelines contra o video de referencia:
      A) Original (baseline)
      B) Codec moderno na mesma resolucao (H.265 por padrao)
      C) Dobra: codec em 1080p + upscale ate a resolucao original

    Parametros chave:
      max_duration_sec: corta o video antes de processar (acelera benchmark)
      use_gpu: usa NVENC por padrao (10-20x mais rapido que CPU)
      codec: 'h265' (recomendado), 'av1' ou 'h264'

    Salva relatorio JSON em results/<nome>/benchmark.json.
    """
    ensure_dir(results_dir)
    outdir = ensure_dir(results_dir / reference.stem)

    # Opcional: corta o video para acelerar o benchmark
    work_reference = reference
    if max_duration_sec:
        trimmed = outdir / f"{reference.stem}_trimmed_{int(max_duration_sec)}s.mp4"
        console.print(f"[cyan]Cortando primeiros {max_duration_sec}s para benchmark rapido...[/cyan]")
        work_reference = trim_video(reference, trimmed, max_duration_sec)

    info = probe_video(work_reference)
    console.print(
        f"[bold cyan]Referencia:[/bold cyan] {work_reference.name} "
        f"({info.resolution}, {format_size(info.size_mb)}, {info.duration_sec:.1f}s)"
    )

    results: list[dict] = []

    # A) Baseline
    results.append({
        "name": "Original (H.264)",
        "size_mb": info.size_mb,
        "resolution": info.resolution,
        "vmaf_mean": 100.0,
        "psnr_db": float("inf"),
        "ssim": 1.0,
        "notes": "Baseline",
    })

    # B) Codec moderno, mesma resolucao
    pipe_b_name = f"{codec.upper()} (mesma resolucao)"
    b_path = outdir / f"{work_reference.stem}_{codec}_same.mp4"
    console.print(f"\n[yellow]B)[/yellow] {pipe_b_name}")
    meta_b = compress_video(work_reference, b_path, codec=codec,
                            target_height=info.height, crf=28, use_gpu=use_gpu)
    metrics_b = run_vmaf(work_reference, b_path)
    metrics_b.update(run_psnr_ssim(work_reference, b_path))
    results.append({
        "name": pipe_b_name,
        "size_mb": meta_b["after"]["size_mb"],
        "resolution": meta_b["after"]["resolution"],
        **metrics_b,
        "notes": f"encode: {meta_b['encode_time_sec']:.1f}s ({'GPU' if use_gpu else 'CPU'})",
    })

    # C) Dobra
    dobra_lr = outdir / f"{work_reference.stem}_dobra_1080p.mp4"
    dobra_hr = outdir / f"{work_reference.stem}_dobra_restored.mp4"
    console.print(f"\n[yellow]C)[/yellow] Dobra ({codec.upper()} 1080p + upscale)")
    meta_c = compress_video(work_reference, dobra_lr, codec=codec,
                            target_height=1080, crf=28, use_gpu=use_gpu)
    upscale_to_match(dobra_lr, work_reference, dobra_hr)
    metrics_c = run_vmaf(work_reference, dobra_hr)
    metrics_c.update(run_psnr_ssim(work_reference, dobra_hr))
    results.append({
        "name": f"Dobra (1080p {codec.upper()} + upscale)",
        "size_mb": meta_c["after"]["size_mb"],
        "resolution": f"{meta_c['after']['resolution']} -> {info.resolution}",
        **metrics_c,
        "notes": f"encode: {meta_c['encode_time_sec']:.1f}s ({'GPU' if use_gpu else 'CPU'})",
    })

    # Salva JSON
    report_path = outdir / "benchmark.json"
    report_path.write_text(json.dumps(results, indent=2, default=str))
    console.print(f"\n[green]Relatorio salvo em[/green] {report_path}")

    _print_table(results)
    return results


def _print_table(results: list[dict]):
    tbl = Table(title="Benchmark Dobra", show_lines=True)
    tbl.add_column("Pipeline")
    tbl.add_column("Resolucao")
    tbl.add_column("Tamanho")
    tbl.add_column("VMAF", justify="right")
    tbl.add_column("SSIM", justify="right")
    tbl.add_column("PSNR (dB)", justify="right")

    for r in results:
        psnr = r.get("psnr_db", 0)
        psnr_str = "inf" if psnr == float("inf") else f"{psnr:.1f}"
        tbl.add_row(
            r["name"],
            r["resolution"],
            format_size(r["size_mb"]),
            f"{r.get('vmaf_mean', 0):.1f}",
            f"{r.get('ssim', 0):.4f}",
            psnr_str,
        )
    console.print(tbl)


@click.command()
@click.option("--original", "-r", required=True,
              type=click.Path(exists=True, path_type=Path),
              help="Video de referencia")
@click.option("--results-dir", default=Path("results"),
              type=click.Path(path_type=Path),
              help="Onde salvar o relatorio")
@click.option("--max-duration", default=None, type=float,
              help="Limita o benchmark aos primeiros N segundos (padrao: video inteiro)")
@click.option("--codec", default="h265",
              type=click.Choice(["h265", "av1", "h264"]),
              help="Codec do pipeline Dobra (padrao: h265)")
@click.option("--cpu", is_flag=True,
              help="Usa CPU em vez de NVENC (muito mais lento)")
def main(original, results_dir, max_duration, codec, cpu):
    """Roda os 3 pipelines (Original, codec direto, Dobra) e compara."""
    run_benchmark(original, results_dir,
                  max_duration_sec=max_duration,
                  use_gpu=not cpu,
                  codec=codec)


if __name__ == "__main__":
    main()
