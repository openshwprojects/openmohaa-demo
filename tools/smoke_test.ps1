# Headless smoke test of an assembled game folder: the dedicated server
# (omohaaded.exe) loads every map, runs its level scripts for a few seconds
# and quits. Fails on a missing load, an engine error or a script error.
#
#   powershell -File tools\smoke_test.ps1 [-Game build\game] [-Maps freebase,freebase2]
param(
    [string]$Game = "$PSScriptRoot\..\build\game",
    [string[]]$Maps = @("freebase", "freebase2"),
    [int]$Seconds = 6,
    [int]$Timeout = 90
)
$ErrorActionPreference = "Stop"
$Game = (Resolve-Path $Game).Path
$exe = Join-Path $Game "omohaaded.exe"
if (-not (Test-Path $exe)) { throw "no omohaaded.exe in $Game" }

# private home folder; the engine re-executes configs/omconfig_server.cfg on
# every map load, so networking is switched off there too (no sockets, no
# firewall prompt when run on a desktop)
$homeDir = Join-Path ([IO.Path]::GetTempPath()) ("freebase-smoke-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force (Join-Path $homeDir "main\configs") | Out-Null
Set-Content -Path (Join-Path $homeDir "main\configs\omconfig_server.cfg") -Value 'seta net_enabled "0"' -Encoding Ascii

$bad = @('^~^~^', 'Script Error', 'ERROR:', 'Couldn''t load', 'Couldn''t find', 'not found in pak', 'Bad model')
$failed = $false
foreach ($map in $Maps) {
    $mapFailed = $false
    $log = Join-Path $homeDir "main\qconsole.log"
    Remove-Item $log -ErrorAction SilentlyContinue
    $argList = "+set fs_homepath `"$homeDir`" +set net_enabled 0 +set sv_gamespy 0 +set logfile 2 +set developer 1 " +
               "+set sv_maxclients 1 +set g_gametype 0 +map $map +wait $($Seconds * 1000) +quit"
    $p = Start-Process -FilePath $exe -ArgumentList $argList -WorkingDirectory $Game -PassThru -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $homeDir "$map.out") -RedirectStandardError (Join-Path $homeDir "$map.err")
    if (-not $p.WaitForExit($Timeout * 1000)) {
        $p.Kill()
        Write-Host "[$map] FAIL: server did not quit within $Timeout s"
        $mapFailed = $true
    }
    $text = if (Test-Path $log) { Get-Content $log -Raw } else { "" }
    if ($text -notmatch "Server: $map\b" -or $text -notmatch "Server Initialization Complete") {
        Write-Host "[$map] FAIL: map did not load"
        $mapFailed = $true
    }
    $hits = $text -split "`n" | Where-Object { $line = $_; $bad | Where-Object { $line.Contains($_) } }
    foreach ($h in $hits) { Write-Host "[$map] problem: $($h.Trim())"; $mapFailed = $true }
    $init = ($text -split "`n" | Where-Object { $_ -match "Server Initialization Complete" } | Select-Object -First 1)
    Write-Host "[$map] $(if ($init) { $init.Trim() } else { 'no server init line' })"
    if ($mapFailed) {
        $failed = $true
        Write-Host "---- $map console (tail) ----"
        ($text -split "`n" | Select-Object -Last 60) -join "`n" | Write-Host
    }
}
Remove-Item -Recurse -Force $homeDir -ErrorAction SilentlyContinue
if ($failed) { Write-Host "SMOKE TEST FAILED"; exit 1 }
Write-Host "SMOKE TEST OK ($($Maps -join ', '))"
