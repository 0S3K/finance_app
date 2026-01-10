param(
  [switch]$OneFile = $false,
  [string]$Name = "FinanceApp",
  [string]$Entry = "app.py"
)

$ErrorActionPreference = "Stop"

Write-Host "== Build $Name =="

# 1) Ir para a pasta do script (raiz do projeto)
Set-Location -Path $PSScriptRoot

# 2) Criar/usar venv
if (!(Test-Path ".venv")) {
  Write-Host "Criando venv..."
  py -m venv .venv
}

# 3) Ativar venv
Write-Host "Ativando venv..."
& ".\.venv\Scripts\Activate.ps1"

# 4) Atualizar pip e instalar deps
Write-Host "Atualizando pip..."
py -m pip install --upgrade pip

if (Test-Path ".\requirements.txt") {
  Write-Host "Instalando requirements.txt..."
  py -m pip install -r .\requirements.txt
} else {
  Write-Host "requirements.txt não encontrado. Instalando PyInstaller..."
  py -m pip install pyinstaller
}

# 5) Limpar builds antigos
if (Test-Path ".\build") { Remove-Item ".\build" -Recurse -Force }
if (Test-Path ".\dist")  { Remove-Item ".\dist"  -Recurse -Force }
if (Test-Path ".\$Name.spec") { Remove-Item ".\$Name.spec" -Force }

# 6) Montar comando do PyInstaller
$baseArgs = @(
  "--noconfirm",
  "--clean",
  "--windowed",
  "--name", $Name
)

# Se você tiver ícone .ico, descomente e coloque o caminho:
# $baseArgs += @("--icon", "assets\app.ico")

# Se você tiver assets (imagens, etc), adicione como --add-data (Windows usa ;):
# $baseArgs += @("--add-data", "assets;assets")

if ($OneFile) {
  Write-Host "Modo: ONEFILE"
  $baseArgs += "--onefile"
} else {
  Write-Host "Modo: ONEDIR (recomendado)"
}

Write-Host "Rodando PyInstaller..."
py -m PyInstaller @baseArgs $Entry

Write-Host ""
Write-Host "Build finalizado!"
if ($OneFile) {
  Write-Host "=> EXE: dist\$Name.exe"
} else {
  Write-Host "=> EXE: dist\$Name\$Name.exe"
}