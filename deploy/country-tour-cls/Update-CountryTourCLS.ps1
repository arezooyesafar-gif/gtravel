param([switch]$Check)

$ErrorActionPreference = 'Stop'
Import-Module WebAdministration
$site = Get-Website -Name 'new'
$root = [Environment]::ExpandEnvironmentVariables([string]$site.physicalPath).TrimEnd('\')
$pool = [string]$site.applicationPool
if ($root -ine 'C:\inetpub\wwwroot\gtravel' -or $pool -ine 'new') {
    throw 'The IIS site or app pool does not match the GTravel installation.'
}

$template = Join-Path $root 'templates\ui\all-tour.html'
$snippet = Join-Path $PSScriptRoot 'carousel-template-block.html'
$utf8 = [Text.UTF8Encoding]::new($false, $true)
$mutex = [Threading.Mutex]::new($false, 'Global\GTravelDestinationInstall')
$locked = $false
try {
    try { $locked = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $locked = $true }
    if (-not $locked) { throw 'Another GTravel update is running. No files updated.' }

    $html = $utf8.GetString([IO.File]::ReadAllBytes($template))
    $block = $utf8.GetString([IO.File]::ReadAllBytes($snippet))
    $newline = "`n"
    if ($html.Contains("`r`n")) { $newline = "`r`n" }
    $block = ($block -replace '\r?\n', $newline).TrimEnd([char[]]"`r`n") + $newline
    $heads = [regex]::Matches($html, '(?im)^[ \t]*</head>[ \t]*\r?$')
    if ($heads.Count -ne 1 -or $html -notmatch 'owl-dest-city\s+owl-carousel\s+owl-theme') {
        throw 'The country tour template was not recognized. No files updated.'
    }
    $installed = $html.Contains($block)
    if (-not $installed -and $html.Contains('id="country-tour-city-carousel-stability"')) {
        throw 'A different carousel stability update is already present. No files updated.'
    }
    if ($Check) {
        if ($installed) { Write-Host 'CHECK PASSED | Update already installed.' -ForegroundColor Green }
        else { Write-Host 'CHECK PASSED | Country tour carousel ready to update.' -ForegroundColor Green }
        return
    }

    $poolSites = @(Get-Website | Where-Object { $_.applicationPool -ieq $pool })
    $poolApps = @(Get-WebApplication | Where-Object { $_.applicationPool -ieq $pool })
    if ($poolSites.Count -ne 1 -or $poolApps.Count -ne 0) {
        throw 'The IIS app pool is shared. No files updated.'
    }
    if ((Get-WebAppPoolState -Name $pool).Value -ne 'Started') {
        throw 'The GTravel IIS app pool is not running. No files updated.'
    }

    if (-not $installed) {
        $backupDir = Join-Path ([Environment]::GetFolderPath('UserProfile')) 'GTravel-backups'
        [IO.Directory]::CreateDirectory($backupDir) | Out-Null
        $backup = Join-Path $backupDir ('country-tour-cls-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fffffff') + '.html')
        $updated = $html.Insert($heads[0].Index, $block)
        $temporary = $template + '.' + [Guid]::NewGuid().ToString('N') + '.tmp'
        try {
            [IO.File]::WriteAllText($temporary, $updated, $utf8)
            if ($utf8.GetString([IO.File]::ReadAllBytes($template)) -cne $html) {
                throw 'The template changed during the check. No files updated.'
            }
            [IO.File]::Replace($temporary, $template, $backup)
        } finally {
            if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary }
        }
        Write-Host ('Backup: ' + $backup)
    }

    Restart-WebAppPool -Name $pool -ErrorAction Stop
    Write-Host 'UPDATE COMPLETE | Country tour carousel stabilized.' -ForegroundColor Green
} finally {
    if ($locked) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
