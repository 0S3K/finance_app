$ErrorActionPreference = "Continue"

$ProjectDir = "C:\Estudos\Pessoal\planilhaFinanceira\finance_app\finance_server"
$LogDir = Join-Path $ProjectDir "logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

$LogFile = Join-Path $LogDir ("autostart_" + (Get-Date -Format "yyyyMMdd_HHmmss") + ".log")

"=== START autostart_finance_server.ps1 ===" | Out-File -FilePath $LogFile -Encoding UTF8
("Time: " + (Get-Date)) | Out-File $LogFile -Append
("User: " + $env:USERNAME) | Out-File $LogFile -Append
("PWD(before): " + (Get-Location)) | Out-File $LogFile -Append

# Use caminho fixo do docker.exe (evita problema de PATH na Tarefa Agendada)
$DockerExe = "C:\Program Files\Docker\Docker\resources\bin\docker.exe"
("DockerExe exists? " + (Test-Path $DockerExe)) | Out-File $LogFile -Append

# Atraso inicial (Docker Desktop ainda está subindo)
Start-Sleep -Seconds 20
"Waited 20s for Docker Desktop." | Out-File $LogFile -Append

# Espera Docker responder (até 180s)
$maxTries = 90
$ok = $false
for ($i=1; $i -le $maxTries; $i++) {
    try {
        & $DockerExe info 2>&1 | Out-File $LogFile -Append
        $ok = $true
        "Docker is ready!" | Out-File $LogFile -Append
        break
    } catch {
        ("Try $i failed: " + $_.Exception.Message) | Out-File $LogFile -Append
        Start-Sleep -Seconds 2
    }
}

if (-not $ok) {
    "ERROR: Docker not ready after waiting. Exiting." | Out-File $LogFile -Append
    exit 1
}

Set-Location $ProjectDir
("PWD(after): " + (Get-Location)) | Out-File $LogFile -Append

"Running: docker compose up -d" | Out-File $LogFile -Append
& $DockerExe compose up -d 2>&1 | Out-File $LogFile -Append

"Running: docker ps" | Out-File $LogFile -Append
& $DockerExe ps 2>&1 | Out-File $LogFile -Append

"Running: docker compose ps" | Out-File $LogFile -Append
& $DockerExe compose ps 2>&1 | Out-File $LogFile -Append

"=== END autostart_finance_server.ps1 ===" | Out-File $LogFile -Append
exit 0
