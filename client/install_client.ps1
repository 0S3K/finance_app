# install_client.ps1
$ErrorActionPreference = "Stop"
chcp 65001 > $null

Set-Location $PSScriptRoot

Write-Host "📦 Criando/ativando venv..."
if (-not (Test-Path ".venv")) {
  py -m venv .venv
}

.\.venv\Scripts\Activate.ps1

Write-Host "⬆️ Atualizando pip..."
python -m pip install --upgrade pip

Write-Host "📥 Instalando dependências..."
pip install -r requirements.txt

Write-Host "✅ Dependências do client instaladas com sucesso!"
Write-Host "🚀 Para rodar: python app_client.py"