# Dobra

**Guarde dobrado. Assista aberto.**

🌐 **Site do projeto**: [dobra-landing.onrender.com](https://dobra-landing.onrender.com)

Compressão de vídeo com reconstrução por IA na hora da reprodução. Você armazena em 1080p, assiste em qualidade perto do original. A ideia é mais ou menos essa.

Projeto solo que inscrevi no **Hack Brasil 2026** (trilha Cultura & Economia Criativa). Ainda em MVP — tem umas asperezas que marquei no roadmap.

---

## O que me fez começar

Gravar bruto em 4K virou padrão pra quem edita vídeo. O problema é depois: HD de 2TB cheio em poucos meses, assinatura de nuvem em dólar, backup fora. Eu mesmo tenho essa dor com o canal.

Trocar o codec resolve parte. Um 4K H.264 de 10GB em H.265 vira ~4-5GB. Ajuda, mas não é a economia que eu queria.

Então pensei: e se eu guardasse em 1080p mesmo, e na hora de assistir, um modelo de super-resolução reconstruísse a qualidade? Os pesos do Real-ESRGAN estão aí, open source. A RTX em casa dá conta. Cheguei a esse pipeline e virou o Dobra.

---

## Resultados que medi

Testei com três clipes (QHD 1440p, 30s cada): um estático, um com movimento médio e um com ação rápida. Métricas padrão da indústria.

| Cenário | Original | Dobra | Economia | VMAF | SSIM | PSNR |
|---|---|---|---|---|---|---|
| Estático | 168.6 MB | **26.1 MB** | 6.5× | 84.2 | 0.975 | 42.2 dB |
| Movimento médio | 143.6 MB | **24.7 MB** | 5.8× | 84.7 | 0.979 | 42.5 dB |
| Ação rápida | 236.1 MB | **35.7 MB** | 6.6× | 85.4 | 0.965 | 39.9 dB |

Média: **6.3× menos tamanho** com VMAF 84.8, SSIM 0.973, PSNR 41.5 dB. Pra referência rápida: SSIM acima de 0.95 e PSNR acima de 40 dB são o patamar que a BT.500 chama de "visually transparent". Dobra bate nos três.

Detalhes em [`docs/metrics.md`](docs/metrics.md).

---

## Como funciona

```mermaid
flowchart LR
    A[Vídeo bruto<br/>~1.5 GB] --> B[FFmpeg + NVENC<br/>H.265 em 1080p]
    B --> C[Arquivo dobrado<br/>~250 MB]
    C --> D[OpenCV + NVDEC<br/>decode GPU]
    D --> E[Real-ESRGAN x2<br/>PyTorch FP16]
    E --> F[Exibição reconstruída<br/>na UI]
```

1. Você arrasta o vídeo na UI
2. Ele é encodado em H.265 numa resolução menor (1080p por padrão)
3. Na hora de assistir, cada frame passa pelo Real-ESRGAN rodando na GPU
4. O resultado aparece em comparação lado-a-lado com o armazenado

Quando quiser um arquivo "normal" em alta resolução pra compartilhar, o botão de restaurar faz o export com áudio preservado.

---

## Stack

- **Python 3.12** + PyTorch 2.5 com CUDA 12.8 (precisei dessa versão pra rodar na RTX 5060 que é Blackwell — a 12.1 não tem kernel pra sm_120)
- **FFmpeg** (gyan.dev essentials) — tem NVENC, NVDEC, libvmaf e os encoders que preciso
- **Real-ESRGAN x2** carregado via [spandrel](https://github.com/chaiNNer-org/spandrel)
- **Streamlit** pra UI — não é meu framework favorito, mas pra MVP em 3 dias é imbatível
- **OpenCV** pro loop de frames e cvtColor BGR↔RGB

---

## Rodar localmente

Pré-requisitos: Windows 10/11, GPU NVIDIA com Tensor Cores (RTX 2060+), CUDA Toolkit 12.8, Python 3.12, FFmpeg no PATH, Git.

```powershell
git clone https://github.com/JoaoLemos13/dobra.git
cd dobra

# O script valida CUDA, cria venv, instala tudo, baixa o modelo
powershell -ExecutionPolicy Bypass -File scripts/setup_windows.ps1

# Se o setup passou:
.\.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
streamlit run app.py --server.maxUploadSize 5000
```

Abre em http://localhost:8501.

Se der erro no setup, provavelmente é driver NVIDIA antigo (precisa ≥ 555 para CUDA 12.8). A mensagem do validador costuma dizer exatamente o que falta.

---

## Linha de comando também funciona

Pra quem prefere terminal:

```powershell
# Comprimir
python -m dobra.compress --input entrada.mp4 --output saida_1080p.mp4 --codec h265 --gpu

# Rodar benchmark (processa só 30s pra ser rápido)
python -m dobra.benchmark -r "clips_bruto/meu_video.mp4" --max-duration 30
```

---

## O que ainda não está bom

Sendo direto sobre as limitações do MVP:

- **Upscale não é tempo real ainda.** Real-ESRGAN x2 na RTX 5060 roda em ~1.5s/frame. Serve pra preview e validar qualidade, não pra consumo contínuo. O caminho pra resolver é TensorRT + modelo mais leve (FSRCNN, EDSR-small). Fica pra v0.2.
- **Benchmark usa Lanczos** como baseline do upscale, não o modelo IA. Roda em segundos; se fosse IA, demoraria horas por clipe. A qualidade real é maior do que o benchmark indica.
- **Material em 1440p (QHD)**, não 4K puro. A Insta360 estava num modo QHD.
- **Só Windows + NVIDIA** testado. Linux provavelmente funciona com ajustes no setup; Mac e Android ficam pro roadmap.

---

## Roadmap

**v0.2 — fechar o tempo real**
- Trocar Real-ESRGAN por FSRCNN ou EDSR-small (meta: 30fps a 1080p)
- Exportar o modelo pra ONNX e rodar via TensorRT (ganho de 2-5x)
- NVDEC direto no player via PyAV (sem roundtrip CPU↔GPU)

**v0.3 — automação pro criador**
- Policy: comprimir vídeos com mais de X dias
- Plugin Premiere / DaVinci

**v1.0 — produto**
- App Mac com Apple Neural Engine
- Sync em nuvem opcional (o comprimido vai pra nuvem, o upscale continua local)

---

## Decisões que valem explicar

**Por que H.265 e não AV1 como padrão?** AV1 comprime melhor (~15-20%), mas o Media Player do Windows ainda tem quirks com AV1 mesmo com extensão instalada. H.265 abre em tudo sem drama — iOS nativo, macOS nativo, Android nativo, Windows via extensão gratuita de fábrica. Pra pitch e adoção, universalidade ganha de 15% de compressão. AV1 continua como opção no dropdown.

**Por que edge computing e não servidor?** Um usuário assistindo com upscale no servidor = 1 slot de GPU alocado. Pra 1000 usuários simultâneos, 1000 GPUs. Netflix não faz isso, nem o YouTube — eles pré-geram qualidades. Dobra faz no cliente: margem operacional ~100%, escala infinita.

**Por que Real-ESRGAN x2 e não x4?** Gastar poder de GPU gerando 8K pra depois o browser renderizar em 4K é desperdício. O x2 no 1080p já dá o 4K real, bem mais rápido.

---

## Licença e crédito

MIT. Faça o que quiser com o código.

**João Lemos** — [@JoaoLemos13](https://github.com/JoaoLemos13)

Hack Brasil 2026 · Cultura & Economia Criativa · Deadline 30/11/2026
