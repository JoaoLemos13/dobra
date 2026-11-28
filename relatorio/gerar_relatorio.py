"""
Dobra - gerar_relatorio.py
Gera um PDF explicativo e didatico do projeto Dobra.
Inclui: visao geral, arquitetura, libs, modulos com funcoes e parametros,
e glossario de termos de Deep Learning e processamento de video.

Uso:
    python relatorio/gerar_relatorio.py

Gera: relatorio/Dobra_Documentacao_Tecnica.pdf
"""
from pathlib import Path
from datetime import date

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.lib.colors import HexColor, black, grey, white
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
    KeepTogether,
)

# ============================================================================
# ESTILOS
# ============================================================================

ORANGE = HexColor("#FF6B35")
DARK = HexColor("#1F2937")
LIGHT_GREY = HexColor("#F3F4F6")
MID_GREY = HexColor("#9CA3AF")

styles = getSampleStyleSheet()

title_style = ParagraphStyle(
    "Title", parent=styles["Title"],
    fontSize=42, textColor=DARK, spaceAfter=10, alignment=TA_CENTER,
)
subtitle_style = ParagraphStyle(
    "Subtitle", parent=styles["Normal"],
    fontSize=16, textColor=ORANGE, spaceAfter=20, alignment=TA_CENTER,
    fontName="Helvetica-Oblique",
)
meta_style = ParagraphStyle(
    "Meta", parent=styles["Normal"],
    fontSize=10, textColor=MID_GREY, alignment=TA_CENTER, spaceAfter=4,
)
h1 = ParagraphStyle(
    "H1", parent=styles["Heading1"],
    fontSize=22, textColor=ORANGE, spaceBefore=20, spaceAfter=12,
)
h2 = ParagraphStyle(
    "H2", parent=styles["Heading2"],
    fontSize=16, textColor=DARK, spaceBefore=14, spaceAfter=8,
)
h3 = ParagraphStyle(
    "H3", parent=styles["Heading3"],
    fontSize=13, textColor=DARK, spaceBefore=10, spaceAfter=6,
    fontName="Helvetica-Bold",
)
body = ParagraphStyle(
    "Body", parent=styles["Normal"],
    fontSize=11, textColor=black, alignment=TA_JUSTIFY, spaceAfter=8, leading=15,
)
code_style = ParagraphStyle(
    "Code", parent=styles["Code"],
    fontSize=9, textColor=DARK, backColor=LIGHT_GREY,
    borderPadding=6, borderWidth=0, leading=12, spaceAfter=8,
    fontName="Courier",
)
bullet_style = ParagraphStyle(
    "Bullet", parent=body,
    leftIndent=16, bulletIndent=0, spaceAfter=4,
)


# ============================================================================
# HELPERS
# ============================================================================

def p(text, style=body):
    return Paragraph(text, style)


def code(text):
    """Bloco de codigo monoespacado."""
    text = text.replace("<", "&lt;").replace(">", "&gt;")
    # Troca quebras de linha por <br/> pra ReportLab
    text = text.replace("\n", "<br/>")
    # Tabs viram espacos duros
    text = text.replace("    ", "&nbsp;&nbsp;&nbsp;&nbsp;")
    return Paragraph(text, code_style)


def bullet_list(items):
    return [Paragraph(f"&bull; {it}", bullet_style) for it in items]


def info_table(rows, col_widths=None):
    """Tabela de 2 colunas tipo rotulo | valor."""
    tbl = Table(rows, colWidths=col_widths or [5 * cm, 11 * cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ORANGE),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("GRID", (0, 0), (-1, -1), 0.3, MID_GREY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, LIGHT_GREY]),
    ]))
    return tbl


def func_block(name, signature, description, params=None, returns=None):
    """Caixa descrevendo uma funcao: assinatura, descricao, parametros, retorno."""
    rows = [
        [p(f"<b>{name}</b>", body)],
        [code(signature)],
        [p(description, body)],
    ]
    if params:
        rows.append([p("<b>Parametros:</b>", body)])
        for name_, desc in params:
            rows.append([p(f"&bull; <font name='Courier'>{name_}</font> — {desc}", bullet_style)])
    if returns:
        rows.append([p(f"<b>Retorna:</b> {returns}", body)])

    tbl = Table(rows, colWidths=[16 * cm])
    tbl.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.5, ORANGE),
        ("BACKGROUND", (0, 0), (0, 0), LIGHT_GREY),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return KeepTogether([tbl, Spacer(1, 8)])


