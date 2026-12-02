param(
    [ValidateSet('serve', 'lan', 'local', 'hub', 'peer')]
    [string]$Mode = 'lan',
    [Parameter(DontShow)]
    [switch]$Relaunched
)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$script = Join-Path $repo 'tools\windows\edcr.ps1'
$controlRoom = Join-Path $repo 'control_room.py'

function Test-CommandPath($commandLine, $path) {
    return $commandLine -match ('(?i)(?:^|[\s"])' + [regex]::Escape($path) + '(?=[\s"]|$)')
}

# Canonicalize relative -File invocations so the next launcher can identify us.
$self = Get-CimInstance Win32_Process -Filter "ProcessId = $PID"
if (-not $Relaunched) {
    Start-Process -FilePath $self.ExecutablePath -ArgumentList @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$script`"", '-Mode', $Mode, '-Relaunched'
    ) -WorkingDirectory $repo
    return
}

function Stop-Child($child) {
    if ($null -ne $child -and -not $child.HasExited) {
        # Kill only this child and its descendants, including uv's Python process.
        $ErrorActionPreference = 'Continue'
        & taskkill.exe /PID $child.Id /T /F | Out-Null
        if ($LASTEXITCODE -ne 0) { Write-Warning 'Could not stop the child process tree.' }
        Start-Sleep -Milliseconds 500
    }
}

# Paths are full argument matches, so a similarly named checkout is not selected.
Get-CimInstance Win32_Process | Where-Object {
    $_.ProcessId -notin @($PID, $self.ParentProcessId) -and (
        ($_.Name -in @('powershell.exe', 'pwsh.exe') -and
            (Test-CommandPath $_.CommandLine $script)) -or
        ($_.Name -match '^(python(?:w|[0-9.]*)?|uv)\.exe$' -and
            (Test-CommandPath $_.CommandLine $controlRoom))
    )
} | ForEach-Object {
    $ErrorActionPreference = 'Continue'
    & taskkill.exe /PID $_.ProcessId /T /F | Out-Null
    if ($LASTEXITCODE -ne 0) { Write-Warning 'An older process may already have exited.' }
}
$ErrorActionPreference = 'Stop'
Start-Sleep -Milliseconds 500

$Host.UI.RawUI.WindowTitle = "EDCR $Mode"
Push-Location $repo
$child = $null
try {
    do {
        try {
            # Windows PowerShell can treat native stderr as an error record.
            # Native exit codes, not progress output, decide update success.
            $ErrorActionPreference = 'Continue'
            try {
                $before = & git rev-parse HEAD
                $beforeOk = $LASTEXITCODE -eq 0
                & git pull --ff-only
                if ($LASTEXITCODE -ne 0) {
                    Write-Warning 'Pull failed; starting the current checkout. Fix Git and press R to retry.'
                }
                else {
                    $after = & git rev-parse HEAD
                    $afterOk = $LASTEXITCODE -eq 0
                    if ($beforeOk -and $afterOk) {
                        $changed = & git diff --name-only $before $after -- uv.lock
                        if ($LASTEXITCODE -ne 0) {
                            Write-Warning 'Cannot check uv.lock changes; starting the current checkout.'
                        }
                        elseif ($changed) {
                            & uv sync
                            if ($LASTEXITCODE -ne 0) { throw 'uv sync failed; fix the error and press R to retry.' }
                        }
                    }
                    else {
                        Write-Warning 'Cannot read Git revisions; starting the current checkout.'
                    }
                }
            }
            finally {
                $ErrorActionPreference = 'Stop'
            }
            # A separate console displays the web server URL and logs.
            # Use the absolute equivalent of .\control_room.py for scoped cleanup.
            $child = Start-Process -FilePath 'uv' -ArgumentList @(
                'run', "`"$controlRoom`"", $Mode
            ) -WorkingDirectory $repo -PassThru
            Start-Sleep -Seconds 2
            if ($child.HasExited) {
                Write-Warning "Control Room exited with code $($child.ExitCode). Check configuration/dependencies or run uv run control_room.py $Mode manually for details; press R to retry."
            }
        }
        catch {
            Write-Warning $_.Exception.Message
        }
        Write-Host 'Open the URL printed in the server window in your browser.'
        Write-Host 'R = pull and restart; Q = quit (use this launcher window).'
        do {
            $key = [Console]::ReadKey($true).Key
        } until ($key -in @('R', 'Q'))
        Stop-Child $child
        $child = $null
    } while ($key -eq 'R')
}
finally {
    Stop-Child $child
    Pop-Location
}
