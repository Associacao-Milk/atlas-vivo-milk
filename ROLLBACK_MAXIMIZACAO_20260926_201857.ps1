$ErrorActionPreference = "Stop"

$Root = "C:\Users\Utilizador\MILK_AI_STATE_CANONICO"
$Backup = "C:\Users\Utilizador\MILK_AI_STATE_CANONICO\_MILK_BACKUPS\MAXIMIZACAO_20260926_201857"

$targets = @(
    "MILK_AI_START.ps1",
    "orquestrador.py",
    "milk_multiaxial.py",
    "milk_fabric.py",
    "src\milk_ai\engine.py"
)

foreach ($t in $targets) {

    $src = Join-Path $Backup $t
    $dst = Join-Path $Root $t

    if (Test-Path $src) {

        $parent = Split-Path -Parent $dst

        if (!(Test-Path $parent)) {
            New-Item -ItemType Directory -Force -Path $parent | Out-Null
        }

        Copy-Item $src $dst -Force
    }
}

Write-Host "Rollback concluido."