"""Optimize the early requests of the country tour template on IIS."""

import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile


LISTING = Path('templates/ui/all-tour.html')
HEAD = Path('templates/ui/base/head.html')
COUNTRY_ROUTE = "request.resolver_match.url_name == 'all-tour-country'"
HERO_URL = '{{ country.country_iamge.url }}'
HERO_SIZES = '(max-width: 437px) calc(100vw - 48px), 387px'
HERO_WIDTHS = (480, 672)
MARKER = 'country-tour critical assets'
VIEWPORT = re.compile(rb'(?m)^([ \t]*)<meta\b[^>]*\bname="viewport"[^>]*>[ \t]*\r?$')


def tags(source, tag_name):
    return re.finditer(rb'<' + tag_name + rb'\b[^>]*>', source)


def stylesheet_href(head, name):
    refs = []
    for link in tags(head, b'link'):
        value = link[0]
        href = re.search(rb'\bhref="([^"]+)"', value)
        if href and name in href[1] and b'rel="stylesheet"' in value:
            refs.append(href[1])
    if len(refs) != 1:
        raise ValueError(f'Could not identify the active stylesheet {name.decode()}.')
    return refs[0].decode('utf-8')


def update_listing(source, head):
    if MARKER.encode() in source:
        return source

    if not re.search(rb'{%\s*load\s+[^%]*\bresponsive_img\b', source):
        raise ValueError('The country tour template does not load responsive images.')
    viewport = list(VIEWPORT.finditer(source))
    if len(viewport) != 1:
        raise ValueError('Could not identify the viewport in the country tour template.')

    hero_preloads = [link for link in tags(source, b'link')
                     if HERO_URL.encode() in link[0] and b'rel="preload"' in link[0]]
    hero_images = [image for image in tags(source, b'img')
                   if HERO_URL.encode() in image[0] and b'class="country_main_image"' in image[0]]
    if len(hero_preloads) > 1 or len(hero_images) != 1 or b'srcset=' in hero_images[0][0]:
        raise ValueError('Could not identify the country cover image and its preload.')
    hero = hero_images[0]
    if hero.start() < viewport[0].end() or (hero_preloads and not viewport[0].end() <= hero_preloads[0].start() < hero.start()):
        raise ValueError('The country cover image is in an unexpected position.')

    layout = stylesheet_href(head, b'/asset/css/layout.css')
    bootstrap = stylesheet_href(head, b'/asset/css/bootstrap/bootstrap.min.css')
    indent = viewport[0][1].decode('ascii')
    markup = [
        f'{{% comment %}}{MARKER}{{% endcomment %}}',
        f'{{% if {COUNTRY_ROUTE} %}}',
        '    {% if country.country_iamge %}',
        '        {% srcset_with_original country.country_iamge "' + ','.join(map(str, HERO_WIDTHS)) + '" as country_hero_srcset %}',
        '        {% if country_hero_srcset %}',
        f'            <link rel="preload" as="image" imagesrcset="{{{{ country_hero_srcset }}}}" imagesizes="{HERO_SIZES}" fetchpriority="high">',
        '        {% else %}',
        f'            <link rel="preload" as="image" href="{HERO_URL}" fetchpriority="high">',
        '        {% endif %}',
        '    {% endif %}',
        # Leave bandwidth for the larger image on high-density screens.
        f'    <link rel="preload" as="style" href="{layout}" media="(max-resolution: 2dppx)">',
        f'    <link rel="preload" as="style" href="{bootstrap}" media="(max-resolution: 2dppx)">',
        '{% endif %}',
    ]
    newline = b'\r\n' if b'\r\n' in source else b'\n'
    block = newline + newline.join((indent + line).encode('utf-8') for line in markup)
    # Apply changes from the bottom up so match offsets remain valid.
    attributes = f'{{% if country_hero_srcset %}} srcset="{{{{ country_hero_srcset }}}}" sizes="{HERO_SIZES}"{{% endif %}}'
    source = source[:hero.end() - 1] + attributes.encode() + source[hero.end() - 1:]
    if hero_preloads:
        old = hero_preloads[0]
        condition = "{% if request.resolver_match.url_name != 'all-tour-country' %}"
        source = source[:old.start()] + condition.encode() + old[0] + b'{% endif %}' + source[old.end():]
    insertion = viewport[0].end() - (1 if viewport[0][0].endswith(b'\r') else 0)
    return source[:insertion] + block + source[insertion:]


def prepare_country_photos(root):
    sys.path.insert(0, str(root))
    os.chdir(root)
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'aps.settings')
    import django
    django.setup()

    from tour.models import Country
    from tour.templatetags.responsive_img import build_srcset

    countries = Country.objects.filter(country_iamge__isnull=False).exclude(country_iamge='').only('country_iamge')
    prepared = 0
    for country in countries.iterator():
        prepared += bool(build_srcset(country.country_iamge, HERO_WIDTHS))
    print(f'Country covers with responsive versions: {prepared}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        if not (root / 'manage.py').is_file():
            raise ValueError('The GTravel site folder could not be verified.')
        responsive_images = root / 'tour/templatetags/responsive_img.py'
        if b'def srcset_with_original(' not in responsive_images.read_bytes():
            raise ValueError('The installed responsive-image helper does not support a srcset with the original.')
        listing = root / LISTING
        before = listing.read_bytes()
        after = update_listing(before, (root / HEAD).read_bytes())
        if after == before:
            print('ALREADY INSTALLED | Country tour initial render is up to date.')
            return
        if args.check:
            print('CHECK PASSED | Country tour initial render update is ready.')
            return
        prepare_country_photos(root)
        backup_dir = Path.home() / 'GTravel-backups'
        backup_dir.mkdir(parents=True, exist_ok=True)
        backup = backup_dir / datetime.now().strftime('country-tour-render-%Y%m%d-%H%M%S-%f.html')
        with NamedTemporaryFile(dir=listing.parent, delete=False) as handle:
            handle.write(after)
            temporary = Path(handle.name)
        try:
            if listing.read_bytes() != before:
                raise ValueError('The template changed during installation. No files updated.')
            with backup.open('xb') as handle:
                handle.write(before)
            os.replace(temporary, listing)
        finally:
            temporary.unlink(missing_ok=True)
        print(f'Backup: {backup}')
        print('FILES UPDATED | Country tour initial render.')
    except (OSError, ValueError) as error:
        parser.exit(1, f'STOPPED: {error}\n')


if __name__ == '__main__':
    main()
