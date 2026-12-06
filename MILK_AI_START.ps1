$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$env:MILK_CANONICAL_ROOT = $root
$paths = @(
    (Join-Path $root ".milk_runtime"),
    (Join-Path $root "src"),
    (Join-Path $root "lib"),
    $root
)
$env:PYTHONPATH = ($paths -join [IO.Path]::PathSeparator)
$python = if (Test-Path "C:\Users\Utilizador\miniconda3\python.exe") { "C:\Users\Utilizador\miniconda3\python.exe" } else { "python" }

& $python -m milk_ai --state-dir (Join-Path $root "state") health
if ($LASTEXITCODE -ne 0) {
    throw "A prova canónica falhou; o servidor não foi iniciado."
}

Remove-Item -LiteralPath (Join-Path $root "_MILK_RECOVERY_RECEIPTS\STOP_ECOSYSTEM") -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath (Join-Path $root "_MILK_RECOVERY_RECEIPTS\STOP_SERVER") -Force -ErrorAction SilentlyContinue
& $python (Join-Path $root "MILK_SERVER_SUPERVISOR.py")
exit $LASTEXITCODE