# ============================================================================
# CONTEUDO DO RELATORIO
# ============================================================================

def build_story():
    story = []

    # ---------- CAPA ----------
    story.append(Spacer(1, 4 * cm))
    story.append(p("🌀 Dobra", title_style))
    story.append(p("Guarde dobrado. Assista aberto.", subtitle_style))
    story.append(Spacer(1, 1 * cm))
    story.append(p(
        "Documentacao tecnica do MVP — compressao inteligente de video 4K "
        "com upscaling por IA em tempo real.", body
    ))
    story.append(Spacer(1, 4 * cm))
    story.append(p("Hack Brasil 2026 — Trilha Cultura & Economia Criativa", meta_style))
    story.append(p("Autor: Joao Lemos (@JoaoLemos13)", meta_style))
    story.append(p(f"Gerado em {date.today().isoformat()}", meta_style))
    story.append(PageBreak())

    # ---------- 1. VISAO GERAL ----------
    story.append(p("1. Visao geral do projeto", h1))

    story.append(p(
        "Dobra e um sistema que armazena videos em resolucao menor (1080p ou 720p) "
        "usando codecs eficientes (H.265 ou AV1) e, na hora da reproducao, aplica "
        "super-resolution por IA em tempo real para devolver uma imagem em qualidade "
        "percebida como 4K. O objetivo e reduzir drasticamente o espaco em disco "
        "ocupado por brutos de criadores de conteudo brasileiros, mantendo a "
        "qualidade visual.", body
    ))

    story.append(p("O problema que resolve", h3))
    story.append(p(
        "Um video 4K de 30 minutos gravado em H.264 pesa de 7 a 15 GB. Criadores "
        "acumulam terabytes de material bruto e pagam storage em dolar (iCloud, "
        "Google One, Dropbox). Trocar de codec ajuda, mas nao e suficiente. "
        "Dobra entrega 5x a 16x de economia aplicando duas tecnicas combinadas: "
        "encode em resolucao menor com codec moderno, e reconstrucao via IA no play.",
        body
    ))

    story.append(p("Fluxo de alto nivel", h3))
    story.append(p(
        "O fluxo tem quatro etapas: (1) o usuario arrasta o video 4K na UI, "
        "(2) o compress.py roda FFmpeg para reduzir resolucao e trocar codec "
        "salvando em outputs/, (3) o player.py abre o video reduzido e o "
        "upscale.py aplica Real-ESRGAN frame a frame na GPU, (4) a UI mostra "
        "a reproducao 4K em tempo real. Opcionalmente, o benchmark.py roda "
        "medicoes de qualidade (VMAF, SSIM, PSNR) comparando pipelines.",
        body
    ))

    story.append(PageBreak())

    # ---------- 2. STACK TECNICA ----------
    story.append(p("2. Stack tecnica e dependencias", h1))

    story.append(p(
        "O projeto roda em Python 3.12 sobre Windows 11 com NVIDIA RTX 5060 "
        "(arquitetura Blackwell, 16 GB de VRAM). As libs principais:", body
    ))

    tech_rows = [
        ["Camada", "Ferramenta"],
        ["Linguagem", "Python 3.12"],
        ["Deep Learning", "PyTorch 2.5+ com CUDA 12.8 (suporte a Blackwell)"],
        ["Carregamento de modelos SR", "spandrel (carrega pesos .pth de varias arquiteturas)"],
        ["Super-resolution", "Real-ESRGAN x4plus (modelo pre-treinado)"],
        ["Codificacao e decodificacao", "FFmpeg (libaom-av1, libx265, hevc_nvenc, av1_nvenc)"],
        ["Decodificacao hardware", "NVDEC (via OpenCV / FFmpeg)"],
        ["Processamento de imagem", "OpenCV (cv2) e NumPy"],
        ["Interface de usuario", "Streamlit"],
        ["Metricas de qualidade", "libvmaf, FFmpeg filters psnr e ssim"],
        ["CLI dos modulos", "click"],
        ["Logging no terminal", "rich"],
        ["Variaveis de ambiente", "python-dotenv"],
        ["Verificacao de integridade", "hashlib (SHA256) para checar modelos baixados"],
    ]
    story.append(info_table(tech_rows))
    story.append(Spacer(1, 10))

    story.append(p("Por que cada escolha", h3))
    story.append(p(
        "PyTorch com CUDA 12.8: a RTX 5060 e Blackwell (sm_120). Versoes anteriores do "
        "PyTorch (CUDA 12.1) nao tem kernels para essa arquitetura, por isso usamos a 12.8. "
        "FFmpeg gyan.dev essentials: vem com libaom-av1, libx265, hevc_nvenc, libvmaf e NVENC/NVDEC. "
        "spandrel: substituto moderno de BasicSR, carrega qualquer arquitetura SR em PyTorch puro. "
        "Streamlit: menor fricao para UI drag-and-drop com previews em tempo real.", body
    ))

    story.append(PageBreak())

    # ---------- 3. ESTRUTURA DE ARQUIVOS ----------
    story.append(p("3. Estrutura de arquivos", h1))

    tree = """dobra/
  README.md                     - visao geral publica (GitHub)
  LICENSE                       - MIT
  requirements.txt              - dependencias Python
  .env.example                  - template de configuracao
  app.py                        - UI Streamlit (ponto de entrada)
  dobra/                        - pacote Python principal
    __init__.py
    utils.py                    - helpers de FFmpeg, IO e logging
    compress.py                 - encode de video (AV1/H.265/H.264)
    upscale.py                  - super-resolution por frame
    player.py                   - player com upscale em tempo real
    benchmark.py                - VMAF/SSIM/PSNR comparando pipelines
  scripts/                      - automacao
    setup_windows.ps1           - instala CUDA, PyTorch, deps
    download_models.py          - baixa pesos SR com verificacao SHA256
    validate_cuda.py            - testa CUDA + Tensor Cores
  models/                       - pesos SR (gitignored)
  clips_bruto/                  - videos 4K brutos (gitignored)
  outputs/                      - videos comprimidos (gitignored)
  results/                      - relatorios de benchmark
  docs/                         - documentacao do projeto
    architecture.md
    pitch.md
    metrics.md
  relatorio/                    - este PDF e o script que o gera"""

    story.append(code(tree))

    story.append(PageBreak())

    # ---------- 4. MODULOS ----------
    story.append(p("4. Modulos detalhados", h1))

    # ---- utils.py ----
    story.append(p("4.1 dobra/utils.py", h2))
    story.append(p(
        "Helpers compartilhados pelos outros modulos. Faz probe de video via FFmpeg, "
        "garante existencia de pastas, le variaveis de ambiente e fornece um Timer "
        "para cronometrar operacoes.", body
    ))

    story.append(func_block(
        "probe_video",
        "def probe_video(path: Path) -> VideoInfo",
        "Roda ffprobe no arquivo de video e retorna um VideoInfo tipado com "
        "largura, altura, duracao, fps, codec, bitrate e tamanho em MB.",
        params=[
            ("path", "caminho do arquivo .mp4/.mov/.mkv a inspecionar"),
        ],
        returns="VideoInfo (dataclass com os metadados)",
    ))

    story.append(func_block(
        "ensure_dir",
        "def ensure_dir(p: Path) -> Path",
        "Cria o diretorio se nao existir. Util antes de escrever arquivos "
        "em caminhos aninhados.",
        params=[("p", "caminho da pasta a garantir")],
        returns="o mesmo Path passado (encadeavel)",
    ))

    story.append(func_block(
        "Timer",
        "with Timer('label') as t: ...",
        "Context manager que cronometra um bloco de codigo. Apos sair do with, "
        "o atributo t.elapsed guarda o tempo em segundos.",
        params=[("label", "rotulo opcional para logs")],
        returns="o proprio Timer; use t.elapsed depois",
    ))

    story.append(func_block(
        "format_size",
        "def format_size(mb: float) -> str",
        "Formata um tamanho em MB como '480 MB' ou '1.20 GB' para a UI.",
        params=[("mb", "tamanho em megabytes")],
        returns="string legivel",
    ))

    story.append(PageBreak())

    # ---- compress.py ----
    story.append(p("4.2 dobra/compress.py", h2))
    story.append(p(
        "Encoda um video reduzindo resolucao e trocando o codec. Suporta AV1, "
        "H.265 e H.264, cada um com encoder CPU e encoder GPU (NVENC). "
        "Detecta dinamicamente quais encoders estao disponiveis no FFmpeg "
        "e escolhe o adequado. Forca flags de compatibilidade (faststart, "
        "yuv420p) para funcionar em Media Player do Windows.", body
    ))

    story.append(func_block(
        "compress_video",
        "def compress_video(input_path, output_path, codec='av1',\n"
        "                   target_height=1080, crf=28, preset='medium',\n"
        "                   use_gpu=False) -> dict",
        "Funcao central: roda FFmpeg para gerar o video comprimido na "
        "resolucao pedida. Retorna metadados do antes e depois.",
        params=[
            ("input_path", "Path do video original"),
            ("output_path", "Path onde salvar o resultado"),
            ("codec", "'av1', 'h265' ou 'h264'"),
            ("target_height", "altura alvo em pixels (ex.: 1080)"),
            ("crf", "fator de qualidade: menor = melhor, 18 a 32"),
            ("preset", "velocidade do encoder: fast, medium, slow"),
            ("use_gpu", "True usa NVENC (mais rapido); False usa CPU"),
        ],
        returns="dict com 'before', 'after', 'ratio', 'encode_time_sec'",
    ))

    story.append(func_block(
        "_detect_available_encoders",
        "def _detect_available_encoders() -> set[str]",
        "Chama 'ffmpeg -encoders' uma unica vez, parseia a saida e devolve "
        "o conjunto de nomes de encoders disponiveis. Cache em memoria.",
        returns="set de strings (ex.: {'libaom-av1', 'hevc_nvenc', ...})",
    ))

    story.append(func_block(
        "_pick_encoder",
        "def _pick_encoder(codec: str, prefer_gpu: bool) -> tuple[str, str]",
        "Decide qual encoder usar para um codec pedido, respeitando a "
        "preferencia GPU/CPU e caindo em alternativas se o preferido faltar.",
        params=[
            ("codec", "'av1', 'h265' ou 'h264'"),
            ("prefer_gpu", "True para priorizar NVENC"),
        ],
        returns="tupla (nome_do_encoder, 'gpu' ou 'cpu')",
    ))

    story.append(PageBreak())

    # ---- upscale.py ----
    story.append(p("4.3 dobra/upscale.py", h2))
    story.append(p(
        "Faz o trabalho pesado: aplica Real-ESRGAN x4 (super-resolution) frame "
        "a frame. Carrega o modelo uma unica vez por sessao e o mantem em cache "
        "de memoria. Usa FP16 nos Tensor Cores da RTX para dobrar a velocidade "
        "de inferencia.", body
    ))

    story.append(func_block(
        "get_upscaler",
        "def get_upscaler(model_name='RealESRGAN_x4plus',\n"
        "                device='cuda') -> ImageModelDescriptor",
        "Carrega o modelo SR da pasta models/, coloca em modo de avaliacao, "
        "move para a GPU e tenta converter para FP16. Cacheia na variavel "
        "global _MODEL_CACHE.",
        params=[
            ("model_name", "arquivo .pth em models/ sem extensao"),
            ("device", "'cuda' ou 'cpu'"),
        ],
        returns="descriptor spandrel do modelo (callable)",
    ))

    story.append(func_block(
        "upscale_frame",
        "@torch.inference_mode()\n"
        "def upscale_frame(frame_bgr, model, device='cuda') -> np.ndarray",
        "Recebe um frame BGR do OpenCV, converte para tensor PyTorch, roda "
        "inferencia na GPU e devolve o frame com 4x largura e altura. "
        "Casa dinamicamente o dtype do tensor com o dtype do modelo.",
        params=[
            ("frame_bgr", "numpy array uint8 (H, W, 3) em BGR"),
            ("model", "descriptor retornado por get_upscaler"),
            ("device", "'cuda' ou 'cpu'"),
        ],
        returns="numpy array uint8 (4H, 4W, 3) em BGR",
    ))

    story.append(func_block(
        "upscale_video_offline",
        "def upscale_video_offline(input_path, output_path,\n"
        "                         model_name, device, max_frames=None) -> dict",
        "Escaneia o video inteiro e salva o resultado em disco. Usado pelo "
        "botao 'restaurar original' da UI, que exporta o 4K reconstruido "
        "como arquivo convencional.",
        params=[
            ("input_path", "Path do video baixa-resolucao"),
            ("output_path", "Path do arquivo 4K a gerar"),
            ("model_name, device", "mesmos de get_upscaler"),
            ("max_frames", "limita frames (para testes)"),
        ],
        returns="dict com estatisticas (frames, ms/frame, output_path)",
    ))

    story.append(PageBreak())

    # ---- player.py ----
    story.append(p("4.4 dobra/player.py", h2))
    story.append(p(
        "Classe LiveUpscalePlayer: abre um video com OpenCV e expoe frames() "
        "como um iterador. Cada iteracao decoda um frame, aplica upscale "
        "e cede uma tupla (baixa_resolucao, alta_resolucao, latencia_ms). "
        "Essa e a camada consumida pela UI do Streamlit.", body
    ))

    story.append(func_block(
        "LiveUpscalePlayer.__init__",
        "def __init__(self, video_path, model_name='RealESRGAN_x4plus',\n"
        "             device='cuda')",
        "Abre o video e carrega o modelo. Captura fps, resolucao e numero "
        "total de frames.",
        params=[
            ("video_path", "arquivo de video a reproduzir"),
            ("model_name", "modelo SR a usar"),
            ("device", "'cuda' ou 'cpu'"),
        ],
    ))

    story.append(func_block(
        "LiveUpscalePlayer.frames",
        "def frames(self) -> Iterator[tuple[ndarray, ndarray, float]]",
        "Generator que cede um frame por iteracao. Cada iteracao decoda, "
        "roda upscale e mede a latencia. Para quando o video acaba.",
        returns="iterador de (lr_bgr, hr_bgr, ms)",
    ))

    story.append(PageBreak())

    # ---- benchmark.py ----
    story.append(p("4.5 dobra/benchmark.py", h2))
    story.append(p(
        "Roda 3 pipelines em um video de referencia e compara qualidade: "
        "Original (baseline), AV1 na resolucao original, Dobra (1080p + "
        "upscale). Metricas de qualidade via FFmpeg + libvmaf.", body
    ))

    story.append(func_block(
        "run_benchmark",
        "def run_benchmark(reference, results_dir=Path('results')) -> list[dict]",
        "Orquestra os 3 pipelines, roda VMAF/SSIM/PSNR em cada um, salva "
        "JSON de resultados e imprime uma tabela colorida no terminal.",
        params=[
            ("reference", "video 4K de referencia em clips_bruto/"),
            ("results_dir", "pasta onde salvar o JSON do relatorio"),
        ],
        returns="lista de dicts, um por pipeline, com todas as metricas",
    ))

    story.append(func_block(
        "run_vmaf",
        "def run_vmaf(reference, distorted) -> dict",
        "Chama FFmpeg com o filtro libvmaf para medir qualidade perceptual.",
        params=[
            ("reference", "video original"),
            ("distorted", "video a avaliar"),
        ],
        returns="dict com vmaf_mean, vmaf_min, vmaf_max",
    ))

    story.append(func_block(
        "run_psnr_ssim",
        "def run_psnr_ssim(reference, distorted) -> dict",
        "Chama FFmpeg com filtros psnr e ssim e parseia a saida.",
        returns="dict com psnr_db e ssim",
    ))

    story.append(PageBreak())

    # ---- app.py ----
    story.append(p("4.6 app.py (UI Streamlit)", h2))
    story.append(p(
        "Interface do usuario com 3 abas: Comprimir, Reproduzir (upscale IA), "
        "Benchmark. Importante: sanitiza o nome de arquivos vindos de upload "
        "via _safe_filename, previne path traversal e valida extensoes.",
        body
    ))

    story.append(func_block(
        "_safe_filename",
        "def _safe_filename(raw_name, fallback='upload.mp4') -> str",
        "Pega apenas o basename do upload, troca caracteres suspeitos por _ "
        "e valida a extensao contra uma whitelist. Protege contra nomes "
        "maliciosos tipo '../../etc/passwd.mp4'.",
        params=[
            ("raw_name", "nome bruto que veio do file_uploader"),
            ("fallback", "nome seguro caso o resultado seja invalido"),
        ],
        returns="nome de arquivo seguro",
    ))

    story.append(func_block(
        "_display_path",
        "def _display_path(p, base) -> str",
        "Normaliza paths (resolve) antes de calcular caminho relativo ao "
        "diretorio base. Evita ValueError quando um path e absoluto e o "
        "outro e relativo.",
        params=[
            ("p", "Path a exibir"),
            ("base", "Path do diretorio de referencia"),
        ],
        returns="string com caminho relativo (ou absoluto se falhar)",
    ))

    story.append(PageBreak())

    # ---- scripts ----
    story.append(p("4.7 scripts auxiliares", h2))

    story.append(p("scripts/setup_windows.ps1", h3))
    story.append(p(
        "Script PowerShell que automatiza o setup em 7 etapas: valida "
        "pre-requisitos (Python, FFmpeg, driver NVIDIA), cria venv, atualiza "
        "pip, instala PyTorch com CUDA 12.8, instala requirements, baixa "
        "modelos e valida CUDA. Usado uma unica vez por maquina.", body
    ))

    story.append(p("scripts/download_models.py", h3))
    story.append(p(
        "Baixa os pesos SR com verificacao SHA256. Se o hash nao bate, "
        "deleta o arquivo e aborta. Impede carregamento de pickle malicioso.", body
    ))

    story.append(p("scripts/validate_cuda.py", h3))
    story.append(p(
        "Testa a instalacao: imprime versao do PyTorch, CUDA disponivel, "
        "GPU detectada, compute capability e roda uma inferencia simples "
        "em tensor 1080p para garantir que os kernels estao compilados "
        "para a arquitetura da GPU.", body
    ))

    story.append(PageBreak())

    # ---------- 5. SEGURANCA ----------
    story.append(p("5. Praticas de seguranca aplicadas", h1))

    story.append(p(
        "A cada entrega de codigo, uma varredura e feita cobrindo 6 superficies "
        "comuns de risco. As mitigacoes ativas no MVP sao:", body
    ))

    sec_items = [
        "Secrets: .env no .gitignore, .env.example apenas com placeholders. "
        "Nenhum token hardcoded no codigo.",
        "Injecao de comando: todos os subprocess.run usam lista de argumentos, "
        "nunca shell=True. Inputs do usuario nao sao concatenados em strings "
        "de comando.",
        "Path traversal: nomes de arquivo vindos de upload passam por "
        "_safe_filename com whitelist de caracteres e de extensoes.",
        "Pickle malicioso: pesos .pth sao carregados pelo torch.load, que "
        "deserializa pickle. Mitigacao: verificacao SHA256 em download_models.py "
        "e download apenas de URLs oficiais declaradas no codigo.",
        "Telemetria oculta: nenhuma chamada HTTP de saida no runtime. 100% local. "
        "Downloads sao exclusivamente dos pesos SR, de releases publicos do GitHub.",
        "Exposicao de rede: Streamlit roda em localhost por padrao. Documentacao "
        "avisa contra uso de --server.address 0.0.0.0.",
    ]
    for item in sec_items:
        story.append(p(f"&bull; {item}", bullet_style))

    story.append(PageBreak())

    # ---------- 6. GLOSSARIO ----------
    story.append(p("6. Glossario", h1))
    story.append(p(
        "Termos de Deep Learning, video e infraestrutura que aparecem no projeto, "
        "explicados em uma linha cada.", body
    ))

    story.append(p("6.1 Deep Learning e aceleracao de IA", h2))

    gloss_dl = [
        ("Super-resolution (SR)",
         "Tecnica de IA que aumenta a resolucao de uma imagem/video reconstruindo "
         "detalhes plausiveis. Nao e recuperacao exata; e sintese."),
        ("Real-ESRGAN",
         "Modelo de super-resolution x4 baseado em ESRGAN, treinado em imagens "
         "do mundo real (com ruido, blur, compressao). O x4 significa amplia 4 "
         "vezes a largura e altura."),
        ("RealBasicVSR / BasicVSR++",
         "Versoes video-nativas (usam coerencia temporal entre frames) para "
         "eliminar flicker. Sao mais pesadas que SR de imagem; estao no roadmap "
         "pos-MVP."),
        ("PyTorch",
         "Framework de deep learning. Carrega o modelo .pth, representa dados "
         "como tensores e roda kernels CUDA na GPU."),
        ("CUDA",
         "Plataforma de computacao paralela da NVIDIA. Deep learning em GPU "
         "depende de CUDA para executar operacoes de tensor."),
        ("Tensor Cores",
         "Unidades especializadas em GPUs RTX que fazem multiplicacoes de "
         "matrizes em FP16 (16 bits) muito mais rapido que FP32. Sao o motor "
         "do ganho de velocidade quando ativamos FP16."),
        ("FP16 (half precision)",
         "Numeros em 16 bits em vez de 32. Metade da memoria, dobro da "
         "velocidade nos Tensor Cores, com perda minima de qualidade em "
         "inferencia."),
        ("FP32 (single precision)",
         "Formato padrao de numeros em 32 bits. Mais preciso que FP16 porem "
         "mais lento. Fallback quando FP16 nao esta disponivel."),
        ("Compute capability (sm_XX)",
         "Identificador da arquitetura da GPU. RTX 5060 e sm_120 (Blackwell). "
         "PyTorch precisa ser compilado para a sm_XX da sua GPU."),
        ("spandrel",
         "Lib que carrega pesos .pth de diversas arquiteturas SR em PyTorch "
         "puro, sem depender do BasicSR legacy."),
        ("torch.inference_mode",
         "Modo do PyTorch que desliga o autograd (calculo de gradientes). Usado "
         "em producao e inferencia; mais rapido e economiza memoria."),
        ("torch.compile",
         "JIT compiler do PyTorch 2+. Acelera inferencia 20-30%, mas adiciona "
         "custo na primeira chamada. Desativado no MVP por conflito de API "
         "com spandrel."),
        ("Tensor",
         "Estrutura de dados do PyTorch. Como um numpy.ndarray, mas pode viver "
         "em GPU e participar de gradientes."),
    ]
    for term, desc in gloss_dl:
        story.append(p(f"<b>{term}</b> — {desc}", bullet_style))
    story.append(Spacer(1, 12))

    story.append(p("6.2 Video, codecs e metricas", h2))

    gloss_video = [
        ("Codec",
         "Algoritmo que codifica e decodifica video. Exemplos: H.264, H.265, AV1."),
        ("H.264 (AVC)",
         "Codec universal, suportado em qualquer dispositivo. Compressao "
         "inferior aos modernos."),
        ("H.265 (HEVC)",
         "Sucessor do H.264 com ~50% menos tamanho a mesma qualidade. "
         "Suporte nativo em iOS, macOS, Android, Safari. Usa via extensao no "
         "Windows."),
        ("AV1",
         "Codec open-source da Alliance for Open Media. 20% mais eficiente "
         "que H.265, mas compatibilidade ainda limitada."),
        ("libaom-av1",
         "Encoder AV1 de referencia (software/CPU). Qualidade otima, "
         "velocidade baixa."),
        ("libsvtav1",
         "Encoder AV1 da Intel/Netflix, mais rapido. Nao esta na build "
         "FFmpeg gyan.dev essentials."),
        ("NVENC",
         "Encoder de hardware da NVIDIA. Encoda em GPU de forma muito "
         "rapida. Suporta H.264, H.265 e, em RTX 40 e 50, AV1."),
        ("NVDEC",
         "Decoder de hardware da NVIDIA. Decoda video em GPU sem usar CPU."),
        ("CRF (Constant Rate Factor)",
         "Parametro de qualidade: menor numero = melhor qualidade, arquivo "
         "maior. Faixa comum: 18 a 32."),
        ("Preset",
         "Trade-off entre velocidade do encoder e qualidade/tamanho. 'slow' "
         "comprime melhor mas demora mais."),
        ("faststart / moov atom",
         "Metadado do MP4 que diz onde estao os frames. Com +faststart, "
         "fica no inicio do arquivo; sem isso, o player tem que ler o "
         "arquivo inteiro antes de reproduzir."),
        ("yuv420p",
         "Formato de pixel: cor em 8 bits, subsampling 4:2:0. Padrao universal "
         "de video; sempre compativel."),
        ("yuv420p10le",
         "Versao 10 bits do yuv420p. Melhor qualidade mas muitos players "
         "consumer nao abrem."),
        ("Profile (AV1 / H.265)",
         "Variante do codec com features especificas. AV1 Main (profile 0) "
         "e o unico suportado pelo Windows Media Player."),
        ("Level",
         "Define o maximo de resolucao, fps e bitrate permitidos. Level 4.0 "
         "cobre 1080p30."),
        ("VMAF (Video Multimethod Assessment Fusion)",
         "Metrica de qualidade perceptual criada pela Netflix. Vai de 0 a 100. "
         "VMAF > 90 e visualmente indistinguivel do original na maioria dos casos."),
        ("SSIM (Structural Similarity Index)",
         "Metrica que mede similaridade estrutural entre duas imagens. "
         "0 a 1; 1.0 e identico."),
        ("PSNR (Peak Signal-to-Noise Ratio)",
         "Mede ruido em decibeis (dB). Maior e melhor. Acima de 40 dB para "
         "video comprimido de boa qualidade."),
        ("FFmpeg",
         "Suite de linha de comando para encode, decode, mux e filtragem de "
         "midia. Base de toda a camada de video do Dobra."),
        ("libvmaf",
         "Lib da Netflix que implementa VMAF, integrada ao FFmpeg quando "
         "compilado com --enable-libvmaf."),
    ]
    for term, desc in gloss_video:
        story.append(p(f"<b>{term}</b> — {desc}", bullet_style))
    story.append(Spacer(1, 12))

    story.append(p("6.3 Infraestrutura e Python", h2))

    gloss_infra = [
        ("venv (virtual environment)",
         "Pasta isolada com Python e pacotes de um projeto. Evita conflito "
         "entre projetos."),
        ("Streamlit",
         "Framework Python para criar UI web com codigo simples. Ideal para "
         "prototipos e dashboards."),
        ("subprocess.run",
         "Modulo padrao do Python para executar comandos externos. Dobra "
         "usa para chamar FFmpeg."),
        ("Pickle",
         "Serializacao binaria do Python. Arquivos .pth sao pickles - podem "
         "executar codigo malicioso ao serem carregados, por isso verificamos "
         "SHA256."),
        ("SHA256",
         "Algoritmo de hash criptografico. Compara arquivo baixado com o "
         "hash esperado para detectar adulteracao."),
        ("ONNX",
         "Formato aberto de modelo de IA, multi-framework. No roadmap para "
         "exportar o Real-ESRGAN e rodar via TensorRT."),
        ("TensorRT",
         "Runtime da NVIDIA que otimiza modelos para inferencia. Pode "
         "acelerar o upscale de 2 a 5 vezes. Roadmap pos-MVP."),
    ]
    for term, desc in gloss_infra:
        story.append(p(f"<b>{term}</b> — {desc}", bullet_style))

    story.append(PageBreak())

    # ---------- 7. PENDENCIAS ----------
    story.append(p("7. Pendencias e proximos passos", h1))

    story.append(p(
        "Snapshot do que ficou pronto no MVP e o que resta para a submissao "
        "do Hack Brasil 2026 em 30/11.", body
    ))

    story.append(p("Pronto", h3))
    done = [
        "Pipeline de compressao com AV1, H.265 e H.264 (CPU e NVENC)",
        "Deteccao dinamica de encoders FFmpeg disponiveis",
        "faststart e yuv420p para compatibilidade com Media Player",
        "H.265 como codec padrao pela universalidade",
        "Super-resolution em GPU via Real-ESRGAN com FP16",
        "Player com comparacao lado a lado em tempo real",
        "UI em Streamlit com 3 abas",
        "Script de setup Windows com validacao CUDA",
        "Download de modelos com verificacao SHA256",
        "Sanitizacao de nomes de arquivo (anti path traversal)",
        "Documentacao interna (README, pitch, metrics, architecture)",
        "Varredura de seguranca por mudanca de codigo",
    ]
    for it in done:
        story.append(p(f"&bull; {it}", bullet_style))

    story.append(p("A fazer antes da submissao (30/11)", h3))
    todo = [
        "Validar reproducao do upscale IA e medir ms/frame real na RTX 5060",
        "Gravar 3 clipes Insta360 em cenarios variados (estatico, medio, rapido)",
        "Rodar benchmark comparativo nos 3 clipes e preencher docs/metrics.md",
        "Modificar benchmark para usar NVENC por padrao (evitar travamentos)",
        "Gravar video pitch de 3 minutos seguindo roteiro em docs/pitch.md",
        "Atualizar README para refletir H.265 como padrao (hoje ainda fala em AV1)",
        "Commit de seguranca pendente (sanitizacao + SHA256 + setup cu128)",
        "Verificar botao 'restaurar original' na UI (export 4K reconstruido)",
        "Submeter projeto no site hackbrasil.com na trilha Cultura & Economia Criativa",
    ]
    for it in todo:
        story.append(p(f"&bull; {it}", bullet_style))

    story.append(p("Roadmap pos-hackathon", h3))
    future = [
        "Troca de Real-ESRGAN por RealBasicVSR (video-nativo, elimina flicker)",
        "TensorRT para otimizacao de inferencia (meta < 15 ms/frame)",
        "NVDEC direto no pipeline (via PyAV) para evitar roundtrip CPU<->GPU",
        "Policy automatica: comprime videos com mais de 90 dias",
        "Plugin Adobe Premiere e DaVinci Resolve",
        "Virtual file system para apresentar video 'dobrado' como 4K normal",
        "App mobile para visualizacao remota",
    ]
    for it in future:
        story.append(p(f"&bull; {it}", bullet_style))

    story.append(Spacer(1, 20))
    story.append(p(
        "<i>Documento gerado automaticamente pelo script relatorio/gerar_relatorio.py. "
        "Para atualizar apos mudancas no codigo, rode o script novamente.</i>",
        meta_style
    ))

    return story


# ============================================================================
# MAIN
# ============================================================================

def main():
    out = Path(__file__).parent / "Dobra_Documentacao_Tecnica.pdf"
    doc = SimpleDocTemplate(
        str(out),
        pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm,
        title="Dobra - Documentacao Tecnica",
        author="Joao Lemos",
    )
    story = build_story()
    doc.build(story)
    print(f"PDF gerado: {out}")
    print(f"Tamanho: {out.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
