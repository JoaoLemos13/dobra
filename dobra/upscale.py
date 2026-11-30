"""
dobra.upscale
Super-resolution por IA via Real-ESRGAN x4 (PyTorch + CUDA).

Entrada: frame numpy BGR uint8 (H, W, 3)
Saida:   frame numpy BGR uint8 (4H, 4W, 3)
"""
from __future__ import annotations
import os
import time
from pathlib import Path
from typing import Optional

import cv2
import numpy as np
import torch
from rich.console import Console

console = Console()

_MODEL_CACHE: dict = {}


def get_upscaler(model_name: str = "RealESRGAN_x2plus", device: str = "cuda"):
    """
    Carrega o modelo SR dos pesos em ./models/. Faz cache em memoria
    para nao recarregar entre chamadas.

    Notas:
    - spandrel.ImageModelDescriptor expoe `.model` como read-only, entao
      aplicamos `.to()`, `.half()` e `.eval()` no proprio descriptor
      (ele delega internamente para o nn.Module subjacente).
    - O descriptor e callable: `model(tensor)` ja chama a inferencia.
    """
    key = f"{model_name}_{device}"
    if key in _MODEL_CACHE:
        return _MODEL_CACHE[key]

    # spandrel detecta a arquitetura pelo peso e devolve um descriptor
    from spandrel import ModelLoader

    models_dir = Path(os.getenv("DOBRA_MODELS_DIR", "./models"))
    model_path = models_dir / f"{model_name}.pth"
    if not model_path.exists():
        raise FileNotFoundError(
            f"Modelo nao encontrado: {model_path}\n"
            f"Rode: python scripts/download_models.py"
        )

    console.print(f"[cyan]Carregando[/cyan] {model_name} ({device})...")
    model = ModelLoader().load_from_file(str(model_path))
    model = model.eval().to(device)

    # FP16 na GPU (Tensor Cores). Nota: chamar model.half() no descriptor
    # falha em spandrel novo (property 'model' sem setter). A solucao e
    # mutar o nn.Module interno in-place via model.model.half() - isso NAO
    # reassigna o atributo, so chama half() no proprio modulo.
    if device == "cuda":
        try:
            model.model.half()  # in-place, retorno descartado
            console.print("[dim]  FP16 ativo (Tensor Cores)[/dim]")
        except Exception as e:
            console.print(f"[yellow]Aviso[/yellow] FP16 nao disponivel, seguindo em FP32: {e}")

    _MODEL_CACHE[key] = model
    return model


@torch.inference_mode()
def upscale_frame(frame_bgr: np.ndarray, model, device: str = "cuda") -> np.ndarray:
    """
    Aplica o modelo SR em um frame BGR. Casa o dtype do tensor com o dtype
    real do modelo (pode ser FP16 ou FP32 dependendo se half() rolou).
    Devolve frame BGR uint8 com 4x largura e altura.
    """
    # Descobre o dtype real do modelo (parametros, nao buffers)
    model_dtype = next(model.model.parameters()).dtype

    # BGR -> RGB, HWC -> CHW, uint8 -> float32 [0,1]
    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    tensor = torch.from_numpy(rgb).permute(2, 0, 1).float() / 255.0
    tensor = tensor.unsqueeze(0).to(device=device, dtype=model_dtype)

    # spandrel descriptor e callable: model(tensor) == forward
    output = model(tensor)
    output = output.clamp(0, 1).squeeze(0).permute(1, 2, 0).float().cpu().numpy()

    # [0,1] -> uint8, RGB -> BGR
    output = (output * 255.0).astype(np.uint8)
    return cv2.cvtColor(output, cv2.COLOR_RGB2BGR)


def upscale_video_offline(
    input_path: Path,
    output_path: Path,
    model_name: str = "RealESRGAN_x2plus",
    device: str = "cuda",
    max_frames: Optional[int] = None,
    max_seconds: Optional[float] = None,
    preserve_audio: bool = True,
) -> dict:
    """
    Upscale completo do video, salvando como arquivo (modo 'restaurar original').

    - Usa o fator de escala do proprio modelo (x2, x4, etc), lido de model.scale.
    - Se preserve_audio=True, faz mux com o audio original via FFmpeg depois.
    - max_seconds: processa apenas os primeiros N segundos (util para teste).
    """
    import subprocess as _sp

    model = get_upscaler(model_name, device)

    # spandrel expoe .scale no descriptor (2 para x2, 4 para x4)
    scale = int(getattr(model, "scale", 2))

    cap = cv2.VideoCapture(str(input_path))
    if not cap.isOpened():
        raise RuntimeError(f"Nao foi possivel abrir {input_path}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    # Aplica limites opcionais (o menor dos dois vence)
    if max_seconds:
        total = min(total, int(max_seconds * fps))
    if max_frames:
        total = min(total, max_frames)

    out_w, out_h = w * scale, h * scale
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")

    # Se vai ter audio, escreve video em arquivo temp primeiro e remuxa depois
    video_only_path = (
        output_path.with_name(output_path.stem + "_video_only.mp4")
        if preserve_audio else output_path
    )
    writer = cv2.VideoWriter(str(video_only_path), fourcc, fps, (out_w, out_h))

    console.print(
        f"[cyan]Upscaling {total} frames[/cyan] "
        f"({w}x{h} -> {out_w}x{out_h}, scale x{scale})"
    )

    frames_done = 0
    t0 = time.perf_counter()
    while frames_done < total:
        ok, frame = cap.read()
        if not ok:
            break
        hr = upscale_frame(frame, model, device)
        writer.write(hr)
        frames_done += 1
        if frames_done % 30 == 0:
            elapsed = time.perf_counter() - t0
            ms = (elapsed / frames_done) * 1000
            remaining_s = (total - frames_done) * (elapsed / frames_done)
            console.print(
                f"  [dim]{frames_done}/{total} frames | "
                f"{ms:.0f} ms/frame | ETA {remaining_s:.0f}s[/dim]"
            )

    cap.release()
    writer.release()

    # Mux de audio: pega audio do original e junta ao video upscalado
    if preserve_audio:
        try:
            cmd = [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(video_only_path),
                "-i", str(input_path),
                "-c:v", "copy",
                "-c:a", "aac", "-b:a", "128k",
                "-map", "0:v:0", "-map", "1:a:0?",
                "-shortest",
                str(output_path),
            ]
            _sp.run(cmd, check=True)
            # Remove o intermediate sem audio
            video_only_path.unlink(missing_ok=True)
        except _sp.CalledProcessError:
            # Se audio nao for mux-avel, mantem o arquivo so-video como output
            console.print("[yellow]Aviso[/yellow] falha no mux de audio, mantendo so-video")
            video_only_path.replace(output_path)

    elapsed = time.perf_counter() - t0
    return {
        "frames": frames_done,
        "total_time_sec": elapsed,
        "ms_per_frame": (elapsed / frames_done * 1000) if frames_done > 0 else 0,
        "output_path": str(output_path),
        "output_resolution": f"{out_w}x{out_h}",
        "scale": scale,
    }
