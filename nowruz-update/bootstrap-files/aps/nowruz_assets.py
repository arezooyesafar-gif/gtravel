"""Public CSS, JavaScript and image resources for the Nowruz landing page."""
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404
from django.urls import reverse
from django.utils.cache import get_conditional_response, patch_vary_headers
from django.utils.http import http_date
from django.views.decorators.http import require_safe

NOWRUZ_DESTINATION_PHOTOS = frozenset({
    'tajikistan', 'azerbaijan', 'japan', 'tunisia', 'china', 'brazil',
    'north-cyprus', 'vietnam', 'singapore', 'maldives', 'kazakhstan', 'sri-lanka',
    'indonasia', 'nowrouz-eid', 'qatar', 'iran', 'oman', 'africa',
    'armania', 'malaysia', 'thailand', 'india', 'emirates', 'georgia', 'russia', 'turkey',
})

ASSET_TYPES = {
    '.css': 'text/css',
    '.js': 'text/javascript',
    '.png': 'image/png',
    '.webp': 'image/webp',
}
TEXT_ASSETS = frozenset({
    'css/nowruz-listing.css', 'css/nowruz-orbit.css', 'css/nowruz-legacy-cards.css',
    'js/nowruz-listing.js', 'js/nowruz-orbit.js', 'js/nowruz-legacy-filters.js',
})
ASSETS = TEXT_ASSETS | frozenset({
    'images/nowruz-hero/coast.webp',
    'images/nowruz-hero/coast-mobile.webp',
    'images/nowruz-aircraft-tall-mask.png',
    'images/nowruz-aircraft-wide-mask.png',
    'images/nowruz-aircraft-view.webp',
    'images/nowruz-aircraft-view-mobile.webp',
    'images/nowruz-aircraft-tall.webp',
    'images/nowruz-aircraft-wide.webp',
}) | frozenset(
    f'images/nowruz-hero/{country}{suffix}.webp'
    for country in NOWRUZ_DESTINATION_PHOTOS for suffix in ('', '-mobile', '-thumb')
) | frozenset(f'images/nowruz-destinations/{country}.webp' for country in NOWRUZ_DESTINATION_PHOTOS)


def asset_url(asset):
    return reverse('nowruz_asset', kwargs={'asset': asset})


def accepted_encodings(header):
    qualities = {}
    for entry in header.lower().split(','):
        encoding, _, weight = entry.partition(';')
        weight = weight.strip()
        try:
            qualities[encoding.strip()] = float(weight[2:]) if weight.startswith('q=') else 1
        except ValueError:
            continue
    return qualities


@require_safe
def nowruz_asset(request, asset):
    # The URLs can address only the specific public files shipped with this page.
    if asset not in ASSETS:
        raise Http404
    path = Path(settings.BASE_DIR) / 'staticfiles' / 'assets' / asset
    content_type = ASSET_TYPES[path.suffix]
    encoding = ''
    is_text = asset in TEXT_ASSETS
    if is_text:
        accepted = accepted_encodings(request.headers.get('Accept-Encoding', ''))
        variants = [('br', '.br'), ('gzip', '.gz')]
        variants.sort(key=lambda variant: accepted.get(variant[0], accepted.get('*', 0)), reverse=True)
        for name, suffix in variants:
            compressed = path.with_suffix(path.suffix + suffix)
            if accepted.get(name, accepted.get('*', 0)) > 0 and compressed.is_file():
                path, encoding = compressed, name
                break
    try:
        stat = path.stat()
        etag = f'"{stat.st_mtime_ns:x}-{stat.st_size:x}-{encoding}"'
        last_modified = int(stat.st_mtime)
        response = get_conditional_response(request, etag=etag, last_modified=last_modified)
        if response is None:
            response = FileResponse(path.open('rb'), content_type=content_type)
            if encoding:
                response['Content-Encoding'] = encoding
    except FileNotFoundError as error:
        raise Http404 from error

    if response.status_code in (200, 304):
        response['Cache-Control'] = 'public, max-age=604800'
        response['ETag'] = etag
        response['Last-Modified'] = http_date(last_modified)
    if is_text:
        patch_vary_headers(response, ('Accept-Encoding',))
    return response
