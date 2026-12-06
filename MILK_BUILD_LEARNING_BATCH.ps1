param(
    [string]$Source = ""
)

$ErrorActionPreference = "Stop"

$Root = "C:\Users\Utilizador\MILK_AI_STATE_CANONICO"

$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"

$Builder = Join-Path $Root "tools\milk_build_learning_batch.py"

if (!(Test-Path -LiteralPath $Builder)) {
    throw "MILK learning batch builder not found."
}

if ([string]::IsNullOrWhiteSpace($Source)) {
    python $Builder
}
else {
    python $Builder --source $Source
}

if ($LASTEXITCODE -ne 0) {
    throw "MILK learning batch build failed."
}