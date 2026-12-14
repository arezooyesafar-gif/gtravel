param([switch]$Check)

$ErrorActionPreference = 'Stop'
Import-Module WebAdministration
$site = Get-Website -Name 'new'
$root = [Environment]::ExpandEnvironmentVariables([string]$site.physicalPath)
if ($root.TrimEnd('\') -ine 'C:\inetpub\wwwroot\gtravel' -or $site.applicationPool -ine 'new') {
    throw 'The IIS site or app pool does not match the GTravel installation.'
}
$poolSites = @(Get-Website | Where-Object { $_.applicationPool -ieq 'new' })
$poolApps = @(Get-WebApplication | Where-Object { $_.applicationPool -ieq 'new' })
if (-not $Check -and ($poolSites.Count -ne 1 -or $poolApps.Count -ne 0)) {
    throw 'The target app pool is shared. No files updated.'
}
$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw 'The GTravel Python environment was not found.'
}
$arguments = @('-B', (Join-Path $PSScriptRoot 'install.py'), $root)
if ($Check) { $arguments += '--check' }
$mutex = [Threading.Mutex]::new($false, 'Global\GTravelDestinationInstall')
$locked = $false
try {
    try { $locked = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $locked = $true }
    if (-not $locked) { throw 'Another GTravel update is running. No files updated.' }

    try {
        $ErrorActionPreference = 'Continue'
        & $python @arguments
        $exitCode = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = 'Stop'
    }
    if ($exitCode -ne 0) { throw 'The Nowruz update stopped. Read the message above.' }
    if (-not $Check) {
        Restart-WebAppPool -Name 'new'
        Write-Host 'Open https://arezoosafar.com/all-tour/nowruz'
    }
} finally {
    if ($locked) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
