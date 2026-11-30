# Roteiro do vídeo pitch (3 minutos)

## Objetivo

Apresentar em 3 minutos: o problema real, a solução técnica, a demo com dados reais e a visão de futuro. Trilha: **Cultura & Economia Criativa** — Hack Brasil 2026.

## Resultados reais para citar no pitch

Dos 3 clipes testados (estático, movimento médio, ação rápida), **em média**:
- **6.3× menos tamanho** que o original
- **VMAF 84.8** (padrão streaming é > 80)
- **SSIM 0.9731** (visually lossless)
- **PSNR 41.5 dB** (visually transparent)
- Quase **2× mais economia** que só trocar o codec

## Estrutura

### 0:00 – 0:20 | Problema (20s)

- Você à câmera: *"Como criador de conteúdo, meu HD vive cheio. 3 TB de brutos em 4K só do último ano. E storage em dólar — iCloud 2 TB custa R$ 50 por mês, Google One é parecido."*
- B-roll: pastas do PC lotadas, notificação "disco cheio"
- Texto na tela: **"Criador brasileiro paga storage em dólar"**

### 0:20 – 0:50 | Insight (30s)

- *"E se o vídeo pudesse ser guardado em 1080p e reconstruído por IA na hora de assistir?"*
- Mostra diagrama do pipeline (Mermaid do README)
- Narra em voz: *"Compressão inteligente de um lado, super-resolução por IA no play. 100% local, zero nuvem."*

### 0:50 – 1:55 | Demo ao vivo (65s)

**Tela 1 — UI do Dobra, aba Comprimir**
- Arrasta um vídeo 1440p de ~230 MB
- Clica "Comprimir" com H.265 e NVENC
- Resultado aparece em ~5 segundos: **35.7 MB** (6.6× menor)

**Tela 2 — UI do Dobra, aba Reproduzir**
- Seleciona o arquivo recém-comprimido
- Side-by-side: **esquerda = armazenado (1080p), direita = Dobra reconstruído**
- Zoom em uma região detalhada (rosto, textura, texto)
- Latência aparece embaixo: **"~1500 ms/frame · reconstrução IA"**

**Tela 3 — UI do Dobra, aba Benchmark**
- Mostra a tabela final com os 3 pipelines
- Destaca: **VMAF 85.4 no movimento rápido, 6.6× menos tamanho**

### 1:55 – 2:25 | Resultados em números (30s)

Mostra uma única tela com a tabela consolidada:

| Cenário | Original | Dobra | Economia | VMAF |
|---|---|---|---|---|
| Estático | 168.6 MB | 26.1 MB | 6.5× | 84.2 |
| Movimento médio | 143.6 MB | 24.7 MB | 5.8× | 84.7 |
| Ação rápida | 236.1 MB | 35.7 MB | 6.6× | 85.4 |

Texto: **"100% local. Zero dependência de nuvem. Open source. MIT license."**

### 2:25 – 2:50 | Visão de futuro (25s)

- Narra: *"Dobra é 100% edge computing. Não precisa de servidor rodando GPU — o cliente faz o upscale. Isso é o oposto do Netflix, do YouTube e do Google Fotos. Margem operacional 100%."*
- Roadmap curto: TensorRT + modelo leve → 30 fps real-time · App mobile (ANE no iPhone, NPU no Android) · Plugin Premiere / DaVinci
- Reforça: *"Modelo de negócio escalável sem queimar infraestrutura."*

### 2:50 – 3:00 | Fechamento (10s)

- Logo Dobra
- Slogan: **"Guarde dobrado. Assista aberto."**
- URL: `github.com/JoaoLemos13/dobra`
- Hack Brasil 2026 · Cultura & Economia Criativa

## Observações de gravação

- **Câmera**: Insta360 em 4K ou 1440p
- **Captura de tela**: OBS (1080p é suficiente)
- **Edição**: DaVinci Resolve gratuito
- **Export**: 1080p30 ou 1080p60 H.264 (o hackathon não exige 4K no pitch)
- **Legenda queimada em português** — melhora acessibilidade e permite que juízes acompanhem mesmo sem áudio
- **Material de demo**: o arquivo gerado pelo botão "Restaurar original" (10s em qualidade reconstruída, pronto para incorporar como B-roll)

## Mensagens-chave que precisam aparecer visualmente

1. **"6.3× menos tamanho"** — dado consolidado
2. **"VMAF 84.8 · SSIM 0.97 · PSNR 41.5 dB"** — credibilidade técnica
3. **"100% local"** — diferencial estratégico
4. **"Open source, MIT"** — adoção e transparência
5. **"Criadores brasileiros"** — foco da trilha

## O que NÃO dizer no pitch

- "Em tempo real" (não é verdade com o modelo atual, 1.5s/frame)
- "Melhor que Netflix" (narrativa fraca, foca no diferencial de arquitetura edge)
- "Imagem perfeita" (prefere "qualidade visualmente lossless, SSIM > 0.97")
- Qualquer promessa que o MVP não entrega hoje
