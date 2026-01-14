Write-Host "======================================="
Write-Host " INSTALANDO SERVIDOR + CLIENT "
Write-Host "======================================="

# SERVER
cd .\finance_server
.\install_server.ps1

# CLIENT
cd ..\client
.\install_client.ps1

Write-Host "======================================="
Write-Host " ✅ TODAS AS DEPENDÊNCIAS INSTALADAS "
Write-Host "======================================="