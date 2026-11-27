"""
Dobra - download_models.py
Baixa os pesos de super-resolution para a pasta ./models/.
"""
from pathlib import Path
import sys
import urllib.request

MODELS = {
    "RealESRGAN_x4plus.pth": {
        "url": "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth",
        "size_mb": 64,
        "description": "Real-ESRGAN x4 (imagem) - SR principal do MVP",
    },
    # Pos-MVP: RealBasicVSR (video-nativo, com coerencia temporal)
    # Pesos manuais em: https://github.com/ckkelvinchan/RealBasicVSR
}


def download(url: str, dest: Path, label: str):
    def progress(block_num, block_size, total_size):
        downloaded = block_num * block_size
        if total_size > 0:
            pct = min(100, downloaded * 100 / total_size)
            bar = "#" * int(pct / 2) + "-" * (50 - int(pct / 2))
            sys.stdout.write(f"\r  [{bar}] {pct:5.1f}%")
            sys.stdout.flush()
    urllib.request.urlretrieve(url, dest, reporthook=progress)
    print()


def main():
    models_dir = Path(__file__).parent.parent / "models"
    models_dir.mkdir(parents=True, exist_ok=True)

    for name, meta in MODELS.items():
        dest = models_dir / name
        if dest.exists():
            size = dest.stat().st_size / 1e6
            print(f"OK  {name} ja existe ({size:.1f} MB)")
            continue

        print(f">>> {name} (~{meta['size_mb']} MB)")
        print(f"    {meta['description']}")
        try:
            download(meta["url"], dest, name)
            print(f"OK  Salvo em {dest}\n")
        except Exception as e:
            print(f"ERRO ao baixar {name}: {e}")
            print(f"     URL: {meta['url']}")
            sys.exit(1)

    print("\nTodos os modelos prontos em ./models/")


if __name__ == "__main__":
    main()
