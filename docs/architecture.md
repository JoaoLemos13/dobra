# Arquitetura do Dobra

## Visão geral

Dobra é composto por 4 módulos principais que compõem o pipeline:

```
compress.py   → encode 4K -> 1080p/720p via FFmpeg (AV1/H.265)
upscale.py    → super-resolution via Real-ESRGAN (PyTorch/CUDA)
player.py     → reprodução com upscale frame-a-frame
benchmark.py  → VMAF/SSIM/PSNR comparando pipelines
```

A UI (`app.py`) orquestra tudo com 3 abas: **Comprimir**, **Reproduzir**, **Benchmark**.

## Fluxo end-to-end

1. **Importação** — usuário arrasta um vídeo 4K na aba Comprimir
2. **Encode** — `compress_video()` aplica `scale → 1080p` + encoder AV1 (SVT-AV1)
3. **Armazenamento** — o arquivo resultante vai para `outputs/`
4. **Reprodução** — ao clicar em Play, o `LiveUpscalePlayer` abre o vídeo 1080p,
   aplica Real-ESRGAN x4 em cada frame e manda para a UI
5. **Benchmark** — medimos cada pipeline contra o original com `libvmaf`,
   `psnr` e `ssim` (todos via FFmpeg)

## Decisões técnicas

- **AV1 (SVT-AV1)** — melhor razão qualidade/tamanho hoje disponível open-source
- **Real-ESRGAN x4** — modelo pré-treinado de super-resolution em PyTorch puro
- **spandrel** — framework moderno para carregar pesos SR sem acoplamento ao
  BasicSR legacy (que tem problemas com NumPy 2.x e PyTorch novo)
- **NVENC / NVDEC** — encoding e decoding acelerados por GPU quando disponíveis
- **Streamlit** — UI mais rápida de prototipar para o MVP; substituível por
  Electron / Tauri na v1

## Pontos de melhoria pós-hackathon

1. **Modelo vídeo-nativo** (RealBasicVSR / BasicVSR++) para coerência temporal
   — elimina flicker em texturas (cabelo, grama, água)
2. **TensorRT** para engine otimizada — reduz latência para ~15 ms/frame
3. **NVDEC direto** no player (via PyAV) — elimina roundtrip CPU ↔ GPU
4. **Streaming assíncrono** — lookahead de 2 frames absorve spikes de latência
5. **Policy automática** — watcher de pasta que comprime arquivos antigos
   sem intervenção manual
6. **Fine-tuning** — modelo treinado especificamente em conteúdo brasileiro
   de criador (tom de pele, iluminação de academia, cenários de bairro)
