param(
    [int]$Port = 8765
)

$ErrorActionPreference = "Stop"
$Root = "C:\Users\Utilizador\MILK_AI_STATE_CANONICO"

Set-Location -LiteralPath $Root

chcp 65001 > $null
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONPATH = Join-Path $Root "src"

python `
    (Join-Path $Root "scripts\MILK_ATLAS_VISUAL_SERVER.py") `
    --root $Root `
    --port $Port
