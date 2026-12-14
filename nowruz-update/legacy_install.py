"""Plan the additive Nowruz installation for the original /norooz_tours route."""
import ast
import re

ROUTE_IMPORT = 'from .nowruz import nowruz_landing, nowruz_redirect, nowruz_results'
ASSET_IMPORT = 'from .nowruz_assets import nowruz_asset'
RESULTS_ROUTE = "path('all-tour/nowruz/results', nowruz_results, name='nowruz_results'),"
ASSET_ROUTE = "path('all-tour/nowruz/assets/<path:asset>', nowruz_asset, name='nowruz_asset'),"
LEGACY_ROUTE = re.compile(
    r"(?m)^(?P<indent>[ \t]*)path\(\s*['\"]norooz_tours['\"]\s*,\s*"
    r"\(?AllTourList_norooz\)?\s*,\s*name\s*=\s*['\"]norooz_tours['\"]\s*\),[ \t]*$"
)
MIGRATION_FILE = '0002_nowruz_page.py'


def is_legacy(urls):
    return ROUTE_IMPORT in urls or 'all-tour/nowruz' not in urls


def before_matching_statement(source, function, match, code):
    node = next(entry for entry in ast.parse(source).body
                if isinstance(entry, ast.FunctionDef) and entry.name == function)
    compatible = [line for line in node.body if match(line)]
    if len(compatible) != 1:
        raise ValueError(f'The original {function} implementation was not recognized.')
    line = compatible[0]
    lines = source.splitlines(keepends=True)
    lines[line.lineno - 1:line.lineno - 1] = [code + '\n']
    return ''.join(lines)


def edit_pages_views(source, editor):
    source = before_matching_statement(
        source, 'page_update',
        lambda statement: isinstance(statement, ast.Assign) and ast.unparse(statement) == 'form = PageForm(instance=page)',
        '    if page.slug == NOWRUZ_PAGE_SLUG:\n        return update_nowruz_page(request, page)',
    )
    source = before_matching_statement(
        source, 'page_delete', lambda statement: ast.unparse(statement) == 'page.delete()',
        "    if page.slug == NOWRUZ_PAGE_SLUG:\n        return redirect('page_list')",
    )
    source = before_matching_statement(
        source, 'page_detail', lambda statement: ast.unparse(statement) == 'reseller_menu = get_top_pages()',
        "    if slug == NOWRUZ_PAGE_SLUG:\n        return redirect('norooz_tours', permanent=True)",
    )
    return ('from django.db import transaction\n'
            'from .forms import NowruzPageForm, PageFAQFormSet\n'
            'from .models import NOWRUZ_PAGE_SLUG\n'
            + source.rstrip()
            + "\n\n\n@superuser_required(login_url='login')\n"
            + editor.rstrip() + '\n')


def add_asset_route(urls):
    if urls.count(RESULTS_ROUTE) != 1 or urls.count(ROUTE_IMPORT) != 1:
        raise ValueError('The installed Nowruz routes were not recognized.')
    if ASSET_IMPORT in urls and ASSET_ROUTE in urls:
        return urls
    if ASSET_IMPORT in urls or ASSET_ROUTE in urls:
        raise ValueError('A partial Nowruz asset route is already installed.')
    route = re.search(r'(?m)^([ \t]*)' + re.escape(RESULTS_ROUTE) + r'[ \t]*$', urls)
    if not route:
        raise ValueError('The Nowruz results route was not recognized.')
    return (urls[:route.end()] + '\n' + route[1] + ASSET_ROUTE + urls[route.end():]).replace(
        ROUTE_IMPORT, ROUTE_IMPORT + '\n' + ASSET_IMPORT,
    )



def plan(root, read, parts):
    urls = read('aps/urls.py')
    migration_dir = root / 'pages' / 'migrations'
    if ROUTE_IMPORT in urls:
        if not (migration_dir / MIGRATION_FILE).is_file():
            raise ValueError('The installed legacy Nowruz migration file was not found.')
        return {'aps/urls.py': add_asset_route(urls)}
    if len(list(LEGACY_ROUTE.finditer(urls))) != 1 or urls.count('from .views import *') != 1:
        raise ValueError('aps/urls.py does not contain a supported Nowruz route.')
    if not (migration_dir / '0001_initial.py').is_file():
        raise ValueError('The original pages migration was not found.')
    if any(path.name != '0001_initial.py' for path in migration_dir.glob('[0-9]*.py')):
        raise ValueError('The pages migration history differs from the original GTravel installation.')
    if (root / 'aps' / 'nowruz.py').exists():
        raise ValueError('aps/nowruz.py already exists. Review the existing Nowruz installation.')

    def routes(match):
        indent = match['indent']
        return '\n'.join(indent + line for line in (
            "path('all-tour/nowruz', nowruz_landing, name='norooz_tours'),",
            "path('norooz_tours', nowruz_redirect, name='legacy_norooz_tours'),",
            RESULTS_ROUTE,
        ))

    urls = LEGACY_ROUTE.sub(routes, urls).replace('from .views import *', f'from .views import *\n{ROUTE_IMPORT}')
    models = read('pages/models.py')
    forms = read('pages/forms.py')
    if 'class PageFAQ' in models or 'class NowruzPageForm' in forms:
        raise ValueError('Partial editable Nowruz page code already exists. Review the existing installation.')
    return {
        'aps/urls.py': add_asset_route(urls),
        'pages/models.py': models.rstrip() + "\n\n\nNOWRUZ_PAGE_SLUG = 'nowruz'\n\n\n"
                           + parts['page_faq_model'].rstrip() + '\n',
        'pages/forms.py': 'from .models import PageFAQ\n' + forms.rstrip() + '\n\n\n'
                          + parts['nowruz_editor_form'].rstrip() + '\n\n\n'
                          + parts['nowruz_editor_formset'].rstrip() + '\n',
        'pages/views.py': edit_pages_views(read('pages/views.py'), parts['nowruz_editor_view']),
    }
