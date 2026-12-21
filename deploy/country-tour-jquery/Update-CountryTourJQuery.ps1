param([switch]$Check)

$ErrorActionPreference = 'Stop'
Import-Module WebAdministration
$site = Get-Website -Name 'new'
$root = [Environment]::ExpandEnvironmentVariables([string]$site.physicalPath).TrimEnd('\')
$pool = [string]$site.applicationPool
if ($root -ine 'C:\inetpub\wwwroot\gtravel' -or $pool -ine 'new') {
    throw 'The IIS site or app pool does not match the GTravel installation.'
}

$template = Join-Path $root 'templates\ui\base\head.html'
$utf8 = [Text.UTF8Encoding]::new($false, $true)
$mutex = [Threading.Mutex]::new($false, 'Global\GTravelDestinationInstall')
$locked = $false
try {
    try { $locked = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $locked = $true }
    if (-not $locked) { throw 'Another GTravel update is running. No files updated.' }

    $html = $utf8.GetString([IO.File]::ReadAllBytes($template))
    $opening = '<script src="/static/slider/vendors/jquery.min.js"'
    $closing = '></script>'
    $oldCondition = '{% if defer_jquery %} defer{% endif %}'
    $countryCondition = "{% if request.resolver_match.url_name == 'all-tour-country' %} defer{% endif %}"
    $combinedCondition = "{% if defer_jquery or request.resolver_match.url_name == 'all-tour-country' %} defer{% endif %}"
    $scripts = [regex]::Matches($html, [regex]::Escape($opening) + '[^\r\n]*?' + [regex]::Escape($closing))
    if ($scripts.Count -ne 1) {
        throw 'The jQuery tag in the active shared template was not recognized. No files updated.'
    }
    $tag = $scripts[0].Value
    $installed = $tag -ceq ($opening + $countryCondition + $closing) -or $tag -ceq ($opening + $combinedCondition + $closing)
    if ($tag -ceq ($opening + $closing)) {
        $newTag = $opening + $countryCondition + $closing
    } elseif ($tag -ceq ($opening + $oldCondition + $closing)) {
        $newTag = $opening + $combinedCondition + $closing
    } elseif (-not $installed) {
        throw 'The jQuery tag differs from the supported versions. No files updated.'
    }

    if ($Check) {
        if ($installed) { Write-Host 'CHECK PASSED | Update already installed.' -ForegroundColor Green }
        else { Write-Host 'CHECK PASSED | Country tour jQuery update is ready.' -ForegroundColor Green }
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
        $backup = Join-Path $backupDir ('country-tour-jquery-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fffffff') + '.html')
        $updated = $html.Remove($scripts[0].Index, $tag.Length).Insert($scripts[0].Index, $newTag)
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
    Write-Host 'UPDATE COMPLETE | Country tour jQuery is deferred.' -ForegroundColor Green
} finally {
    if ($locked) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
