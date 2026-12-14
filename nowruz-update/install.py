"""Install the Nowruz update on a GTravel site with either the original or editable Nowruz page."""
import argparse
import ast
from codecs import BOM_UTF8
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from shutil import copy2
from tempfile import NamedTemporaryFile

import legacy_install

PACKAGE = Path(__file__).resolve().parent


def span(source, start, end, value, after=None):
    anchor = source.index(after) if after else 0
    left = source.index(start, anchor)
    right = source.index(end, left + len(start))
    return source[:left] + value + source[right:]


def replace_function(source, name, replacement, constants=()):
    tree = ast.parse(source)
    entry = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name)
    starts = [entry.lineno]
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id in constants for target in node.targets
        ):
            starts.append(node.lineno)
    lines = source.splitlines(keepends=True)
    return ''.join(lines[:min(starts) - 1]) + replacement + '\n' + ''.join(lines[entry.end_lineno:])


def update_template(source, parts):
    source = span(source, '        <link rel="stylesheet" href="{% static \'assets/css/nowruz-listing.css',
                  '    {% else %}', parts['styles'])
    source = span(source, '    {% if nowruz_page %}', '    {% elif cities or countries or country %}',
                  parts['hero'], after='<main>')
    source = span(source, '                    {% if nowruz_page %}',
                  '                    {% elif not country %}', parts['title'], after='section class="tour_list_page')
    source = source.replace('{% if countries and not nowruz_orbit_preview %}', '{% if countries %}')
    banner = "{% include 'ui/base/travelogue-banner.html' %}"
    source = source.replace('{% if not nowruz_page %}' + banner + '{% endif %}', banner)
    if banner not in source:
        raise ValueError('The shared travelogue banner hook was not found.')
    body = "    {% include 'ui/nowruz/body.html' %}"
    slagon = "    {% include 'ui/base/slagon.html' %}"
    if body not in source:
        original = "    {% if nowruz_page %}\n        {% if nowruz_page.content %}"
        bottom = "    {% include 'ui/base/faq.html' %}"
        lower = source[source.index(original):source.index(bottom, source.index(original))]
        if "{% else %}\n" + slagon in lower:
            lower = lower.replace("{% else %}\n" + slagon,
                                  "    {% endif %}\n" + slagon, 1)
            lower = lower.removesuffix('    {% endif %}\n')
        old_body_end = lower.index(slagon)
        lower = ("    {% if nowruz_page %}\n" + body + "\n    {% else %}\n" + slagon
                 + "\n    {% endif %}" + lower[old_body_end + len(slagon):])
        source = span(source, original, bottom, lower)
    footer = "{% include 'ui/base/footer.html' %}"
    if footer not in source and "with nowruz_page=None" not in source:
        raise ValueError('The shared footer hook was not found.')
    return source.replace(footer, "{% include 'ui/base/footer.html' with nowruz_page=None %}")


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(data)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def guard_optional_country_flag(template):
    lines = template.splitlines(keepends=True)
    for index, line in enumerate(lines):
        if '{{ tours.Tcountry.Flagimg.url }}' not in line:
            continue
        opening = '{% if tours.Tcountry.Flagimg %}'
        if index and lines[index - 1].strip() == opening:
            continue
        indent = line[:len(line) - len(line.lstrip())]
        lines[index] = indent + opening + '\n' + '    ' + line + indent + '{% endif %}\n'
    return ''.join(lines)



def plan_modern(read, parts):
    for name, markers in {
        'aps/urls.py': ('all-tour/nowruz', 'norooz_tours'),
        'aps/views.py': ('NOWRUZ_PAGE_SLUG', 'nowruz_listing_page', 'static_asset_url'),
        'templates/ui/all-tour.html': ('data-nowruz-tours', 'id="nowruz-filter-status"'),
        'staticfiles/asset/js/theme_funcs.js': ('function requestDestinationTourResults', 'nowruz: nowruz'),
    }.items():
        if not all(marker in read(name) for marker in markers):
            raise ValueError(f'{name} does not contain the editable Nowruz listing required for this update.')

    updates = {}
    updates['aps/views.py'] = replace_function(read('aps/views.py'), 'AllTourList_norooz', parts['view'],
                                               ('NOWRUZ_DESTINATION_PHOTOS', 'NOWRUZ_WIDE_PHOTOS'))
    updates['tour/dataset.py'] = replace_function(read('tour/dataset.py'), 'get_norooz_tours', parts['tour_query'])
    updates['tour/listing.py'] = replace_function(read('tour/listing.py'), 'nowruz_listing_page', parts['listing'])
    ajax = read('aps/ajax_views.py')
    start = "    nowruz = request.GET.get('nowruz') == '1'\n"
    end = '    if nowruz or destination_city or destination_country'
    updates['aps/ajax_views.py'] = span(ajax, start, end, parts['ajax'], after='def sidebar_filter(')
    cards = 'templates/ajax/layout/tour-list.html'
    updates[cards] = guard_optional_country_flag(read(cards))
    updates['templates/ui/all-tour.html'] = update_template(read('templates/ui/all-tour.html'), parts)
    return updates


