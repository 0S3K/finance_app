Write-Host "======================================="
Write-Host " Instalando dependências do SERVIDOR "
Write-Host "======================================="

# Verifica se Docker está instalado
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host "❌ Docker não encontrado. Instale o Docker Desktop."
    exit 1
}

# Verifica se Docker está rodando
try {
    docker info | Out-Null
} catch {
    Write-Host "❌ Docker não está rodando. Abra o Docker Desktop."
    exit 1
}

Write-Host "✅ Docker OK"

# Builda e baixa tudo
docker compose build

Write-Host "✅ Dependências do servidor baixadas com sucesso!"