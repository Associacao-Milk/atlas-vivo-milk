param(
    [string]$Root = "C:\Users\Utilizador\MILK_AI_STATE_CANONICO",
    [string]$PythonExe = "C:\Users\Utilizador\miniconda3\python.exe",
    [string]$ReceiptDir = "",
    [int]$Port = 8000
)
$ErrorActionPreference = "Continue"
$Root = [IO.Path]::GetFullPath($Root)
if ([string]::IsNullOrWhiteSpace($ReceiptDir)) {
    $ReceiptDir = Join-Path $Root "_MILK_RECOVERY_RECEIPTS"
}
$stopSignal = Join-Path $ReceiptDir "STOP_SERVER"
$statePath = Join-Path $ReceiptDir "SERVER_SUPERVISOR_STATE.json"
$env:MILK_CANONICAL_ROOT = $Root
$env:PYTHONPATH = (@(
    (Join-Path $Root ".milk_runtime"),
    (Join-Path $Root "src"),
    (Join-Path $Root "lib"),
    $Root
) -join [IO.Path]::PathSeparator)

$restartCount = 0
while (-not (Test-Path -LiteralPath $stopSignal)) {
    $stamp = Get-Date -Format "yyyyMMdd_HHmmss"
    $stdout = Join-Path $ReceiptDir "SERVER_${stamp}.out.log"
    $stderr = Join-Path $ReceiptDir "SERVER_${stamp}.err.log"
    try {
        $child = Start-Process -FilePath $PythonExe -ArgumentList @(
            "-m", "uvicorn", "milk_canonical_app:app",
            "--host", "127.0.0.1", "--port", [string]$Port
        ) -WorkingDirectory $Root -WindowStyle Hidden `
          -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
        [ordered]@{
            status = "RUNNING"
            supervisor_pid = $PID
            server_pid = $child.Id
            started_at = (Get-Date).ToString("o")
            restart_count = $restartCount
            python = $PythonExe
            url = "http://127.0.0.1:$Port/"
        } | ConvertTo-Json | Set-Content -LiteralPath $statePath -Encoding utf8
        while (-not $child.HasExited) {
            if (Test-Path -LiteralPath $stopSignal) {
                Stop-Process -Id $child.Id -Force -ErrorAction SilentlyContinue
                break
            }
            Start-Sleep -Seconds 2
            $child.Refresh()
        }
    } catch {
        [ordered]@{
            status = "RESTART_PENDING"
            supervisor_pid = $PID
            at = (Get-Date).ToString("o")
            restart_count = $restartCount
            error = $_.Exception.Message
        } | ConvertTo-Json | Set-Content -LiteralPath $statePath -Encoding utf8
    }
    if (-not (Test-Path -LiteralPath $stopSignal)) {
        $restartCount++
        Start-Sleep -Seconds 2
    }
}
[ordered]@{
    status = "STOPPED"
    supervisor_pid = $PID
    stopped_at = (Get-Date).ToString("o")
    restart_count = $restartCount
} | ConvertTo-Json | Set-Content -LiteralPath $statePath -Encoding utf8
