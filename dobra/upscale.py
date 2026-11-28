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


def get_upscaler(model_name: str = "RealESRGAN_x4plus", device: str = "cuda"):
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

    # FP16 na GPU para ~2x de ganho (RTX usa Tensor Cores em half precision)
    if device == "cuda":
        try:
            model = model.half()
            console.print("[dim]  FP16 ativo (Tensor Cores)[/dim]")
        except Exception as e:
            console.print(f"[yellow]Aviso[/yellow] half() nao disponivel, seguindo em FP32: {e}")

    _MODEL_CACHE[key] = model
    return model


@torch.inference_mode()
def upscale_frame(frame_bgr: np.ndarray, model, device: str = "cuda") -> np.ndarray:
    """
    Aplica o modelo SR em um frame BGR. Usa FP16 na GPU para acelerar.
    Devolve frame BGR uint8 com 4x largura e altura.
    """
    # BGR -> RGB, HWC -> CHW, uint8 -> float32 [0,1]
    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    tensor = torch.from_numpy(rgb).permute(2, 0, 1).float() / 255.0
    tensor = tensor.unsqueeze(0).to(device)

    # Casa o dtype do tensor com o dtype do modelo (FP16 na GPU, FP32 na CPU)
    if device == "cuda":
        tensor = tensor.half()

    # spandrel descriptor e callable: model(tensor) == forward
    output = model(tensor)
    output = output.clamp(0, 1).squeeze(0).permute(1, 2, 0).float().cpu().numpy()

    # [0,1] -> uint8, RGB -> BGR
    output = (output * 255.0).astype(np.uint8)
    return cv2.cvtColor(output, cv2.COLOR_RGB2BGR)


def upscale_video_offline(
    input_path: Path,
    output_path: Path,
    model_name: str = "RealESRGAN_x4plus",
    device: str = "cuda",
    max_frames: Optional[int] = None,
) -> dict:
    """
    Upscale completo do video, salvando como arquivo (modo 'restaurar original').
    """
    model = get_upscaler(model_name, device)

    cap = cv2.VideoCapture(str(input_path))
    if not cap.isOpened():
        raise RuntimeError(f"Nao foi possivel abrir {input_path}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if max_frames:
        total = min(total, max_frames)

    out_w, out_h = w * 4, h * 4
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(output_path), fourcc, fps, (out_w, out_h))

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
            console.print(f"  [dim]{frames_done}/{total} frames | {ms:.1f} ms/frame[/dim]")

    cap.release()
    writer.release()

    elapsed = time.perf_counter() - t0
    return {
        "frames": frames_done,
        "total_time_sec": elapsed,
        "ms_per_frame": (elapsed / frames_done * 1000) if frames_done > 0 else 0,
        "output_path": str(output_path),
        "output_resolution": f"{out_w}x{out_h}",
    }
