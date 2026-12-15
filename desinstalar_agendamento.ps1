# Remove as tarefas "Vagas15 - Atualizar" e "Vagas15 - Site" e para o site local.
$ErrorActionPreference = "SilentlyContinue"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonw = Join-Path $root ".venv\Scripts\pythonw.exe"

Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" |
    Where-Object { $_.ExecutablePath -eq $pythonw -and $_.CommandLine -like "*servidor.py*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force }

Unregister-ScheduledTask -TaskName "Vagas15 - Atualizar" -Confirm:$false
Unregister-ScheduledTask -TaskName "Vagas15 - Site" -Confirm:$false

Write-Host "Tarefas removidas e site encerrado." -ForegroundColor Green
Write-Host "O projeto e os dados em saida\ continuam intactos."
