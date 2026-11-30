# Como está organizado por dentro

A ideia central é simples — comprimir um vídeo em resolução menor, e na reprodução reconstruir a qualidade por IA. A implementação acabou em 4 módulos, mais a UI por cima.

```
compress.py   ·  encoda o vídeo em FFmpeg (AV1, H.265 ou H.264)
upscale.py    ·  carrega o modelo e aplica super-resolution por frame
player.py     ·  abre o vídeo com OpenCV e serve frames upscalados
benchmark.py  ·  compara pipelines e mede qualidade via VMAF/SSIM/PSNR
```

A UI em `app.py` costura as três abas: Comprimir, Reproduzir e Benchmark. A sidebar mostra qual GPU está ativa e qual modelo foi carregado.

## O que acontece em um ciclo completo

1. Usuário arrasta um vídeo na aba Comprimir
2. `compress_video()` chama FFmpeg com `-vf scale=-2:1080` e o encoder escolhido (`hevc_nvenc` na GPU por padrão). O arquivo vai pra `outputs/`.
3. Na aba Reproduzir, `LiveUpscalePlayer` abre o vídeo com OpenCV, decoda frame por frame, e passa cada um pro `upscale_frame()`.
4. `upscale_frame()` converte BGR→RGB, envia pra GPU em FP16, chama o Real-ESRGAN, e volta pra BGR. O Streamlit renderiza o resultado.
5. Opcionalmente, o botão de "Restaurar original" chama `upscale_video_offline` e exporta um arquivo em qualidade reconstruída com áudio preservado via mux FFmpeg.

## Decisões técnicas que vale explicar

**PyTorch com CUDA 12.8** — a RTX 5060 é Blackwell (sm_120). As wheels do PyTorch estável até CUDA 12.1 foram compiladas no máximo até sm_90 (Hopper), então rodar nelas na 5060 dá o erro clássico "no kernel image is available for execution on the device". A cu128 é a primeira que tem kernels pra Blackwell.

**spandrel** pra carregar o modelo — o pacote legado (BasicSR) tem problemas com NumPy 2.x e versões novas do PyTorch. Spandrel é mais atual e detecta a arquitetura a partir do peso. Teve uma pegadinha: o descriptor do spandrel expõe `.model` como propriedade read-only. A conversão pra FP16 tive que fazer em `model.model.half()` (in-place), senão trava com `has no setter`.

**Real-ESRGAN x2** em vez do x4 — o Dobra armazena em 1080p e quer exibir perto do 4K. Fator 2 em cada dimensão. Rodar o x4 (que amplia 4×) e depois dar downscale no display é trabalho em dobro sem benefício. Mudança trivial na prática, enorme no tempo de processamento.

**FFmpeg gyan.dev essentials** — já vem com o que preciso: `libvmaf`, `libaom`, `libx265`, `hevc_nvenc`, `av1_nvenc`, NVDEC. Zero compilação. `libsvtav1` não vem (precisei trocar pra `libaom-av1` como encoder AV1 em CPU).

**H.265 como codec padrão** — AV1 comprime melhor (~15-20%), mas o Media Player do Windows ainda tem quirks mesmo com a AV1 Video Extension instalada. H.265 abre em tudo sem drama. Pra MVP, compatibilidade > 20% extra de economia.

**`-movflags +faststart` no encode** — o Media Player espera o `moov` atom no começo do arquivo. Sem faststart, o header vai pro fim e alguns players recusam o arquivo. Esse foi um bug que passei horas debugando antes de descobrir.

**Lanczos no benchmark** (não o modelo IA) — benchmark do Dobra com IA demoraria horas por clipe. Lanczos é baseline conservadora: mede o pior cenário do Dobra. O modelo IA entrega qualidade superior ao Lanczos, demonstrada na UI.

## O que falta fazer e já sei como

- **TensorRT**: exportar o modelo pra ONNX, compilar com TensorRT. Ganho esperado de 2-5× em latência. Teria que rodar em container Linux ou WSL — no Windows nativo dá dor de cabeça.
- **Modelo mais leve**: FSRCNN ou EDSR-small no lugar do Real-ESRGAN. Qualidade um pouco pior mas pode chegar em 30fps real-time.
- **NVDEC via PyAV**: hoje o OpenCV decoda via CPU. PyAV com NVDEC mantém o frame na memória da GPU, evita o roundtrip CPU↔GPU, deve dar outro ganho.
- **Coerência temporal**: Real-ESRGAN é modelo de imagem. Em textos finos ou texturas detalhadas pode haver um pouco de cintilação entre frames. RealBasicVSR ou BasicVSR++ tratam vídeo nativamente.

## O que foi forçado a ser mais simples

- **UI em Streamlit**: não é o framework ideal pra reprodução de vídeo em tempo real, mas pra prototipar em 3 dias não tem rival. Numa v1 trocaria por Tauri ou Electron.
- **Player sem sincronização de áudio na reprodução**: o upscale IA é mais lento que o tempo real, então sincronizar áudio com os frames exibidos não faz sentido no MVP. A exibição é modo "preview técnico", o áudio aparece só no arquivo exportado.
- **Sem GPU-to-GPU pipeline**: cada frame passa CPU → GPU → CPU → UI. Com NVDEC + render direto em CUDA buffer, isso cai bastante.
