"""
Dobra - UI em Streamlit.
Interface com 3 abas: Comprimir, Reproduzir (upscale IA), Benchmark.
Rode com: streamlit run app.py
"""
from pathlib import Path, PurePath
import os
import re
import tempfile
import time

import cv2
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from dobra.compress import compress_video
from dobra.player import LiveUpscalePlayer
from dobra.utils import probe_video, ensure_dir, format_size

# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Dobra - 4K sem o peso",
    page_icon="🌀",
    layout="wide",
)

st.title("🌀 Dobra")
st.caption("Guarde dobrado. Assista aberto.")

CLIPS_DIR = ensure_dir(Path(os.getenv("DOBRA_CLIPS_DIR", "./clips_bruto")))
OUTPUT_DIR = ensure_dir(Path(os.getenv("DOBRA_OUTPUT_DIR", "./outputs")))
RESULTS_DIR = ensure_dir(Path(os.getenv("DOBRA_RESULTS_DIR", "./results")))

# Extensoes aceitas (whitelist). Qualquer outra e rejeitada.
_ALLOWED_EXTS = {".mp4", ".mov", ".mkv", ".webm"}


def _safe_filename(raw_name: str, fallback: str = "upload.mp4") -> str:
    """
    Sanitiza um nome de arquivo vindo do usuario (file_uploader).
    - Remove qualquer componente de path (previne path traversal).
    - Mantem apenas [A-Za-z0-9._- ].
    - Valida extensao contra whitelist.
    - Fallback seguro se o nome ficar vazio ou com extensao invalida.
    """
    base = PurePath(raw_name).name  # drop diretorios
    base = re.sub(r"[^A-Za-z0-9._\- ]", "_", base).strip()
    if not base:
        return fallback
    ext = PurePath(base).suffix.lower()
    if ext not in _ALLOWED_EXTS:
        return fallback
    return base


def _display_path(p: Path, base: Path) -> str:
    """
    Converte um Path para exibicao curta na UI.
    Normaliza ambos para absoluto antes do relative_to para evitar
    ValueError quando um e relativo e o outro absoluto.
    Se mesmo assim nao for subpath, retorna o caminho absoluto.
    """
    try:
        return str(p.resolve().relative_to(base.resolve()))
    except ValueError:
        return str(p.resolve())


tab_compress, tab_play, tab_bench = st.tabs(
    ["📦 Comprimir", "▶️ Reproduzir (upscale IA)", "📊 Benchmark"]
)

# ---------------------------------------------------------------------------
# TAB 1 - COMPRIMIR
# ---------------------------------------------------------------------------
with tab_compress:
    st.header("Comprimir video")
    st.write(
        "Arraste um video 4K. Ele sera encodado em resolucao menor com codec "
        "eficiente (AV1 por padrao). O arquivo gerado vai para `outputs/`."
    )

    uploaded = st.file_uploader(
        "Video de entrada", type=["mp4", "mov", "mkv"], accept_multiple_files=False
    )

    col1, col2, col3, col4 = st.columns(4)
    # h265 e o default pela compatibilidade universal (iOS/macOS/Android nativo;
    # Windows via extensao gratuita; Safari/Chrome nativo). AV1 fica como opcao
    # para quem quer maxima compressao e aceita menor compatibilidade.
    codec = col1.selectbox(
        "Codec",
        ["h265", "av1", "h264"],
        index=0,
        help="H.265: universal (recomendado). AV1: menor arquivo, menos compativel. H.264: legado."
    )
    target_h = col2.selectbox("Altura alvo", [720, 1080, 1440], index=1)
    crf = col3.slider("CRF (menor = melhor)", 18, 32, 28)
    use_gpu = col4.checkbox("NVENC (GPU)", value=True,
                            help="Encode acelerado por GPU - recomendado. Desmarque para CPU.")

    if uploaded and st.button("Comprimir", type="primary"):
        safe_name = _safe_filename(uploaded.name)
        tmp_in = Path(tempfile.gettempdir()) / safe_name
        tmp_in.write_bytes(uploaded.getbuffer())

        out_name = f"{PurePath(safe_name).stem}_{target_h}p_{codec}.mp4"
        out_path = OUTPUT_DIR / out_name

        with st.spinner(f"Comprimindo com {codec} em {target_h}p..."):
            meta = compress_video(tmp_in, out_path, codec, target_h, crf, "medium", use_gpu)

        st.success(f"Pronto: {out_path.name}")
        c1, c2, c3 = st.columns(3)
        c1.metric("Original", format_size(meta["before"]["size_mb"]))
        c2.metric("Dobra", format_size(meta["after"]["size_mb"]))
        c3.metric("Economia", f"{meta['ratio']:.1f}x menor")


