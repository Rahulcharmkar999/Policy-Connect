"""
Comparison and deduplication logic for Government Scheme change detection.
"""

import hashlib
from typing import Any, Dict, List

from ..models import Scheme, SchemeChange

MONITORED_SCHEME_FIELDS = (
    'title',
    'ministry',
    'benefits',
    'eligibility',
    'documents',
    'apply_procedure',
    'max_income',
    'official_url',
    'update_note',
    'is_discontinued',
)


def normalize_value(value: Any) -> str:
    """Convert field values to normalized strings for reliable comparison."""
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'true' if value else 'false'
    return ' '.join(str(value).split())


def compute_change_hash(scheme_id: int, field_name: str, previous_value: str, new_value: str) -> str:
    """Compute a deterministic SHA-256 hash to prevent duplicate SchemeChange records."""
    raw = f"{scheme_id}|{field_name}|{previous_value}|{new_value}".encode('utf-8')
    return hashlib.sha256(raw).hexdigest()


def detect_scheme_changes(scheme: Scheme, fetched_data: Dict[str, Any], source_url: str, source=None) -> List[SchemeChange]:
    """
    Compare fetched_data against current Scheme fields and return unsaved SchemeChange objects
    for any genuine, non-duplicate differences.
    """
    changes: List[SchemeChange] = []

    for field_name in MONITORED_SCHEME_FIELDS:
        if field_name not in fetched_data:
            continue

        raw_new = fetched_data[field_name]
        if raw_new is None:
            continue

        current_val = getattr(scheme, field_name)
        prev_str = normalize_value(current_val)
        new_str = normalize_value(raw_new)

        if not new_str and field_name != 'is_discontinued':
            # Do not treat empty fetched field as a removal unless explicitly flagged
            continue

        if prev_str == new_str:
            continue

        if field_name == 'is_discontinued' and new_str == 'true':
            change_type = 'removed'
        elif not prev_str:
            change_type = 'added'
        else:
            change_type = 'modified'

        c_hash = compute_change_hash(scheme.id, field_name, prev_str, new_str)

        # Avoid duplicate pending or already-approved records for the exact same change
        already_exists = SchemeChange.objects.filter(
            scheme=scheme,
            change_hash=c_hash,
            status__in=('pending', 'approved'),
        ).exists()
        if already_exists:
            continue

        changes.append(
            SchemeChange(
                scheme=scheme,
                source=source,
                field_name=field_name,
                change_type=change_type,
                previous_value=str(current_val) if current_val is not None else '',
                new_value=str(raw_new),
                source_url=source_url,
                change_hash=c_hash,
                status='pending',
            )
        )

    return changes
