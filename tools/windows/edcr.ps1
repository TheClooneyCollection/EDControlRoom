param(
    [ValidateSet('serve', 'connect', 'lan', 'local', 'hub', 'peer')]
    [string]$Mode = 'lan'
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
if (-not (Test-CommandPath $self.CommandLine $script)) {
    Start-Process -FilePath $self.ExecutablePath -ArgumentList @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$script`"", '-Mode', $Mode
    ) -WorkingDirectory $repo
    return
}

function Stop-Child($child) {
    if ($null -ne $child -and -not $child.HasExited) {
        # Kill only this child and its descendants, including uv's Python process.
        & taskkill.exe /PID $child.Id /T /F | Out-Null
    }
}

# Paths are full argument matches, so a similarly named checkout is not selected.
Get-CimInstance Win32_Process | Where-Object {
    $_.ProcessId -ne $PID -and (
        ($_.Name -in @('powershell.exe', 'pwsh.exe') -and
            (Test-CommandPath $_.CommandLine $script)) -or
        ($_.Name -match '^(python(?:w|[0-9.]*)?|uv)\.exe$' -and
            (Test-CommandPath $_.CommandLine $controlRoom))
    )
} | ForEach-Object {
    & taskkill.exe /PID $_.ProcessId /T /F | Out-Null
}

$Host.UI.RawUI.WindowTitle = "EDCR $Mode"
Push-Location $repo
$child = $null
try {
    do {
        try {
            $before = & git rev-parse HEAD
            if ($LASTEXITCODE -ne 0) { throw 'Cannot read the current Git revision.' }
            & git pull --ff-only
            if ($LASTEXITCODE -ne 0) { throw 'Pull failed; fix Git before retrying.' }
            $after = & git rev-parse HEAD
            if ($LASTEXITCODE -ne 0) { throw 'Cannot read the updated Git revision.' }
            $changed = & git diff --name-only $before $after -- uv.lock
            if ($LASTEXITCODE -ne 0) { throw 'Cannot check uv.lock changes.' }
            if ($changed) {
                & uv sync
                if ($LASTEXITCODE -ne 0) { throw 'uv sync failed.' }
            }
            # A separate console keeps the app's input apart from our R/Q keys.
            # Use the absolute equivalent of .\control_room.py for scoped cleanup.
            $child = Start-Process -FilePath 'uv' -ArgumentList @(
                'run', "`"$controlRoom`"", $Mode
            ) -WorkingDirectory $repo -PassThru
        }
        catch {
            Write-Warning $_.Exception.Message
        }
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
