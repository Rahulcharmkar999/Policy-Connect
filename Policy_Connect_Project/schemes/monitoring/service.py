"""
Orchestration service for synchronizing GovernmentSources, logging checks,
creating pending SchemeChange records, and publishing approved updates.
"""

from datetime import timedelta
import hashlib
import json
import logging
from typing import Dict, List, Optional

from django.db import transaction
from django.utils import timezone

from ..models import GovernmentSource, PortalNotification, Scheme, SchemeChange, SourceCheckLog
from .comparator import detect_scheme_changes
from .fetchers import fetch_source_data

logger = logging.getLogger(__name__)


def _hash_payload(data: dict) -> str:
    serialized = json.dumps(data, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(serialized.encode('utf-8')).hexdigest()


def sync_source(source: GovernmentSource, force: bool = False) -> Dict[str, object]:
    """
    Synchronize a single GovernmentSource.
    - Never auto-publishes unverified changes.
    - Never marks a scheme discontinued on temporary source failure.
    - Records every check in SourceCheckLog.
    """
    now = timezone.now()
    if not force and not source.monitoring_enabled:
        return {'source_id': source.id, 'status': 'skipped', 'changes_detected': 0}

    result = fetch_source_data(source)

    with transaction.atomic():
        source.last_checked_at = now

        if result.status == 'failed':
            source.last_status = 'failed'
            source.last_error = result.error[:1000]
            source.save(update_fields=['last_checked_at', 'last_status', 'last_error', 'updated_at'])
            SourceCheckLog.objects.create(
                source=source,
                scheme=source.scheme,
                status='failed',
                http_status=result.http_status,
                changes_detected=0,
                error_message=result.error[:1000],
            )
            logger.warning("Source sync failed [%s]: %s", source.name, result.error)
            return {'source_id': source.id, 'status': 'failed', 'changes_detected': 0, 'error': result.error}

        if result.status == 'manual_required':
            source.last_status = 'manual_required'
            source.last_error = result.error[:1000]
            source.save(update_fields=['last_checked_at', 'last_status', 'last_error', 'updated_at'])
            SourceCheckLog.objects.create(
                source=source,
                scheme=source.scheme,
                status='manual_required',
                http_status=result.http_status,
                changes_detected=0,
                error_message=result.error[:1000],
            )
            return {'source_id': source.id, 'status': 'manual_required', 'changes_detected': 0, 'error': result.error}

        # Success path
        payload_hash = _hash_payload(result.data)
        detected = detect_scheme_changes(
            scheme=source.scheme,
            fetched_data=result.data,
            source_url=source.source_url,
            source=source,
        )
        if detected:
            SchemeChange.objects.bulk_create(detected)

        source.last_status = 'success'
        source.last_success_at = now
        source.last_error = ''
        source.last_content_hash = payload_hash
        source.last_snapshot = {k: str(v)[:500] for k, v in result.data.items()}
        source.save(
            update_fields=[
                'last_checked_at',
                'last_success_at',
                'last_status',
                'last_error',
                'last_content_hash',
                'last_snapshot',
                'updated_at',
            ]
        )
        SourceCheckLog.objects.create(
            source=source,
            scheme=source.scheme,
            status='success' if detected else 'no_change',
            http_status=result.http_status,
            changes_detected=len(detected),
        )
        return {
            'source_id': source.id,
            'status': 'success',
            'changes_detected': len(detected),
        }


def sync_all_due_sources(force: bool = False, scheme_id: Optional[int] = None) -> List[Dict[str, object]]:
    """Run synchronization for all enabled GovernmentSources that are due (or all if force=True)."""
    now = timezone.now()
    qs = GovernmentSource.objects.select_related('scheme').filter(monitoring_enabled=True)
    if scheme_id is not None:
        qs = qs.filter(scheme_id=scheme_id)

    results: List[Dict[str, object]] = []
    for source in qs:
        if not force and source.last_checked_at is not None:
            next_due = source.last_checked_at + timedelta(hours=source.check_interval_hours)
            if now < next_due:
                continue
        results.append(sync_source(source, force=force))
    return results


def _notification_type_for_field(field_name: str) -> str:
    if field_name == 'update_note':
        return 'deadline'
    return 'scheme_update'


def _create_deduplicated_notification(scheme: Scheme, change: SchemeChange) -> None:
    """Create a PortalNotification for an approved scheme change without duplicating identical alerts."""
    title = f"Scheme Updated: {scheme.title} ({change.field_label})"
    message = (
        f"Verified update to {change.field_label} for {scheme.title}. "
        f"Updated to: {change.new_value[:240]}"
    )
    notif_type = _notification_type_for_field(change.field_name)

    recent_cutoff = timezone.now() - timedelta(minutes=5)
    exists = PortalNotification.objects.filter(
        scheme=scheme,
        title=title,
        message=message,
        created_at__gte=recent_cutoff,
    ).exists()
    if not exists:
        PortalNotification.objects.create(
            title=title[:200],
            message=message,
            scheme=scheme,
            notif_type=notif_type,
            is_active=True,
        )


def approve_scheme_change(change: SchemeChange, admin_user, review_note: str = '') -> Scheme:
    """
    Approve a pending SchemeChange, apply it to the Scheme inside a transaction,
    mark the scheme as Recently Updated, and generate a citizen notification.
    """
    if change.status != 'pending':
        raise ValueError(f'Change #{change.id} is already {change.status}.')

    now = timezone.now()
    with transaction.atomic():
        scheme = Scheme.objects.select_for_update().get(pk=change.scheme_id)

        if change.field_name == 'max_income':
            try:
                setattr(scheme, 'max_income', int(float(change.new_value)))
            except (TypeError, ValueError) as exc:
                raise ValueError(f'Invalid integer value for max_income: {change.new_value}') from exc
        elif change.field_name == 'is_discontinued':
            setattr(scheme, 'is_discontinued', change.new_value.strip().lower() in ('true', '1', 'yes', 'discontinued'))
        elif hasattr(scheme, change.field_name):
            setattr(scheme, change.field_name, change.new_value)

        scheme.is_new_update = True
        scheme.recently_updated_at = now
        scheme.last_verified_at = now
        if change.field_name != 'update_note' and not scheme.update_note:
            scheme.update_note = f"{change.field_label} updated on {now:%d %b %Y}"
        scheme.save()

        change.status = 'approved'
        change.reviewed_by = admin_user
        change.reviewed_at = now
        change.published_at = now
        change.review_note = review_note[:255]
        change.save()

        _create_deduplicated_notification(scheme, change)
        return scheme


def reject_scheme_change(change: SchemeChange, admin_user, review_note: str = '') -> SchemeChange:
    """Reject a pending SchemeChange without modifying the live Scheme."""
    if change.status != 'pending':
        raise ValueError(f'Change #{change.id} is already {change.status}.')

    with transaction.atomic():
        change.status = 'rejected'
        change.reviewed_by = admin_user
        change.reviewed_at = timezone.now()
        change.review_note = review_note[:255]
        change.save()
    return change
