# Metodologia de benchmarks

## Métricas

- **VMAF** (Video Multimethod Assessment Fusion) — métrica perceptual
  desenvolvida pela Netflix. Vai de 0 a 100 (alto = melhor).
  Benchmark padrão da indústria para medir qualidade pós-compressão.
- **SSIM** — similaridade estrutural, 0–1 (alto = melhor)
- **PSNR** — pico de sinal-ruído em dB (alto = melhor)
- **Tamanho** em MB (baixo = melhor)
- **Latência de upscale** em ms/frame

## Pipelines comparados

| ID | Pipeline | Codec | Resolução armazenada | Exibição |
|----|----------|-------|----------------------|----------|
| A | Original | H.264 | Resolução fonte | Nativa |
| B | AV1 direto | AV1 | Resolução fonte | Nativa |
| C | **Dobra** | AV1 | 1080p | Upscale 4K via IA |

Para comparar com justiça, re-escalamos B e C para a resolução de A
antes de medir VMAF/SSIM/PSNR. B é re-encodado só para equalizar o
container. C usa o modelo real no caminho de reprodução; a versão
offline (frame-a-frame) é gerada para o benchmark.

## Cenários de teste

1. **Estático** — fala à câmera, fundo quieto, pouco movimento global
2. **Movimento médio** — caminhada, pan de câmera, pessoas se deslocando
3. **Movimento rápido** — ação, movimento de câmera agressivo, alta entropia

Cada clipe: ~3 minutos em 4K 30fps, gravado com Insta360.

## Resultados (a preencher após execução)

### Clip 1 — Estático

| Pipeline | Tamanho | VMAF | SSIM | PSNR |
|----------|---------|------|------|------|
| Original | TBD | 100 | 1.00 | ∞ |
| AV1 direto | TBD | TBD | TBD | TBD |
| **Dobra** | TBD | TBD | TBD | TBD |

### Clip 2 — Movimento médio
_(mesma estrutura)_

### Clip 3 — Movimento rápido
_(mesma estrutura)_

## Hardware

- **GPU**: NVIDIA RTX 5060 (16 GB VRAM)
- **CPU**: Intel i5-14400KF
- **RAM**: 16 GB
- **SO**: Windows 11
- **Drivers**: CUDA 12.x
- **FFmpeg**: build gyan.dev (com libvmaf, libaom, libx265, nvenc, nvdec)

## Reprodutibilidade

```powershell
python -m dobra.benchmark --original clips_bruto/estatico.mp4
```

Gera `results/estatico/benchmark.json` com todas as métricas.
