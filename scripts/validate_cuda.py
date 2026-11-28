"""
Dobra - validate_cuda.py
Script de validacao do PyTorch + CUDA. Chamado pelo setup_windows.ps1
na etapa 7. Ficar em arquivo externo evita problemas de escape ao passar
codigo Python multi-linha via 'python -c' no PowerShell.
"""
import sys

try:
    import torch
except ImportError as e:
    print(f"ERRO: PyTorch nao instalado: {e}")
    sys.exit(1)

print(f"PyTorch:       {torch.__version__}")
print(f"CUDA built:    {torch.version.cuda}")
print(f"CUDA avail.:   {torch.cuda.is_available()}")

if not torch.cuda.is_available():
    print("\nERRO: CUDA nao disponivel.")
    print("Verifique driver NVIDIA (nvidia-smi) e instalacao do PyTorch.")
    sys.exit(1)

print(f"GPU:           {torch.cuda.get_device_name(0)}")
vram_gb = torch.cuda.get_device_properties(0).total_memory / 1e9
print(f"VRAM:          {vram_gb:.1f} GB")

# Compute capability indica a arquitetura da GPU (ex.: 12.0 = Blackwell)
cap_major, cap_minor = torch.cuda.get_device_capability(0)
print(f"Compute cap.:  sm_{cap_major}{cap_minor}")

# Teste real: aloca um tensor e roda uma operacao basica
try:
    x = torch.randn(1, 3, 1080, 1920, device="cuda")
    y = x * 2.0  # forca execucao de kernel CUDA
    print(f"Tensor 1080p:  {tuple(x.shape)} - OK")
    print(f"Kernel test:   OK (sum={y.sum().item():.2f})")
except RuntimeError as e:
    print(f"\nERRO ao executar kernel na GPU: {e}")
    print("\nIsso normalmente indica que o PyTorch nao tem kernels")
    print(f"compilados para sm_{cap_major}{cap_minor} (sua GPU).")
    print("Se for serie RTX 50 (Blackwell), instale com CUDA 12.8:")
    print("  pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128")
    sys.exit(1)

print("\n>>> Setup validado com sucesso <<<")
