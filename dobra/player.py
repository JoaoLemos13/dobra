"""
dobra.player
Reproducao com upscale IA em tempo real.
Le um video em resolucao reduzida e cede frames 4K reconstruidos para a UI.
"""
from __future__ import annotations
import time
from pathlib import Path
from typing import Iterator, Tuple

import cv2
import numpy as np

from dobra.upscale import get_upscaler, upscale_frame


class LiveUpscalePlayer:
    """
    Iterador que produz (frame_lr, frame_hr, latencia_ms) a cada passo.
    Util para comparacao lado a lado na UI (Streamlit).
    """

    def __init__(
        self,
        video_path: Path,
        model_name: str = "RealESRGAN_x2plus",
        device: str = "cuda",
    ):
        self.video_path = Path(video_path)
        self.model = get_upscaler(model_name, device)
        self.device = device

        self._cap = cv2.VideoCapture(str(self.video_path))
        if not self._cap.isOpened():
            raise RuntimeError(f"Nao foi possivel abrir {self.video_path}")

        self.fps = self._cap.get(cv2.CAP_PROP_FPS)
        self.width = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.total_frames = int(self._cap.get(cv2.CAP_PROP_FRAME_COUNT))

        self.last_ms_per_frame = 0.0

    def frames(self, skip: int = 0) -> Iterator[Tuple[np.ndarray, np.ndarray, float]]:
        """
        Itera em (frame_low_res, frame_high_res, latencia_em_ms).

        skip=0  -> processa todo frame
        skip=N  -> le e descarta N frames, processa o proximo

        Nota: originalmente usava cv2.grab() para pular sem decodificar,
        mas isso causa 'Invalid NAL unit size' em arquivos HEVC/H.265
        porque os B-frames nao podem ser decodados isoladamente. Usar
        read() completo e mais lento, porem estavel em qualquer codec.
        """
        while True:
            # Pula frames fazendo decode completo (seguro para HEVC/H.265)
            for _ in range(skip):
                ok, _ = self._cap.read()
                if not ok:
                    return

            ok, frame = self._cap.read()
            if not ok:
                return

            t0 = time.perf_counter()
            hr = upscale_frame(frame, self.model, self.device)
            ms = (time.perf_counter() - t0) * 1000
            self.last_ms_per_frame = ms
            yield frame, hr, ms

    def close(self):
        self._cap.release()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
