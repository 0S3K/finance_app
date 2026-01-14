$ErrorActionPreference = "Stop"

# Pasta onde está o docker-compose.yml
$ProjectDir = "C:\Estudos\Pessoal\planilhaFinanceira\finance_app\finance_server"

# Espera o Docker ficar pronto (até 120s)
$max = 60
for ($i=0; $i -lt $max; $i++) {
    try {
        docker info | Out-Null
        break
    } catch {
        Start-Sleep -Seconds 2
    }
}

Set-Location $ProjectDir

# Sobe os containers
docker compose up -d