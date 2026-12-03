$ErrorActionPreference = 'Stop'
$taskRoot = $PSScriptRoot
$taskPython = Join-Path $taskRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $taskPython)) { throw 'Project Python environment is missing. Create .venv and install requirements.txt first.' }
$taskLogs = Join-Path $taskRoot 'docs/runtime'
New-Item -ItemType Directory -Path $taskLogs -Force | Out-Null

function Test-AppEndpoint([string]$taskUrl) {
    try { return (Invoke-WebRequest -Uri $taskUrl -TimeoutSec 2).StatusCode -eq 200 } catch { return $false }
}

if (-not (Test-AppEndpoint 'http://127.0.0.1:8000/health')) {
    Start-Process -FilePath $taskPython -ArgumentList @('-u','-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000') -WorkingDirectory $taskRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $taskLogs 'api.stdout.log') -RedirectStandardError (Join-Path $taskLogs 'api.stderr.log') | Out-Null
}
if (-not (Test-AppEndpoint 'http://127.0.0.1:8080/')) {
    Start-Process -FilePath $taskPython -ArgumentList @('-u','-m','http.server','8080','--bind','127.0.0.1','--directory','web') -WorkingDirectory $taskRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $taskLogs 'web.stdout.log') -RedirectStandardError (Join-Path $taskLogs 'web.stderr.log') | Out-Null
}
for ($taskAttempt = 0; $taskAttempt -lt 30; $taskAttempt++) {
    if ((Test-AppEndpoint 'http://127.0.0.1:8000/health') -and (Test-AppEndpoint 'http://127.0.0.1:8080/')) {
        $taskHealth = Invoke-RestMethod 'http://127.0.0.1:8000/health' -TimeoutSec 2
        if ($taskHealth.database -ne 'sqlite') { throw 'Port 8000 is running an older backend. Stop that process and run this script again.' }
        Write-Host 'EcoStitch is running: http://127.0.0.1:8080/' -ForegroundColor Green
        Write-Host 'SQLite database and images: data/'
        return
    }
    Start-Sleep -Milliseconds 300
}
throw 'App startup failed. Inspect docs/runtime/api.stderr.log and web.stderr.log.'
