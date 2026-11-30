"""
Dobra - download_models.py
Baixa os pesos de super-resolution para a pasta ./models/.

Verificacao de integridade (SHA256):
- Se o campo 'sha256' esta preenchido, o arquivo baixado e comparado contra
  o hash esperado. Mismatch = arquivo DELETADO e processo abortado.
- Se o campo esta vazio, o hash do arquivo baixado e impresso no log para
  o usuario travar na primeira execucao confiavel.

Isso protege contra MITM e substituicao do arquivo no servidor, mitigando
o risco de carregar um .pth malicioso (que e um pickle - pode executar
codigo arbitrario via torch.load).
"""
from pathlib import Path
import hashlib
import sys
import urllib.request


MODELS = {
    # Modelo x2: ideal para Dobra (1080p armazenado -> 4K na reproducao).
    # 2x em cada dimensao = 4K real (3840x2160). ~4x mais rapido que o x4,
    # que superdimensionaria para 8K.
    "RealESRGAN_x2plus.pth": {
        "url": "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.1/RealESRGAN_x2plus.pth",
        "size_mb": 64,
        "sha256": "",  # trava apos primeira execucao
        "description": "Real-ESRGAN x2 - MVP principal (1080p -> 4K)",
    },
    # Modelo x4: mantido para uso avancado (360p/720p -> 4K)
    "RealESRGAN_x4plus.pth": {
        "url": "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth",
        "size_mb": 64,
        "sha256": "",
        "description": "Real-ESRGAN x4 - opcional, para 720p -> 2880x1620",
    },
    # Pos-MVP: RealBasicVSR (video-nativo, coerencia temporal)
    # Pesos: https://github.com/ckkelvinchan/RealBasicVSR
}


def compute_sha256(path: Path) -> str:
    """Calcula SHA256 de um arquivo em chunks (sem carregar na memoria)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, dest: Path):
    """Download com barra de progresso."""
    def progress(block_num, block_size, total_size):
        downloaded = block_num * block_size
        if total_size > 0:
            pct = min(100, downloaded * 100 / total_size)
            bar = "#" * int(pct / 2) + "-" * (50 - int(pct / 2))
            sys.stdout.write(f"\r  [{bar}] {pct:5.1f}%")
            sys.stdout.flush()
    urllib.request.urlretrieve(url, dest, reporthook=progress)
    print()


def verify_or_prompt(path: Path, expected: str, name: str) -> bool:
    """
    Verifica SHA256 do arquivo. Retorna True se OK, False se mismatch.
    Se 'expected' esta vazio, so imprime o hash observado e aceita.
    """
    actual = compute_sha256(path)
    if not expected:
        print(f"  [aviso] SHA256 nao configurado para {name}.")
        print(f"  [aviso] Hash observado: {actual}")
        print(f"  [aviso] Trave esse valor em MODELS['{name}']['sha256'] para validar re-downloads.")
        return True
    if actual != expected:
        print(f"ERRO: SHA256 invalido para {name}!")
        print(f"      Esperado: {expected}")
        print(f"      Obtido:   {actual}")
        return False
    print(f"  SHA256 OK ({actual[:16]}...)")
    return True


def main():
    models_dir = Path(__file__).parent.parent / "models"
    models_dir.mkdir(parents=True, exist_ok=True)

    for name, meta in MODELS.items():
        dest = models_dir / name

        if dest.exists():
            size = dest.stat().st_size / 1e6
            print(f"OK  {name} ja existe ({size:.1f} MB) - verificando integridade")
            if not verify_or_prompt(dest, meta["sha256"], name):
                print(f"     Arquivo potencialmente corrompido ou adulterado.")
                print(f"     DELETE-O e rode este script novamente.")
                sys.exit(1)
            print()
            continue

        print(f">>> {name} (~{meta['size_mb']} MB)")
        print(f"    {meta['description']}")
        try:
            download(meta["url"], dest)
            print(f"OK  Salvo em {dest}")
            if not verify_or_prompt(dest, meta["sha256"], name):
                print(f"ERRO: Hash nao bate. Deletando {dest} e abortando.")
                dest.unlink(missing_ok=True)
                sys.exit(1)
            print()
        except Exception as e:
            print(f"\nERRO ao baixar {name}: {e}")
            print(f"     URL: {meta['url']}")
            if dest.exists():
                dest.unlink()
            sys.exit(1)

    print("Todos os modelos prontos em ./models/")


if __name__ == "__main__":
    main()