def run(root, check_only, backup_dir):
    parts = json.loads((PACKAGE / 'parts.json').read_text(encoding='utf-8'))
    if not (root / 'manage.py').is_file():
        raise ValueError(f'GTravel manage.py was not found in {root}.')

    def read(name):
        return (root / name).read_text(encoding='utf-8-sig')

    urls = read('aps/urls.py')
    repair_only = (PACKAGE / 'repair-only').exists()
    if repair_only and legacy_install.ROUTE_IMPORT not in urls:
        raise ValueError('Install the original Nowruz package before applying this repair.')

    legacy = legacy_install.is_legacy(urls)
    updates = legacy_install.plan(root, read, parts) if legacy else plan_modern(read, parts)
    asset_folders = ('files', 'bootstrap-files') if legacy else ('files',)
    if legacy:
        source = PACKAGE / 'bootstrap-files' / 'pages' / 'migrations' / legacy_install.MIGRATION_FILE
        target = root / 'pages' / 'migrations' / legacy_install.MIGRATION_FILE
        if target.exists() and target.read_bytes() != source.read_bytes():
            raise ValueError('The installed Nowruz migration differs from the packaged migration.')

    planned = {}
    for name, content in updates.items():
        if name.endswith('.py'):
            compile(content, name, 'exec')
        original = (root / name).read_bytes()
        if b'\r\n' in original:
            content = content.replace('\n', '\r\n')
        prefix = BOM_UTF8 if original.startswith(BOM_UTF8) else b''
        planned[name] = prefix + content.encode('utf-8')
    for folder in asset_folders:
        base = PACKAGE / folder
        for asset in base.rglob('*'):
            if asset.is_file():
                name = asset.relative_to(base).as_posix()
                data = asset.read_bytes()
                if asset.suffix == '.py':
                    compile(data, name, 'exec')
                planned[name] = data

    if repair_only:
        asset_dir = root / 'staticfiles' / 'assets'
        required = (PACKAGE / 'required-assets.txt').read_text(encoding='utf-8').splitlines()
        for name in required:
            if not (asset_dir / name).is_file():
                raise ValueError(f'Missing Nowruz asset: {name}. Use the complete Nowruz package.')

    changes = {name: data for name, data in planned.items()
               if not (root / name).exists() or (root / name).read_bytes() != data}
    mode = 'original Nowruz route' if legacy else 'editable Nowruz route'
    print(f'Compatible GTravel installation ({mode}). {len(changes)} file(s) to update.', flush=True)
    if check_only or not changes:
        return

    folder = 'nowruz-backup-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    backup = backup_dir / folder
    existing = {name for name in changes if (root / name).exists()}
    backup.mkdir(parents=True)
    for name in existing:
        target = backup / name
        target.parent.mkdir(parents=True, exist_ok=True)
        copy2(root / name, target)
    (backup / 'new-files.json').write_text(json.dumps(sorted(changes.keys() - existing)), encoding='utf-8')
    applied = []
    try:
        late_files = {'aps/urls.py', 'pages/views.py'} if legacy else set()
        for name, data in changes.items():
            if name not in late_files:
                atomic_write(root / name, data)
                applied.append(name)
        if legacy and 'pages/models.py' in changes:
            subprocess.run(
                [sys.executable, '-B', str(PACKAGE / 'migrate_nowruz.py'), str(root)],
                cwd=root, check=True,
            )
        for name, data in changes.items():
            if name in late_files:
                atomic_write(root / name, data)
                applied.append(name)
    except BaseException:
        for name in reversed(applied):
            if name in existing:
                atomic_write(root / name, (backup / name).read_bytes())
            else:
                (root / name).unlink()
        raise
    print(f'Updated {len(applied)} file(s). Backup: {backup}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--check', action='store_true', help='Verify compatibility without changing files')
    parser.add_argument('--backup-dir', type=Path, default=Path.home() / 'GTravel-backups')
    arguments = parser.parse_args()
    try:
        run(arguments.root.resolve(), arguments.check, arguments.backup_dir.resolve())
    except (OSError, ValueError, StopIteration, SyntaxError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'Nowruz update stopped: {error or "expected code block was not found"}\n')
