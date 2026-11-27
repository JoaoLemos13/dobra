# ==============================================================================
# Dobra - setup_windows.ps1
# Setup automatizado para Windows + NVIDIA RTX
# Cria venv, instala PyTorch com CUDA, instala deps, baixa modelos e valida GPU.
# ==============================================================================

$ErrorActionPreference = "Stop"
$Host.UI.RawUI.WindowTitle = "Dobra - Setup"

function Write-Header { param([string]$t)
    Write-Host ""
    Write-Host "================================================================" -ForegroundColor Cyan
    Write-Host " $t" -ForegroundColor Cyan
    Write-Host "================================================================" -ForegroundColor Cyan
}
function Write-Step { param([string]$t) Write-Host ">> $t" -ForegroundColor Yellow }
function Write-Ok   { param([string]$t) Write-Host "OK $t" -ForegroundColor Green }
function Write-Fail { param([string]$t) Write-Host "ERRO: $t" -ForegroundColor Red }

# --- 1. Prerequisitos ---
Write-Header "Etapa 1/7 - Verificando prerequisitos"

Write-Step "Python..."
$pythonVer = (python --version 2>&1) -replace "`n",""
if ($LASTEXITCODE -ne 0) { Write-Fail "Python nao encontrado no PATH"; exit 1 }
Write-Ok $pythonVer

Write-Step "FFmpeg..."
ffmpeg -version 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Fail "FFmpeg nao encontrado no PATH"; exit 1 }
Write-Ok "FFmpeg disponivel"

Write-Step "nvidia-smi..."
nvidia-smi | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Fail "Driver NVIDIA nao detectado"; exit 1 }
$gpuInfo = (nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader) | Select-Object -First 1
Write-Ok "GPU: $gpuInfo"

# --- 2. Virtualenv ---
Write-Header "Etapa 2/7 - Criando ambiente virtual (.venv)"
if (Test-Path ".venv") {
    Write-Step ".venv ja existe, reutilizando"
} else {
    python -m venv .venv
    Write-Ok ".venv criado"
}

Write-Step "Ativando .venv..."
& .\.venv\Scripts\Activate.ps1
Write-Ok "Virtualenv ativo"

# --- 3. pip ---
Write-Header "Etapa 3/7 - Atualizando pip"
python -m pip install --upgrade pip setuptools wheel
Write-Ok "pip atualizado"

# --- 4. PyTorch com CUDA 12.1 ---
Write-Header "Etapa 4/7 - Instalando PyTorch com CUDA 12.1 (~2.5 GB, aguarde)"
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
Write-Ok "PyTorch instalado"

# --- 5. Requirements ---
Write-Header "Etapa 5/7 - Instalando dependencias do projeto"
pip install -r requirements.txt
Write-Ok "Dependencias instaladas"

# --- 6. Modelos ---
Write-Header "Etapa 6/7 - Baixando modelos de super-resolution"
python scripts/download_models.py
Write-Ok "Modelos prontos"

# --- 7. Validacao ---
Write-Header "Etapa 7/7 - Validando CUDA no PyTorch"
$pyValidate = @"
import torch
print('PyTorch:', torch.__version__)
print('CUDA disponivel:', torch.cuda.is_available())
if torch.cuda.is_available():
    print('CUDA versao:', torch.version.cuda)
    print('GPU:', torch.cuda.get_device_name(0))
    vram = torch.cuda.get_device_properties(0).total_memory / 1e9
    print(f'VRAM: {vram:.1f} GB')
    x = torch.randn(1, 3, 1080, 1920, device='cuda')
    print('Tensor 1080p na GPU:', tuple(x.shape))
    print('>>> Setup validado com sucesso <<<')
else:
    raise SystemExit('CUDA nao disponivel')
"@
python -c $pyValidate
if ($LASTEXITCODE -ne 0) { Write-Fail "Validacao CUDA falhou"; exit 1 }

# --- Final ---
Write-Header "Setup completo!"
Write-Host ""
Write-Host "Proximos passos:" -ForegroundColor Green
Write-Host "  1. Ative o venv:  " -NoNewline; Write-Host ".\.venv\Scripts\Activate.ps1" -ForegroundColor Cyan
Write-Host "  2. Copie o .env:  " -NoNewline; Write-Host "Copy-Item .env.example .env" -ForegroundColor Cyan
Write-Host "  3. Rode a UI:     " -NoNewline; Write-Host "streamlit run app.py" -ForegroundColor Cyan
Write-Host ""
