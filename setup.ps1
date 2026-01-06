param(
  [string]$VenvName = ".venv",
  [string]$Python = "python"
)

$ErrorActionPreference = "Stop"

Write-Host "==> Setup Python venv + deps" -ForegroundColor Cyan

# Ir para a pasta do script (raiz do projeto)
Set-Location -Path $PSScriptRoot

# Criar venv se não existir
if (!(Test-Path $VenvName)) {
  Write-Host "==> Criando venv: $VenvName" -ForegroundColor Yellow
  & $Python -m venv $VenvName
}

# Ativar venv
$activate = Join-Path $VenvName "Scripts\Activate.ps1"
if (!(Test-Path $activate)) {
  throw "Não achei o Activate.ps1 em: $activate (venv quebrada?)"
}

Write-Host "==> Ativando venv" -ForegroundColor Yellow
. $activate

# Atualizar pip/setuptools/wheel
Write-Host "==> Atualizando pip/setuptools/wheel" -ForegroundColor Yellow
python -m pip install --upgrade pip setuptools wheel

# Criar requirements.txt se não existir (hoje não precisa de nada, mas deixa pronto p/ futuras libs)
$req = "requirements.txt"
if (!(Test-Path $req)) {
  Write-Host "==> Criando requirements.txt (vazio/placeholder)" -ForegroundColor Yellow
  @"
# Dependências futuras (exemplos):
# bcrypt
# sqlalchemy
# pandas
# matplotlib
"@ | Out-File -Encoding utf8 $req
}

# Instalar requirements (se tiver libs)
Write-Host "==> Instalando requirements.txt (se houver pacotes)" -ForegroundColor Yellow
python -m pip install -r $req

Write-Host ""
Write-Host "==> OK! Para rodar:" -ForegroundColor Green
Write-Host "   1) .\$VenvName\Scripts\Activate.ps1"
Write-Host "   2) python .\finance_app\app.py"
