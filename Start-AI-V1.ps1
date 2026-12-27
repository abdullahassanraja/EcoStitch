$ErrorActionPreference = 'Stop'
$aiRoot = $PSScriptRoot
$aiPython = Join-Path $aiRoot '.venv/Scripts/python.exe'
$aiLogs = Join-Path $aiRoot 'docs/runtime'
if (-not (Test-Path -LiteralPath $aiPython)) { throw 'Create .venv and install requirements-sprint0.lock.txt first.' }
if (-not (Test-Path -LiteralPath (Join-Path $aiRoot '.env'))) { throw 'Copy .env.ai-v1.example to .env first.' }
New-Item -ItemType Directory -Path $aiLogs -Force | Out-Null

# Do not reuse or stop an unrelated process on either port.
$aiListeners = [Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()
if ($aiListeners.Port -contains 8001 -or $aiListeners.Port -contains 8081) {
    throw 'AI V1 port 8001 or 8081 is already in use. Check the running application before starting another instance.'
}
$env:ECOSTITCH_DATA_DIR = Join-Path $aiRoot 'data'
$env:U2NET_HOME = Join-Path $aiRoot 'models/rembg'
$env:PYTHONDONTWRITEBYTECODE = '1'
$aiApi = Start-Process -FilePath $aiPython -ArgumentList @('-u','-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8001') -WorkingDirectory $aiRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $aiLogs 'ai-api.stdout.log') -RedirectStandardError (Join-Path $aiLogs 'ai-api.stderr.log')
$aiWeb = Start-Process -FilePath $aiPython -ArgumentList @('-u','-m','http.server','8081','--bind','127.0.0.1','--directory','web') -WorkingDirectory $aiRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $aiLogs 'ai-web.stdout.log') -RedirectStandardError (Join-Path $aiLogs 'ai-web.stderr.log')
@{ api = $aiApi.Id; web = $aiWeb.Id; root = $aiRoot } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $aiLogs 'ai-processes.json')
for ($aiAttempt = 0; $aiAttempt -lt 180; $aiAttempt++) {
    if ($aiApi.HasExited -or $aiWeb.HasExited) { throw 'AI V1 startup failed; inspect docs/runtime/ai-*.stderr.log.' }
    try {
        $aiHealth = Invoke-RestMethod 'http://127.0.0.1:8001/health' -TimeoutSec 2
        $aiPage = Invoke-WebRequest 'http://127.0.0.1:8081/' -TimeoutSec 2
        if ($aiHealth.status -eq 'healthy' -and $aiPage.StatusCode -eq 200) {
            Write-Host 'AI V1 web: http://127.0.0.1:8081/ | API: http://127.0.0.1:8001/'
            return
        }
    } catch { Start-Sleep -Milliseconds 500 }
}
throw 'AI V1 startup timed out; inspect docs/runtime/ai-*.stderr.log.'
