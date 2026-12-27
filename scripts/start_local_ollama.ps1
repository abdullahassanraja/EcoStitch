param([string]$Root='E:\EcoStitch-local')
$ErrorActionPreference='Stop'
$binary=Join-Path $Root 'ollama/ollama.exe'
if(!(Test-Path -LiteralPath $binary)){throw "Install official Ollama into $Root\ollama first"}
New-Item -ItemType Directory -Force -Path (Join-Path $Root 'models'),(Join-Path $Root 'temp'),(Join-Path $Root 'logs') | Out-Null
# Process-local settings: no Python environment, system PATH or original app changes.
$env:OLLAMA_MODELS=Join-Path $Root 'models'
$env:OLLAMA_HOST='127.0.0.1:11434'
$env:OLLAMA_NO_CLOUD='1'
$env:OLLAMA_NUM_PARALLEL='1'
$env:OLLAMA_MAX_LOADED_MODELS='1'
$env:OLLAMA_CONTEXT_LENGTH='2048'
$env:OLLAMA_KEEP_ALIVE='0'
$env:TEMP=Join-Path $Root 'temp';$env:TMP=$env:TEMP
try{Invoke-RestMethod http://127.0.0.1:11434/api/version -TimeoutSec 2 | Out-Null;Write-Output 'Ollama is already running';return}catch{}
$server=Start-Process -FilePath $binary -ArgumentList 'serve' -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $Root 'logs/server.stdout.log') -RedirectStandardError (Join-Path $Root 'logs/server.stderr.log')
Write-Output "Local-only Ollama started: $($server.Id); models and temporary files: $Root"
