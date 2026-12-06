$ErrorActionPreference="Stop"
$Root="C:\Users\Utilizador\MILK_AI_STATE_CANONICO"
$Py="C:\Users\Utilizador\miniconda3\python.exe"
$env:PYTHONPATH="$Root\src;$Root"
$LogDir="$Root\data\continuous_quality_sentinel_v1"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$Log=Join-Path $LogDir "SCHEDULED_RUN.log"
$StageTimeoutSeconds=90

function Write-Log([string]$Message) {
    $Stamp=(Get-Date).ToString("o")
    Add-Content -LiteralPath $Log -Value "[$Stamp] $Message" -Encoding UTF8
}

function Invoke-MilkStage([string]$Module,[string]$StageName) {
    $StdOut=Join-Path $env:TEMP ("MILK_"+$StageName+"_"+[guid]::NewGuid().ToString("N")+".out")
    $StdErr=Join-Path $env:TEMP ("MILK_"+$StageName+"_"+[guid]::NewGuid().ToString("N")+".err")
    try {
        Write-Log ($StageName+"_START")
        $p=Start-Process -FilePath $Py -ArgumentList @("-m",$Module) -PassThru -WindowStyle Hidden -RedirectStandardOutput $StdOut -RedirectStandardError $StdErr
        $deadline=(Get-Date).AddSeconds($StageTimeoutSeconds)
        while(-not $p.HasExited -and (Get-Date) -lt $deadline) {
            Start-Sleep -Milliseconds 500
            $p.Refresh()
        }
        if(-not $p.HasExited) {
            & taskkill.exe /PID $p.Id /T /F | Out-Null
            Write-Log ($StageName+"_TIMEOUT")
            return 124
        }
        if(Test-Path $StdOut) {
            Get-Content -LiteralPath $StdOut -ErrorAction SilentlyContinue | Add-Content -LiteralPath $Log -Encoding UTF8
        }
        if(Test-Path $StdErr) {
            Get-Content -LiteralPath $StdErr -ErrorAction SilentlyContinue | Add-Content -LiteralPath $Log -Encoding UTF8
        }
        Write-Log ($StageName+"_EXIT="+$p.ExitCode)
        return [int]$p.ExitCode
    }
    finally {
        Remove-Item -LiteralPath $StdOut,$StdErr -Force -ErrorAction SilentlyContinue
    }
}

$MutexName="Global\MILK_ContinuousQualitySentinel"
$Mutex=New-Object System.Threading.Mutex($false,$MutexName)
$Acquired=$false
try {
    try {
        $Acquired=$Mutex.WaitOne(0,$false)
    } catch [System.Threading.AbandonedMutexException] {
        $Acquired=$true
    }
    if(-not $Acquired) {
        exit 0
    }

    # Existing sentinel: fail closed before workload; next scheduled cycle re-evaluates.
    function Test-MilkResourceHeadroom([long]$FreeDiskBytes,[long]$FreeRamBytes) {
        return ($FreeDiskBytes -ge 20GB -and $FreeRamBytes -ge 2GB)
    }
    try {
        $diskFree=[long](Get-PSDrive C -ErrorAction Stop).Free
        $ramFree=[long](Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).FreePhysicalMemory * 1KB
        if(-not (Test-MilkResourceHeadroom $diskFree $ramFree)) {
            Write-Log ("CYCLE_DEFERRED_RESOURCE_HEADROOM disk_free_bytes="+$diskFree+" ram_free_bytes="+$ramFree)
            exit 75
        }
    } catch {
        Write-Log "CYCLE_DEFERRED_RESOURCE_SENSOR_UNAVAILABLE"
        exit 75
    }
    Write-Log "CYCLE_START"

    $Code=Invoke-MilkStage "milk_ai.continuous_quality_sentinel_v1" "SENTINEL"
    if($Code -ne 0) {
        Write-Log ("CYCLE_EXIT="+$Code)
        exit $Code
    }

    $Code=Invoke-MilkStage "milk_ai.cognitive_federation_fabric_v1" "FEDERATION"
    if($Code -ne 0) {
        Write-Log ("CYCLE_EXIT="+$Code)
        exit $Code
    }

    Write-Log "CYCLE_EXIT=0"
    exit 0
}
finally {
    if($Acquired) {
        try { $Mutex.ReleaseMutex() } catch {}
    }
    $Mutex.Dispose()
}
