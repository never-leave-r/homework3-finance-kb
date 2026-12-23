param([switch]$Check)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$candidates = @(
'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1221-1159-0_26.1221.1159.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe',
'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1218-836-0_26.1218.836.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe',
'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1209-891-0_26.1209.891.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe',
'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1208-852-0_26.1208.852.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe'
)
$pythonForTask = $candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $pythonForTask) { $pythonForTask = (Get-Command python -ErrorAction Stop).Source }
& $pythonForTask -c "import sys; assert sys.version_info >= (3,10), 'Python 3.10 or newer is required'; from finance_kb import BM25; m=BM25(); assert len(m.chunks)>0; print('Ready: %d indexed chunks' % len(m.chunks))"
if ($LASTEXITCODE -ne 0) { throw 'Startup check failed. Please copy the error message.' }
if ($Check) { exit 0 }
Write-Host 'Open http://127.0.0.1:8765 in your browser. Keep this window open.'
Write-Host 'Press Ctrl+C to stop.'
& $pythonForTask finance_kb.py serve