"""
Dobra - UI em Streamlit.
Interface com 3 abas: Comprimir, Reproduzir (upscale IA), Benchmark.
Rode com: streamlit run app.py
"""
from pathlib import Path
import os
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
    codec = col1.selectbox("Codec", ["av1", "h265", "h264"], index=0)
    target_h = col2.selectbox("Altura alvo", [720, 1080, 1440], index=1)
    crf = col3.slider("CRF (menor = melhor)", 18, 32, 28)
    use_gpu = col4.checkbox("NVENC (GPU)", value=False,
                            help="Mais rapido, qualidade um pouco menor")

    if uploaded and st.button("Comprimir", type="primary"):
        tmp_in = Path(tempfile.gettempdir()) / uploaded.name
        tmp_in.write_bytes(uploaded.getbuffer())

        out_name = f"{tmp_in.stem}_{target_h}p_{codec}.mp4"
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
        rel_paths = [str(c.relative_to(Path.cwd())) for c in candidates]
        choice = st.selectbox("Escolha o video", rel_paths)
        info = probe_video(Path(choice))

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
                with LiveUpscalePlayer(Path(choice)) as player:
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
        original_choice = st.selectbox(
            "Video de referencia",
            [str(c.relative_to(Path.cwd())) for c in ref_options],
        )
        if st.button("Rodar benchmark", type="primary"):
            from dobra.benchmark import run_benchmark
            with st.spinner("Rodando pipelines (demora alguns minutos)..."):
                results = run_benchmark(Path(original_choice), RESULTS_DIR)

            import pandas as pd
            df = pd.DataFrame(results)
            st.dataframe(df, use_container_width=True)
