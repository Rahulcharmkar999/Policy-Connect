"""
Django management command to synchronize registered GovernmentSources.

Usage:
    python manage.py sync_schemes
    python manage.py sync_schemes --force
    python manage.py sync_schemes --source-id 3
    python manage.py sync_schemes --scheme-id 12 --force
"""

from django.core.management.base import BaseCommand

from schemes.models import GovernmentSource
from schemes.monitoring.service import sync_all_due_sources, sync_source


class Command(BaseCommand):
    help = 'Check registered government data sources for scheme updates (default interval: every 6 hours).'

    def add_arguments(self, parser):
        parser.add_argument('--force', action='store_true', help='Ignore check interval and sync all enabled sources now.')
        parser.add_argument('--source-id', type=int, default=None, help='Sync a specific GovernmentSource ID.')
        parser.add_argument('--scheme-id', type=int, default=None, help='Sync all enabled sources for a specific Scheme ID.')

    def handle(self, *args, **options):
        force = options['force']
        source_id = options['source_id']
        scheme_id = options['scheme_id']

        if source_id is not None:
            source = GovernmentSource.objects.filter(pk=source_id).select_related('scheme').first()
            if not source:
                self.stderr.write(self.style.ERROR(f'GovernmentSource #{source_id} not found.'))
                return
            results = [sync_source(source, force=True)]
        else:
            results = sync_all_due_sources(force=force, scheme_id=scheme_id)

        if not results:
            self.stdout.write(self.style.SUCCESS('No sources were due for synchronization.'))
            return

        total_changes = sum(r.get('changes_detected', 0) for r in results)
        failed = sum(1 for r in results if r.get('status') == 'failed')
        self.stdout.write(
            self.style.SUCCESS(
                f'Processed {len(results)} source(s): {total_changes} change(s) detected, {failed} failed.'
            )
        )
