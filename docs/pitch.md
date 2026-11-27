# Roteiro do vídeo pitch (3 minutos)

## Objetivo

Entregar em 3 minutos: problema, solução, demo, números e visão.
Trilha: **Cultura & Economia Criativa** — Hack Brasil 2026.

## Estrutura

### 0:00 – 0:20 | Problema (20s)
- Câmera no criador falando: *"Minha pasta de brutos 4K tem 3 terabytes.
  iCloud 2TB custa R$ 50 por mês. O HD está sempre cheio."*
- B-roll: pastas do PC lotadas, notificação "disco cheio"
- Texto na tela: **"O criador brasileiro paga storage em dólar"**

### 0:20 – 0:45 | Insight (25s)
- *"E se o vídeo pudesse ser guardado em 1080p e exibido em 4K real,
  em tempo real, pela própria GPU?"*
- Mostra diagrama do pipeline (o Mermaid do README)

### 0:45 – 1:50 | Demo ao vivo (65s)
- Tela 1: arrasta um 4K de 1.8 GB → botão **Comprimir**
- Resultado: arquivo de ~290 MB (6× menor)
- Tela 2: aba Reproduzir, clica **Play**
- Comparação lado a lado: armazenado (1080p) × Dobra 4K reconstruído
- Zoom em uma região detalhada mostrando a diferença
- Legenda em tempo real: *"22 ms/frame | 45 fps | RTX 5060"*

### 1:50 – 2:20 | Números (30s)
- Mostra tabela do benchmark:
  - 3 clipes de 3 min cada
  - 3 pipelines: Original, AV1 direto, Dobra
  - VMAF > 90 em 2 de 3 casos
  - Economia média de 5–8× contra original
- Texto: **"100% local. Zero dependência de nuvem. GPU faz o trabalho."**

### 2:20 – 2:50 | Visão (30s)
- Trilha: Cultura & Economia Criativa
- Público: criadores independentes brasileiros
- Diferencial: open source, roda offline, respeita o original
  (botão "restaurar" exporta 4K real quando quiser)
- Roadmap: plugin Premiere / DaVinci, policy automática, modelo fine-tunado

### 2:50 – 3:00 | Fechamento (10s)
- Logo Dobra
- Slogan: **"Guarde dobrado. Assista aberto."**
- URL: `github.com/JoaoLemos13/dobra`
- Hack Brasil 2026

## Observações para gravação

- Gravar com a Insta360 em 4K
- Captura de tela via OBS (1080p basta)
- Edição sugerida: DaVinci Resolve (gratuito)
- Export: 1080p30 ou 1080p60 H.264 (o hackathon não exige 4K no pitch)
- Legenda queimada em português — ajuda juízes a seguirem mesmo sem áudio
