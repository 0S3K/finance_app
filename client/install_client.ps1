Write-Host "======================================="
Write-Host " Instalando dependências do CLIENTE "
Write-Host "======================================="

# Verifica Python
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "❌ Python não encontrado. Instale Python 3.11+"
    exit 1
}

Write-Host "✅ Python encontrado"

# Cria venv se não existir
if (-not (Test-Path ".venv")) {
    Write-Host "🔧 Criando ambiente virtual..."
    python -m venv .venv
}

# Ativa venv
. .\.venv\Scripts\activate

# Atualiza pip
python -m pip install --upgrade pip

# Instala dependências
if (Test-Path "requirements.txt") {
    pip install -r requirements.txt
} else {
    pip install requests python-dotenv
}

Write-Host "✅ Dependências do client instaladas com sucesso!"