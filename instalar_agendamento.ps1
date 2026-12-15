# Registra as tarefas do Windows:
#   - "Vagas15 - Atualizar": todos os dias as 01:00, 12:00 e 18:00
#   - "Vagas15 - Site": inicia o site local (porta 8787) junto com o login
# Rode com:  powershell -ExecutionPolicy Bypass -File instalar_agendamento.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $root ".venv\Scripts\python.exe"
$pythonw = Join-Path $root ".venv\Scripts\pythonw.exe"
$updateScript = Join-Path $root "atualizar.py"
$serverScript = Join-Path $root "servidor.py"

if (-not (Test-Path $pythonw)) {
    throw "Nao encontrei $pythonw. Crie a .venv e instale requirements.txt primeiro."
}

$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited

$updateTask = "Vagas15 - Atualizar"
$siteTask = "Vagas15 - Site"

# ---------- Tarefa de atualizacao: 01:00, 12:00 e 18:00 ----------
$updateAction = New-ScheduledTaskAction `
    -Execute $pythonw `
    -Argument "`"$updateScript`"" `
    -WorkingDirectory $root

$triggers = @(
    (New-ScheduledTaskTrigger -Daily -At "01:00"),
    (New-ScheduledTaskTrigger -Daily -At "12:00"),
    (New-ScheduledTaskTrigger -Daily -At "18:00")
)

$updateSettings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -MultipleInstances IgnoreNew `
    -ExecutionTimeLimit (New-TimeSpan -Hours 2)

Register-ScheduledTask `
    -TaskName $updateTask `
    -Action $updateAction `
    -Trigger $triggers `
    -Settings $updateSettings `
    -Principal $principal `
    -Description "Atualiza as vagas de Jovem Aprendiz (Ponta Grossa + home office) todo dia as 01:00, 12:00 e 18:00." `
    -Force | Out-Null

# ---------- Tarefa do site: inicia junto com o login ----------
# encerra uma instancia antiga do site, se existir
Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.ExecutablePath -eq $pythonw -and $_.CommandLine -like "*servidor.py*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

$serverAction = New-ScheduledTaskAction `
    -Execute $pythonw `
    -Argument "`"$serverScript`" --host 0.0.0.0 --port 8787" `
    -WorkingDirectory $root

$logon = New-ScheduledTaskTrigger -AtLogOn -User $user
$logon.Delay = "PT20S"

$siteSettings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -MultipleInstances IgnoreNew `
    -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 1)

Register-ScheduledTask `
    -TaskName $siteTask `
    -Action $serverAction `
    -Trigger $logon `
    -Settings $siteSettings `
    -Principal $principal `
    -Description "Site local das vagas 15 (http://localhost:8787)." `
    -Force | Out-Null

# ja sobe o site agora
Start-ScheduledTask -TaskName $siteTask
Start-Sleep -Seconds 3

$ok = $false
try {
    $r = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:8787/saude" -TimeoutSec 10
    $ok = ($r.StatusCode -eq 200)
} catch { $ok = $false }

Write-Host ""
Write-Host "Tarefas registradas:" -ForegroundColor Green
Write-Host "  - $updateTask : todos os dias as 01:00, 12:00 e 18:00"
Write-Host "  - $siteTask   : ao fazer login (e ja iniciada agora)"
Write-Host ""
if ($ok) {
    Write-Host "Site respondendo em http://localhost:8787" -ForegroundColor Green
} else {
    Write-Host "O site ainda nao respondeu em http://localhost:8787. Veja logs\servidor.log" -ForegroundColor Yellow
}
Write-Host "Para testar uma atualizacao agora: .\atualizar_agora.bat"
Write-Host "Para remover tudo: powershell -ExecutionPolicy Bypass -File desinstalar_agendamento.ps1"
