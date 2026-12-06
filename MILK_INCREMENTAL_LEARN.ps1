param(
    [Parameter(Mandatory=$true)]
    [string]$NewData
)

$ErrorActionPreference = "Stop"

$Root = "C:\Users\Utilizador\MILK_AI_STATE_CANONICO"

$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONPATH = Join-Path $Root "src"

$Trainer = Join-Path $Root "tools\milk_continual_learning.py"

if (!(Test-Path -LiteralPath $Trainer)) {
    throw "MILK continual-learning trainer not found."
}

if (!(Test-Path -LiteralPath $NewData)) {
    throw "New training dataset not found: $NewData"
}

python $Trainer --new-data $NewData

if ($LASTEXITCODE -ne 0) {
    throw "MILK continual learning failed."
}