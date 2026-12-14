"""Apply the additive pages migration after an exact migration-plan check."""
import os
import sys
from pathlib import Path

import django
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

root = Path(sys.argv[1])
sys.path.insert(0, str(root))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'aps.settings')
django.setup()

target = ('pages', '0002_nowruz_page')
executor = MigrationExecutor(connection)
executor.loader.check_consistent_history(connection)
if target not in executor.loader.applied_migrations:
    plan = [(migration.app_label, migration.name, backwards)
            for migration, backwards in executor.migration_plan([target])]
    if plan != [(*target, False)]:
        raise SystemExit('The database migration history differs from the expected Nowruz installation.')
    call_command('migrate', *target, interactive=False, skip_checks=True)
