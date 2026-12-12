"""
Optional Celery task definitions for PolicyConnect scheme monitoring.

If Celery is installed and configured in the deployment environment,
this task can be scheduled via Celery Beat (default every 6 hours).
"""

try:
    from celery import shared_task
except ImportError:
    def shared_task(*_args, **_kwargs):
        def decorator(func):
            return func
        return decorator


@shared_task(name='schemes.sync_due_schemes')
def sync_due_schemes_task(force: bool = False):
    """Run periodic synchronization of all due GovernmentSources."""
    from schemes.monitoring.service import sync_all_due_sources

    return sync_all_due_sources(force=force)