# ---------------------------------------------------------------------------
# TAB 2 - PLAYER UPSCALE
# ---------------------------------------------------------------------------
with tab_play:
    st.header("Reproduzir com upscale IA em tempo real")

    candidates = sorted(OUTPUT_DIR.glob("*.mp4")) + sorted(CLIPS_DIR.glob("*.mp4"))
    if not candidates:
        st.info("Nenhum video em `outputs/` ou `clips_bruto/`. Comprima um na aba anterior.")
    else:
        cwd = Path.cwd()
        # Mapa display_label -> caminho real, para recuperar o Path exato apos selecao
        label_to_path = {_display_path(c, cwd): c for c in candidates}
        choice = st.selectbox("Escolha o video", list(label_to_path.keys()))
        info = probe_video(label_to_path[choice])

        c1, c2, c3 = st.columns(3)
        c1.metric("Armazenado em", info.resolution)
        c2.metric("Tamanho", format_size(info.size_mb))
        c3.metric("FPS", f"{info.fps:.1f}")

        side_by_side = st.checkbox(
            "Comparar lado a lado (armazenado × Dobra 4K)", value=True
        )
        skip_frames = st.slider(
            "Pular frames (para preview mais rapido)", 0, 4, 1,
            help="0 = cada frame upscalado; valores maiores = preview mais fluido"
        )

        if st.button("Reproduzir", type="primary"):
            placeholder = st.empty()
            fps_box = st.empty()
            try:
                with LiveUpscalePlayer(label_to_path[choice]) as player:
                    frame_count = 0
                    t0 = time.perf_counter()
                    for lr, hr, ms in player.frames():
                        if skip_frames and (frame_count % (skip_frames + 1) != 0):
                            frame_count += 1
                            continue

                        lr_rgb = cv2.cvtColor(lr, cv2.COLOR_BGR2RGB)
                        hr_rgb = cv2.cvtColor(hr, cv2.COLOR_BGR2RGB)

                        if side_by_side:
                            col_a, col_b = placeholder.columns(2)
                            col_a.image(lr_rgb,
                                        caption=f"Armazenado ({info.resolution})",
                                        use_container_width=True)
                            col_b.image(hr_rgb,
                                        caption="Dobra - 4K reconstruido",
                                        use_container_width=True)
                        else:
                            placeholder.image(
                                hr_rgb, caption="Dobra 4K em tempo real",
                                use_container_width=True,
                            )

                        frame_count += 1
                        if frame_count % 5 == 0:
                            elapsed = time.perf_counter() - t0
                            fps_eff = frame_count / elapsed if elapsed > 0 else 0
                            fps_box.caption(
                                f"Upscale: **{ms:.1f} ms/frame** "
                                f"| efetivo: **{fps_eff:.1f} fps**"
                            )
            except Exception as e:
                st.error(f"Erro: {e}")


# ---------------------------------------------------------------------------
# TAB 3 - BENCHMARK
# ---------------------------------------------------------------------------
with tab_bench:
    st.header("Benchmark comparativo")
    st.write(
        "Compara tamanho e qualidade (VMAF, SSIM, PSNR) entre Original, "
        "AV1 direto e Dobra. Resultado salvo em `results/<nome>/benchmark.json`."
    )

    ref_options = sorted(CLIPS_DIR.glob("*.mp4"))
    if not ref_options:
        st.warning("Coloque videos 4K em `clips_bruto/` para rodar o benchmark.")
    else:
        cwd = Path.cwd()
        bench_label_to_path = {_display_path(c, cwd): c for c in ref_options}
        original_choice = st.selectbox(
            "Video de referencia",
            list(bench_label_to_path.keys()),
        )
        if st.button("Rodar benchmark", type="primary"):
            from dobra.benchmark import run_benchmark
            with st.spinner("Rodando pipelines (demora alguns minutos)..."):
                results = run_benchmark(bench_label_to_path[original_choice], RESULTS_DIR)

            import pandas as pd
            df = pd.DataFrame(results)
            st.dataframe(df, use_container_width=True)
