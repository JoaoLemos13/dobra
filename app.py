"""
Dobra - UI (Streamlit)
Interface do MVP: comprime videos pesados e reproduz com upscale IA.

Rode com: streamlit run app.py
"""
from pathlib import Path, PurePath
import os
import re
import tempfile
import time
from datetime import datetime

import cv2
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from dobra.compress import compress_video
from dobra.player import LiveUpscalePlayer
from dobra.upscale import upscale_video_offline
from dobra.utils import probe_video, ensure_dir, format_size

# ---------------------------------------------------------------------------
# CONFIG + ESTILOS
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Dobra — guarde dobrado, assista aberto",
    page_icon="🌀",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Report a bug": "https://github.com/JoaoLemos13/dobra/issues",
        "About": (
            "**Dobra** — compressao inteligente de video 4K com upscaling por IA. "
            "MVP solo no Hack Brasil 2026, trilha Cultura & Economia Criativa."
        ),
    },
)

# CSS leve - foco em tipografia, respiro e identidade visual (orange + dark)
st.markdown("""
<style>
    .block-container {
        padding-top: 4.5rem; padding-bottom: 3rem; max-width: 1200px;
    }

    .dobra-logo {
        font-size: 2.3rem; font-weight: 700; letter-spacing: -0.02em;
        color: #1F2937; margin-bottom: 0; margin-top: 0.5rem;
    }
    .dobra-tagline {
        color: #FF6B35; font-size: 1rem; font-weight: 500;
        letter-spacing: 0.01em; margin-top: 0; margin-bottom: 0;
    }
    .dobra-meta {
        color: #9CA3AF; font-size: 0.85rem; margin-top: 0.3rem;
    }

    [data-testid="stMetricValue"] { font-size: 1.8rem !important; }
    [data-testid="stMetricLabel"] { font-weight: 500; color: #6B7280; }

    .stButton button[kind="primary"] {
        background: #FF6B35; border: none; font-weight: 600;
    }
    .stButton button[kind="primary"]:hover { background: #E85826; }

    .empty-card {
        border: 2px dashed #E5E7EB; border-radius: 12px;
        padding: 2.5rem 1.5rem; text-align: center;
        color: #6B7280; background: #FAFAFA;
    }

    .dobra-footer {
        margin-top: 4rem; padding-top: 1.5rem; border-top: 1px solid #E5E7EB;
        color: #9CA3AF; font-size: 0.85rem; text-align: center;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# HEADER
# ---------------------------------------------------------------------------
header_left, header_right = st.columns([3, 1])
with header_left:
    st.markdown('<p class="dobra-logo">🌀 Dobra</p>', unsafe_allow_html=True)
    st.markdown('<p class="dobra-tagline">Guarde dobrado. Assista aberto.</p>',
                unsafe_allow_html=True)
    st.markdown(
        '<p class="dobra-meta">Compressao inteligente de video 4K com upscaling '
        'por IA. MVP Hack Brasil 2026 · Cultura & Economia Criativa.</p>',
        unsafe_allow_html=True,
    )
with header_right:
    st.markdown(
        f"<div style='text-align:right; padding-top:1.2rem;'>"
        f"<small style='color:#9CA3AF;'>Hoje: {datetime.now().strftime('%d/%m/%Y %H:%M')}</small>"
        f"</div>", unsafe_allow_html=True
    )

st.divider()


# ---------------------------------------------------------------------------
# PATHS E VALIDACAO
# ---------------------------------------------------------------------------
CLIPS_DIR = ensure_dir(Path(os.getenv("DOBRA_CLIPS_DIR", "./clips_bruto")))
OUTPUT_DIR = ensure_dir(Path(os.getenv("DOBRA_OUTPUT_DIR", "./outputs")))
RESULTS_DIR = ensure_dir(Path(os.getenv("DOBRA_RESULTS_DIR", "./results")))
MODELS_DIR = Path(os.getenv("DOBRA_MODELS_DIR", "./models"))

_ALLOWED_EXTS = {".mp4", ".mov", ".mkv", ".webm"}


def _safe_filename(raw_name: str, fallback: str = "upload.mp4") -> str:
    """Sanitiza nome vindo do file_uploader (anti path traversal)."""
    base = PurePath(raw_name).name
    base = re.sub(r"[^A-Za-z0-9._\- ]", "_", base).strip()
    if not base:
        return fallback
    ext = PurePath(base).suffix.lower()
    if ext not in _ALLOWED_EXTS:
        return fallback
    return base


def _display_path(p: Path, base: Path) -> str:
    """Caminho relativo seguro para a UI."""
    try:
        return str(p.resolve().relative_to(base.resolve()))
    except ValueError:
        return str(p.resolve())


def _economy_sentence(before_mb: float, after_mb: float) -> str:
    """Traduz o ratio em uma frase humana."""
    if after_mb <= 0:
        return ""
    ratio = before_mb / after_mb
    saved = before_mb - after_mb
    return (
        f"Voce dobrou **{ratio:.1f}×** o tamanho do arquivo — "
        f"economizou {format_size(saved)} desse video."
    )


# ---------------------------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### Sistema")

    try:
        import torch
        if torch.cuda.is_available():
            gpu_name = torch.cuda.get_device_name(0)
            vram_gb = torch.cuda.get_device_properties(0).total_memory / 1e9
            st.markdown(f"**GPU** · {gpu_name}")
            st.caption(f"{vram_gb:.1f} GB VRAM · CUDA {torch.version.cuda}")
        else:
            st.warning("CUDA nao disponivel - upscale sera lento (CPU)")
    except Exception:
        st.caption("Status da GPU indisponivel")

    sr_models = sorted(MODELS_DIR.glob("*.pth")) if MODELS_DIR.exists() else []
    if sr_models:
        st.markdown(f"**Modelo SR** · {sr_models[0].name}")
        st.caption(f"{len(sr_models)} modelo(s) em models/")
    else:
        st.error("Nenhum modelo SR encontrado")
        st.caption("Rode: `python scripts/download_models.py`")

    st.markdown("---")
    st.markdown("### Como usar")
    st.markdown("""
1. **Comprima** seu video 4K
2. **Reproduza** com upscale IA
3. **Compare** o antes e depois
""")

    st.markdown("---")
    st.caption("Projeto solo · Joao Lemos ([@JoaoLemos13](https://github.com/JoaoLemos13))")


# ---------------------------------------------------------------------------
# TABS
# ---------------------------------------------------------------------------
tab_compress, tab_play, tab_bench = st.tabs(
    ["Comprimir video", "Reproduzir com IA", "Benchmark"]
)


# ===========================================================================
# TAB 1 - COMPRIMIR
# ===========================================================================
with tab_compress:
    col_a, col_b = st.columns([2, 1])
    with col_a:
        st.subheader("Comprima seu video")
        st.markdown(
            "Arraste um arquivo .mp4, .mov ou .mkv. O Dobra vai reduzir a resolucao "
            "pra armazenar mais leve, usando H.265 (compativel com qualquer dispositivo) "
            "ou AV1 (mais compressao, menos compatibilidade). Depois, na proxima aba, "
            "voce reproduz com qualidade reconstruida por IA."
        )
    with col_b:
        st.markdown("")
        st.info(
            "H.265 abre no Media Player do Windows, iOS, Android e TVs sem "
            "qualquer extensao extra. Recomendado para producao."
        )

    uploaded = st.file_uploader(
        "Selecione o video de entrada",
        type=["mp4", "mov", "mkv"],
        accept_multiple_files=False,
        label_visibility="collapsed",
    )

    st.markdown("##### Parametros")
    col1, col2, col3, col4 = st.columns(4)
    codec = col1.selectbox(
        "Codec", ["h265", "av1", "h264"], index=0,
        help="H.265 (universal) · AV1 (menor arquivo) · H.264 (legado)",
    )
    target_h = col2.selectbox(
        "Resolucao armazenada", [720, 1080, 1440], index=1,
        format_func=lambda h: f"{h}p",
        help="Resolucao em que o arquivo e guardado. A reproducao reconstroi a altura original.",
    )
    crf = col3.slider(
        "Qualidade (CRF)", 18, 32, 28,
        help="Menor = melhor qualidade e arquivo maior. 28 e o sweet spot.",
    )
    use_gpu = col4.checkbox(
        "Usar NVENC (GPU)", value=True,
        help="Encode acelerado pela placa de video. Recomendado.",
    )

    if uploaded is None:
        st.markdown(
            '<div class="empty-card">'
            'Arraste um video acima para comecar.<br/>'
            '<small>Dica: comece com um clipe curto (2-3 min) para testar.</small>'
            '</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown("")
        size_mb = uploaded.size / (1024 * 1024)
        st.markdown(f"**{uploaded.name}** · {format_size(size_mb)}")

        if st.button("Comprimir", type="primary"):
            safe_name = _safe_filename(uploaded.name)
            tmp_in = Path(tempfile.gettempdir()) / safe_name
            tmp_in.write_bytes(uploaded.getbuffer())

            out_name = f"{PurePath(safe_name).stem}_{target_h}p_{codec}.mp4"
            out_path = OUTPUT_DIR / out_name

            progress_area = st.empty()
            with progress_area.container():
                st.markdown(f"Encodando em **{codec.upper()}** a **{target_h}p**...")
                with st.spinner(""):
                    meta = compress_video(
                        tmp_in, out_path, codec, target_h, crf, "medium", use_gpu
                    )

            progress_area.success(f"Pronto: `outputs/{out_path.name}`")

            c1, c2, c3 = st.columns(3)
            c1.metric("Tamanho original", format_size(meta["before"]["size_mb"]))
            c2.metric(
                "Dobra", format_size(meta["after"]["size_mb"]),
                delta=f"-{meta['before']['size_mb'] - meta['after']['size_mb']:.0f} MB",
                delta_color="inverse",
            )
            c3.metric(
                "Economia", f"{meta['ratio']:.1f}×",
                delta=f"{meta['encode_time_sec']:.1f}s para codificar",
                delta_color="off",
            )

            st.markdown(_economy_sentence(
                meta["before"]["size_mb"], meta["after"]["size_mb"]
            ))


# ===========================================================================
# TAB 2 - REPRODUZIR
# ===========================================================================
with tab_play:
    st.subheader("Reproduza com upscale IA")
    st.markdown(
        "Escolha um video ja comprimido (ou um clipe bruto) e assista com "
        "reconstrucao em tempo real. O lado direito e o resultado do modelo "
        "Real-ESRGAN rodando na sua GPU."
    )

    candidates = sorted(OUTPUT_DIR.glob("*.mp4")) + sorted(CLIPS_DIR.glob("*.mp4"))
    if not candidates:
        st.markdown(
            '<div class="empty-card">'
            'Nenhum video disponivel ainda.<br/>'
            '<small>Comprima um na aba anterior ou coloque arquivos em <code>clips_bruto/</code>.</small>'
            '</div>',
            unsafe_allow_html=True,
        )
    else:
        cwd = Path.cwd()
        label_to_path = {_display_path(c, cwd): c for c in candidates}
        choice = st.selectbox("Escolha o video", list(label_to_path.keys()))
        chosen = label_to_path[choice]
        info = probe_video(chosen)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Resolucao", info.resolution)
        c2.metric("Tamanho", format_size(info.size_mb))
        c3.metric("Duracao", f"{info.duration_sec:.0f}s")
        c4.metric("Codec", info.codec.upper())

        st.markdown("##### Opcoes de reproducao")
        col_opt1, col_opt2 = st.columns(2)
        side_by_side = col_opt1.toggle(
            "Comparacao lado a lado (armazenado × Dobra)", value=True,
        )
        skip_frames = col_opt2.slider(
            "Acelerar preview (pular frames)", 0, 120, 30,
            help="0 = cada frame upscalado (preciso). Valores maiores dao preview mais rapido.",
        )

        col_play, col_restore, col_restore_max = st.columns([2, 2, 1])
        play_btn = col_play.button("▶ Reproduzir com upscale IA", type="primary")
        restore_btn = col_restore.button("💾 Restaurar original (export arquivo)")
        restore_max_sec = col_restore_max.number_input(
            "Max seg. (0=tudo)", min_value=0, max_value=3600, value=10,
            help="Limite para o export. 10s processa rapido para teste.",
        )

        if play_btn:
            if side_by_side:
                col_a, col_b = st.columns(2)
                img_left = col_a.empty()
                img_right = col_b.empty()
            else:
                img_left = st.empty()
                img_right = None
            fps_box = st.empty()
            progress_box = st.empty()

            try:
                with LiveUpscalePlayer(chosen) as player:
                    frame_count = 0
                    rendered = 0
                    t0 = time.perf_counter()
                    for lr, hr, ms in player.frames(skip=skip_frames):
                        lr_rgb = cv2.cvtColor(lr, cv2.COLOR_BGR2RGB)
                        hr_rgb = cv2.cvtColor(hr, cv2.COLOR_BGR2RGB)
                        if side_by_side:
                            img_left.image(
                                lr_rgb,
                                caption=f"Armazenado ({info.resolution})",
                                width="stretch",
                            )
                            img_right.image(
                                hr_rgb,
                                caption="Dobra · reconstrucao IA",
                                width="stretch",
                            )
                        else:
                            img_left.image(
                                hr_rgb,
                                caption="Dobra · reconstrucao IA",
                                width="stretch",
                            )

                        rendered += 1
                        frame_count += (skip_frames + 1)
                        elapsed = time.perf_counter() - t0
                        fps_eff = rendered / elapsed if elapsed > 0 else 0
                        fps_box.caption(
                            f"**Upscale**: {ms:.0f} ms/frame  ·  "
                            f"**Exibicao**: {fps_eff:.2f} fps  ·  "
                            f"**Progresso**: {min(frame_count, player.total_frames)}/{player.total_frames}"
                        )

                    progress_box.success(
                        f"Reproducao finalizada. {rendered} frames reconstruidos "
                        f"em {time.perf_counter() - t0:.1f}s."
                    )
            except Exception as e:
                st.error(f"Erro na reproducao: {e}")
                import traceback
                st.code(traceback.format_exc(), language="python")

        if restore_btn:
            max_sec = restore_max_sec if restore_max_sec > 0 else None
            if max_sec:
                est_min = int(max_sec * info.fps * 1.5 / 60)
                st.info(
                    f"Reconstruindo os primeiros **{max_sec}s** do video em qualidade "
                    f"ampliada. Com ~1.5s por frame na sua GPU, isso leva ~{est_min} min."
                )
            else:
                st.warning(
                    "Vai reconstruir o video **inteiro**. Com ~1.5s por frame, "
                    "pode levar horas. Prefira limitar por segundos no campo ao lado."
                )
            suffix = f"_restored_{int(max_sec)}s" if max_sec else "_restored_full"
            out_restored = OUTPUT_DIR / f"{chosen.stem}{suffix}.mp4"
            try:
                with st.spinner(f"Reconstruindo {chosen.name}..."):
                    result = upscale_video_offline(
                        chosen, out_restored, max_seconds=max_sec
                    )
                st.success(
                    f"Reconstrucao pronta: `outputs/{out_restored.name}` · "
                    f"**{result['output_resolution']}** · "
                    f"scale x{result['scale']} · "
                    f"{result['ms_per_frame']:.0f} ms/frame · "
                    f"{result['frames']} frames em {result['total_time_sec']:.0f}s"
                )
            except Exception as e:
                st.error(f"Erro: {e}")
                import traceback
                st.code(traceback.format_exc(), language="python")


# ===========================================================================
# TAB 3 - BENCHMARK
# ===========================================================================
with tab_bench:
    st.subheader("Benchmark comparativo")
    st.markdown(
        "Compara tres pipelines no mesmo video: o original, o H.265 "
        "sem reducao de resolucao e o Dobra (1080p + reconstrucao). "
        "Metricas de qualidade: VMAF (Netflix, 0–100), SSIM (0–1) e PSNR (dB)."
    )

    ref_options = sorted(CLIPS_DIR.glob("*.mp4"))
    if not ref_options:
        st.markdown(
            '<div class="empty-card">'
            'Nenhum video de referencia ainda.<br/>'
            '<small>Coloque arquivos .mp4 em <code>clips_bruto/</code> para rodar o benchmark.</small>'
            '</div>',
            unsafe_allow_html=True,
        )
    else:
        cwd = Path.cwd()
        bench_label_to_path = {_display_path(c, cwd): c for c in ref_options}

        col_ref, col_lim = st.columns([2, 1])
        original_choice = col_ref.selectbox(
            "Video de referencia", list(bench_label_to_path.keys())
        )
        max_sec = col_lim.number_input(
            "Limite de segundos (0 = inteiro)",
            min_value=0, max_value=3600, value=60,
            help="Processa so os primeiros N segundos para rodar mais rapido.",
        )

        if st.button("Rodar benchmark", type="primary"):
            from dobra.benchmark import run_benchmark

            with st.spinner("Rodando pipelines e medindo qualidade..."):
                results = run_benchmark(
                    bench_label_to_path[original_choice],
                    RESULTS_DIR,
                    max_duration_sec=max_sec if max_sec > 0 else None,
                )

            st.markdown("##### Resultado")
            import pandas as pd
            df = pd.DataFrame(results)
            cols_order = ["name", "resolution", "size_mb", "vmaf_mean", "ssim", "psnr_db", "notes"]
            df = df[[c for c in cols_order if c in df.columns]]
            df = df.rename(columns={
                "name": "Pipeline",
                "resolution": "Resolucao",
                "size_mb": "Tamanho (MB)",
                "vmaf_mean": "VMAF",
                "ssim": "SSIM",
                "psnr_db": "PSNR (dB)",
                "notes": "Observacoes",
            })
            st.dataframe(df, width="stretch", hide_index=True)

            if len(results) >= 3:
                dobra_row = results[-1]
                orig_row = results[0]
                dobra_size = dobra_row["size_mb"]
                orig_size = orig_row["size_mb"]
                if dobra_size > 0:
                    ratio = orig_size / dobra_size
                    st.markdown(
                        f"**Leitura dos numeros:** Dobra entregou **{ratio:.1f}×** "
                        f"menos tamanho que o original. "
                        f"VMAF {dobra_row.get('vmaf_mean', 0):.1f} e SSIM "
                        f"{dobra_row.get('ssim', 0):.3f} indicam qualidade "
                        f"perceptualmente proxima. O benchmark usa upscale Lanczos "
                        f"como baseline — com o modelo IA, a qualidade sobe ainda mais."
                    )


# ---------------------------------------------------------------------------
# RODAPE
# ---------------------------------------------------------------------------
st.markdown("""
<div class="dobra-footer">
    🌀 <strong>Dobra</strong> · MVP desenvolvido para o <strong>Hack Brasil 2026</strong>,
    trilha Cultura &amp; Economia Criativa.<br/>
    Codigo aberto em <a href="https://github.com/JoaoLemos13/dobra" target="_blank" style="color:#FF6B35;">github.com/JoaoLemos13/dobra</a>
    · Licenca MIT
</div>
""", unsafe_allow_html=True)
