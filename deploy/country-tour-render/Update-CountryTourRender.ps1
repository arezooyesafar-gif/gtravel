param([switch]$Check)

$ErrorActionPreference = 'Stop'
Import-Module WebAdministration
$site = Get-Website -Name 'new'
$root = [Environment]::ExpandEnvironmentVariables([string]$site.physicalPath).TrimEnd('\')
$pool = [string]$site.applicationPool
if ($root -ine 'C:\inetpub\wwwroot\gtravel' -or $pool -ine 'new') {
    throw 'The IIS site or app pool does not match the GTravel installation.'
}
$python = Join-Path $root '.venv\Scripts\python.exe'
$script = Join-Path $PSScriptRoot 'apply_render_update.py'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw 'The GTravel Python environment was not found.'
}
$arguments = '-B "{0}" "{1}"' -f $script, $root
if ($Check) { $arguments += ' --check' }
else {
    $poolSites = @(Get-Website | Where-Object { $_.applicationPool -ieq $pool })
    $poolApps = @(Get-WebApplication | Where-Object { $_.applicationPool -ieq $pool })
    if ($poolSites.Count -ne 1 -or $poolApps.Count -ne 0) {
        throw 'The IIS app pool is shared. No files updated.'
    }
    if ((Get-WebAppPoolState -Name $pool).Value -ne 'Started') {
        throw 'The GTravel IIS app pool is not running. No files updated.'
    }
}

$mutex = [Threading.Mutex]::new($false, 'Global\GTravelDestinationInstall')
$locked = $false
$stdout = $null
$stderr = $null
try {
    try { $locked = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $locked = $true }
    if (-not $locked) { throw 'Another GTravel update is running. No files updated.' }
    $stdout = [IO.Path]::GetTempFileName()
    $stderr = [IO.Path]::GetTempFileName()
    $process = Start-Process -FilePath $python -WorkingDirectory $root `
        -ArgumentList $arguments -RedirectStandardOutput $stdout `
        -RedirectStandardError $stderr -WindowStyle Hidden -Wait -PassThru
    Get-Content -LiteralPath $stdout, $stderr -Encoding UTF8 | Write-Host
    if ($process.ExitCode -ne 0) {
        throw 'Country tour initial render update stopped. Read the message above.'
    }
    if (-not $Check) {
        Restart-WebAppPool -Name $pool
        Write-Host 'UPDATE COMPLETE | Country tour initial render refreshed.' -ForegroundColor Green
    }
} finally {
    if ($stdout) { Remove-Item -LiteralPath $stdout -ErrorAction SilentlyContinue }
    if ($stderr) { Remove-Item -LiteralPath $stderr -ErrorAction SilentlyContinue }
    if ($locked) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
