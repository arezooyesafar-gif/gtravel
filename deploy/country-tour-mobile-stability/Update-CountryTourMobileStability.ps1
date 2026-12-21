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
$style = @'
    {% if request.resolver_match.url_name == 'all-tour-country' %}
    <style id="country-tour-stable-sidebar">
        /* On mobile the sidebar follows the results visually, even though its HTML comes first. */
        @media (width >= 375px) and (width < 992px) {
            .tour_list_page:not(:has([data-tour-results-ready])) .tour-listing-sidebar {
                visibility: hidden;
            }
        }

        /* Keep the same initial grid if an older inline carousel rule is present. */
        @media (scripting: enabled) {
            html:has(> head > #country-tour-city-carousel-stability) .destinaton_selector .owl-dest-city.owl-carousel:not(.owl-loaded) {
                display: grid !important;
                margin-bottom: 0;
            }
        }
    </style>
    {% endif %}
'@
$sentinel = '        {% if request.resolver_match.url_name == ''all-tour-country'' %}<template data-tour-results-ready></template>{% endif %}'
$utf8 = [Text.UTF8Encoding]::new($false, $true)
$mutex = [Threading.Mutex]::new($false, 'Global\GTravelDestinationInstall')
$locked = $false
try {
    try { $locked = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $locked = $true }
    if (-not $locked) { throw 'Another GTravel update is running. No files updated.' }

    $html = $utf8.GetString([IO.File]::ReadAllBytes($template))
    $newline = "`n"
    if ($html.Contains("`r`n")) { $newline = "`r`n" }
    $style = ($style -replace '\r?\n', $newline).TrimEnd([char[]]"`r`n")
    if ($html.Contains($style) -and $html.Contains($sentinel)) {
        Write-Host 'ALREADY UPDATED | Country tour mobile layout stability.' -ForegroundColor Green
        return
    }
    if ($html.Contains('id="country-tour-stable-sidebar"') -or $html.Contains('<template data-tour-results-ready>')) {
        throw 'A different mobile stability fix is already present. No files updated.'
    }

    $head = [regex]::Matches($html, '(?im)^[ \t]*</head>[ \t]*\r?$')
    $listEnd = [regex]::Matches($html, '(?m)^[ \t]*</section>[ \t]*\r?\n(?:[ \t]*\r?\n)*[ \t]*<div id="tourDatesModal"(?=\s|>)')
    if ($head.Count -ne 1 -or $listEnd.Count -ne 1 -or
        $html -notmatch 'class="[^"\r\n]*\btour-listing-sidebar\b' -or
        $html -notmatch 'class="[^"\r\n]*\btour-listing-results\b') {
        throw 'Could not verify the country tour layout. No files updated.'
    }
    if ($Check) {
        Write-Host 'CHECK PASSED | Country tour mobile layout is ready to update.' -ForegroundColor Green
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

    $backupDir = Join-Path ([Environment]::GetFolderPath('UserProfile')) 'GTravel-backups'
    [IO.Directory]::CreateDirectory($backupDir) | Out-Null
    $backup = Join-Path $backupDir ('country-tour-mobile-stability-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fffffff') + '.html')
    $updated = $html.Insert($listEnd[0].Index, $sentinel + $newline).Insert($head[0].Index, $style + $newline)
    $temp = $template + '.' + [Guid]::NewGuid().ToString('N') + '.tmp'
    try {
        [IO.File]::WriteAllText($temp, $updated, $utf8)
        if ($utf8.GetString([IO.File]::ReadAllBytes($template)) -cne $html) {
            throw 'The template changed during installation. No files updated.'
        }
        [IO.File]::Replace($temp, $template, $backup)
    } finally {
        if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp }
    }
    Write-Host ('Backup: ' + $backup)
    Restart-WebAppPool -Name $pool -ErrorAction Stop
    Write-Host 'UPDATE COMPLETE | Country tour mobile layout stabilized.' -ForegroundColor Green
} finally {
    if ($locked) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
