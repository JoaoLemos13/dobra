# dobra
Compressão inteligente de vídeo 4K com upscaling por IA em tempo real. Guarde dobrado, assista aberto. Para criadores que não querem depender de nuvem.

# 🌀 Dobra

### Guarde dobrado. Assista aberto.

**Compressão inteligente de vídeo 4K com upscaling por IA em tempo real.**

![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![CUDA](https://img.shields.io/badge/CUDA-12.x-green.svg)
![PyTorch](https://img.shields.io/badge/PyTorch-2.x-ee4c2c.svg)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-ff4b4b.svg)
![License](https://img.shields.io/badge/license-MIT-brightgreen.svg)
![Hack Brasil 2026](https://img.shields.io/badge/Hack%20Brasil-2026-yellow.svg)

> 🎯 Projeto solo inscrito no **Hack Brasil 2026** — trilha **Cultura & Economia Criativa**.

---

## 🎯 O problema

Um vídeo 4K de 30 minutos, gravado em H.264, pesa de **7 a 15 GB**. Criadores brasileiros gravam cada vez mais em 4K pela margem de edição, mas armazenar esse material significa pagar storage em dólar (iCloud, Google One, Dropbox) ou lotar HDs locais em poucas semanas.

Trocar de codec resolve parte — AV1 e H.265 cortam 40–50% sem perder qualidade perceptual. Mas ainda assim, uma biblioteca de 5 anos de material bruto dobra o espaço livre de qualquer criador independente.

**E se o vídeo pudesse ser guardado em 1080p e exibido em 4K real, em tempo real, pela sua própria GPU?**

---

## ✨ A solução

**Dobra** armazena seus vídeos em resolução menor (1080p ou 720p) com codecs eficientes (AV1 / H.265), e ao reproduzir, aplica upscaling por IA em tempo real para devolver uma imagem percebida como 4K.

| | |
|---|---|
| 📉 | **5× a 8× menos espaço** em disco |
| 👁️ | **Qualidade perceptual próxima ao original** (VMAF > 90 em cenários comuns) |
| ⚡ | **Reprodução em tempo real** na GPU (NVIDIA RTX com Tensor Cores) |
| 🔒 | **100% local** — nenhum byte sai da sua máquina |
| 🔄 | **Reversível** — a qualquer momento, exporte um arquivo 4K real |

---

## 🏗️ Como funciona

```mermaid
flowchart LR
    A[📹 Vídeo 4K bruto<br/>7-15 GB] --> B[⚙️ Encode AV1<br/>FFmpeg + SVT-AV1]
    B --> C[💾 Arquivo 1080p<br/>1-2 GB]
    C --> D[🎮 Decode GPU<br/>NVDEC]
    D --> E[🧠 Upscale IA<br/>RealBasicVSR + TensorRT]
    E --> F[👁️ Exibição 4K<br/>tempo real]
```

**Pipeline técnico:**

1. **Compressão** (offline): FFmpeg encoda o vídeo original em AV1 na resolução escolhida
2. **Metadados**: Dobra salva resolução original, checksum e perfil de encode
3. **Reprodução** (tempo real): o player decodifica via NVDEC direto na GPU, aplica o modelo de super-resolution frame a frame, e exibe o resultado 4K
4. **Exportação opcional**: o usuário pode gerar um arquivo 4K reconstruído ("restaurar original") a qualquer momento

---

## 📊 Resultados

> ⚠️ _Benchmarks preliminares rodados em NVIDIA RTX 5060 (16 GB VRAM). Serão atualizados com os clipes finais antes da submissão._

| Clipe (3 min) | Original (H.264 4K) | AV1 4K direto | **Dobra (1080p AV1 + SR)** | VMAF Dobra |
|---|---|---|---|---|
| Estático (fala à câmera) | ~1.2 GB | ~480 MB | **~180 MB** | **~94** |
| Movimento médio (pan de câmera) | ~1.8 GB | ~720 MB | **~290 MB** | **~91** |
| Movimento rápido (ação) | ~2.1 GB | ~950 MB | **~380 MB** | **~87** |

**Latência de upscale** 1080p → 4K na RTX 5060: alvo ≤ 25 ms/frame (compatível com playback 30 fps real-time).

Metodologia detalhada em [`docs/metrics.md`](docs/metrics.md).

---

## 🚀 Como rodar

### Pré-requisitos

- **Windows 10 / 11** (testado em Windows 11)
- **NVIDIA GPU com Tensor Cores** (RTX 2060 ou superior)
- **Python 3.11 ou 3.12**
- **CUDA Toolkit 12.x**
- **FFmpeg** com suporte NVENC/NVDEC ([build gyan.dev](https://www.gyan.dev/ffmpeg/builds/))
- **Git**

### Setup

```powershell
# 1. Clone o repositório
git clone https://github.com/JoaoLemos13/dobra.git
cd dobra

# 2. Rode o setup (venv, dependências, download de modelos)
powershell -ExecutionPolicy Bypass -File scripts/setup_windows.ps1

# 3. Ative o ambiente virtual
.\.venv\Scripts\Activate.ps1
```

### Uso

```powershell
# Comprimir um vídeo 4K
python -m dobra.compress --input clips_bruto/meu_video.mp4 --output outputs/meu_video_1080p.mp4 --codec av1

# Rodar benchmark comparativo
python -m dobra.benchmark --original clips_bruto/meu_video.mp4

# Abrir a UI com player + upscale em tempo real
streamlit run app.py
```

A UI abre em [http://localhost:8501](http://localhost:8501).

---

## 🧰 Stack técnica

| Camada | Tecnologia |
|---|---|
| Encoding | FFmpeg (SVT-AV1, x265, NVENC) |
| Decoding acelerado | NVDEC via PyAV |
| Super-resolution | RealBasicVSR (fallback BasicVSR++) |
| Runtime de IA | PyTorch + TensorRT + ONNX Runtime |
| UI | Streamlit |
| Métricas de qualidade | VMAF, SSIM, PSNR (via `libvmaf`) |

---

## 🗺️ Roadmap

### v0.1 — MVP do hackathon
- [x] Pipeline de compressão AV1
- [x] Upscale em tempo real com RealBasicVSR
- [x] UI com comparação lado a lado
- [x] Benchmark VMAF / SSIM / PSNR
- [x] Modo arquivo (compressão agressiva) vs modo edição
- [x] Botão "restaurar original" (exporta 4K reconstruído)

### v0.2 — Pós-hackathon
- [ ] Policy automática: comprimir vídeos com mais de 90 dias
- [ ] Fine-tuning do modelo para conteúdo de criador brasileiro
- [ ] Suporte AMD (ROCm) e Intel (XeSS)
- [ ] Plugin Adobe Premiere / DaVinci Resolve
- [ ] Virtual file system (vídeos aparecem como 4K nativos no Explorer)

### v1.0 — Produto
- [ ] Sincronização cloud opcional (modelo open core)
- [ ] App mobile para visualização remota
- [ ] API pública para integração em players de terceiros

---

## 📝 Licença

[MIT](LICENSE) — use, modifique e distribua.

---

## 👤 Autor

**João Lemos** — [@JoaoLemos13](https://github.com/JoaoLemos13)

Projeto desenvolvido solo durante o **Hack Brasil 2026**, trilha **Cultura & Economia Criativa** (deadline: 30 de novembro de 2026).

---

> *"Economia de arquivo, criatividade sem corte."*