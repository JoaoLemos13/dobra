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
    """Roda libvmaf comparando `distorted` com `reference` (mesma resolucao)."""
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error",
        "-i", str(distorted),
        "-i", str(reference),
        "-lavfi", "libvmaf=log_fmt=json:log_path=-",
        "-f", "null", "-",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    output = result.stdout + result.stderr
    try:
        start = output.index("{")
        end = output.rindex("}") + 1
        data = json.loads(output[start:end])
        pooled = data.get("pooled_metrics", {}).get("vmaf", {})
        return {
            "vmaf_mean": pooled.get("mean", 0),
            "vmaf_min": pooled.get("min", 0),
            "vmaf_max": pooled.get("max", 0),
        }
    except (ValueError, json.JSONDecodeError):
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


def run_benchmark(reference: Path, results_dir: Path = Path("results")) -> list[dict]:
    """
    Compara 3 pipelines contra o video de referencia:
      A) Original (baseline)
      B) AV1 direto na mesma resolucao
      C) Dobra: AV1 em 1080p + upscale ate a resolucao original

    Salva relatorio JSON em results/<nome>/benchmark.json.
    """
    ensure_dir(results_dir)
    info = probe_video(reference)
    console.print(
        f"[bold cyan]Referencia:[/bold cyan] {reference.name} "
        f"({info.resolution}, {format_size(info.size_mb)})"
    )

    outdir = ensure_dir(results_dir / reference.stem)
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

    # B) AV1 mesma resolucao
    av1_same = outdir / f"{reference.stem}_av1_same.mp4"
    console.print("\n[yellow]B)[/yellow] AV1 mesma resolucao")
    meta_b = compress_video(reference, av1_same, codec="av1",
                            target_height=info.height, crf=28)
    metrics_b = run_vmaf(reference, av1_same)
    metrics_b.update(run_psnr_ssim(reference, av1_same))
    results.append({
        "name": "AV1 (mesma resolucao)",
        "size_mb": meta_b["after"]["size_mb"],
        "resolution": meta_b["after"]["resolution"],
        **metrics_b,
        "notes": f"encode: {meta_b['encode_time_sec']:.1f}s",
    })

    # C) Dobra
    dobra_lr = outdir / f"{reference.stem}_dobra_1080p.mp4"
    dobra_hr = outdir / f"{reference.stem}_dobra_restored.mp4"
    console.print("\n[yellow]C)[/yellow] Dobra (AV1 1080p + upscale)")
    meta_c = compress_video(reference, dobra_lr, codec="av1",
                            target_height=1080, crf=28)
    upscale_to_match(dobra_lr, reference, dobra_hr)
    metrics_c = run_vmaf(reference, dobra_hr)
    metrics_c.update(run_psnr_ssim(reference, dobra_hr))
    results.append({
        "name": "Dobra (1080p AV1 + upscale)",
        "size_mb": meta_c["after"]["size_mb"],
        "resolution": f"{meta_c['after']['resolution']} -> {info.resolution}",
        **metrics_c,
        "notes": f"encode: {meta_c['encode_time_sec']:.1f}s",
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
              help="Video 4K de referencia")
@click.option("--results-dir", default=Path("results"),
              type=click.Path(path_type=Path),
              help="Onde salvar o relatorio")
def main(original, results_dir):
    """Roda os 3 pipelines (Original, AV1 direto, Dobra) e compara."""
    run_benchmark(original, results_dir)


if __name__ == "__main__":
    main()
