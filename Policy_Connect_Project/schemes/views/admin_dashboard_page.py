"""
Staff / Admin Dashboard view for Policy Connect.

Manages schemes, portal notifications, citizen users & roles,
analytics & reports, HelpAI RAG knowledge base, and admin profile.
"""

import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, Max, Q
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404, redirect, render

from ..models import (
    AIUsageLog,
    Category,
    ChatMessage,
    ChatSession,
    FAQ,
    GovernmentSource,
    KnowledgeDocument,
    PortalNotification,
    SavedPolicy,
    Scheme,
    SchemeChange,
    SchemeKnowledge,
    SourceCheckLog,
    Subscriber,
    UserFeedback,
    UserNotificationRead,
)
from ..monitoring.comparator import compute_change_hash, normalize_value
from ..monitoring.service import (
    approve_scheme_change,
    reject_scheme_change,
    sync_all_due_sources,
    sync_source,
)
from ..rag_engine import (
    chunk_text,
    extract_text_from_document,
    invalidate_rag_cache,
    seed_default_knowledge_if_empty,
    validate_uploaded_document,
)
from .auth_pages import ensure_profile
from .seed_initial_data import seed_notifications_if_empty


@login_required(login_url='user_login')
def admin_dashboard(request):
    """Staff-only portal dashboard for managing schemes, notifications, users, and analytics."""
    if not request.user.is_staff:
        messages.error(request, 'Admin access is required to view the Admin Dashboard.')
        return redirect('user_dashboard')

    admin_profile = ensure_profile(request.user)
    seed_notifications_if_empty()

    active_tab = request.GET.get('tab', 'overview')
    if active_tab not in ('overview', 'policies', 'monitoring', 'notifications', 'users', 'analytics', 'helpai', 'profile'):
        active_tab = 'overview'

    edit_source_obj = None
    if request.GET.get('edit_source'):
        edit_source_obj = GovernmentSource.objects.filter(id=request.GET.get('edit_source')).first()

    edit_scheme_obj = None
    if request.GET.get('edit_scheme'):
        edit_scheme_obj = Scheme.objects.filter(id=request.GET.get('edit_scheme')).first()

    edit_notif_obj = None
    if request.GET.get('edit_notif'):
        edit_notif_obj = PortalNotification.objects.filter(id=request.GET.get('edit_notif')).first()

    viewed_user_obj = None
    if request.GET.get('view_user'):
        viewed_user_obj = (
            User.objects.select_related('profile')
            .prefetch_related('saved_policies__scheme')
            .filter(id=request.GET.get('view_user'))
            .first()
        )

    if request.method == 'POST':
        action = request.POST.get('action', '')

        # 1. Manage Policies
        if action == 'save_scheme':
            scheme_id = request.POST.get('scheme_id')
            category = get_object_or_404(Category, id=request.POST.get('category'))
            try:
                max_income = int(request.POST.get('max_income') or 1000000)
            except ValueError:
                max_income = 1000000

            fields = {
                'category': category,
                'title': request.POST.get('title', '').strip(),
                'ministry': request.POST.get('ministry', '').strip(),
                'level': request.POST.get('level', 'Central'),
                'target_group': request.POST.get('target_group', 'All'),
                'max_income': max_income,
                'benefits': request.POST.get('benefits', '').strip(),
                'eligibility': request.POST.get('eligibility', '').strip(),
                'documents': request.POST.get('documents', '').strip(),
                'apply_procedure': request.POST.get('apply_procedure', '').strip(),
                'official_url': request.POST.get('official_url', 'https://www.myscheme.gov.in/').strip(),
                'is_published': request.POST.get('is_published') == 'on',
                'is_new_update': request.POST.get('is_new_update') == 'on',
                'update_note': request.POST.get('update_note', '').strip(),
            }
            doc_file = request.FILES.get('document_file')
            if scheme_id:
                scheme = get_object_or_404(Scheme, id=scheme_id)
                for k, v in fields.items():
                    setattr(scheme, k, v)
                if doc_file:
                    scheme.document_file = doc_file
                scheme.save()
                messages.success(request, f'Scheme "{scheme.title}" updated successfully.')
            else:
                scheme = Scheme(**fields)
                if doc_file:
                    scheme.document_file = doc_file
                scheme.save()
                messages.success(request, f'New scheme "{scheme.title}" added successfully.')
            return redirect('/admin-dashboard/?tab=policies')

        elif action == 'toggle_publish_scheme':
            scheme = get_object_or_404(Scheme, id=request.POST.get('scheme_id'))
            scheme.is_published = not scheme.is_published
            scheme.save()
            state_txt = 'Published' if scheme.is_published else 'Unpublished'
            messages.info(request, f'Scheme "{scheme.title}" is now {state_txt}.')
            return redirect('/admin-dashboard/?tab=policies')

        elif action == 'delete_scheme':
            Scheme.objects.filter(id=request.POST.get('scheme_id')).delete()
            messages.info(request, 'Scheme deleted.')
            return redirect('/admin-dashboard/?tab=policies')

        # 2. Manage Notifications
        elif action == 'save_notification':
            notif_id = request.POST.get('notif_id')
            title = request.POST.get('title', '').strip()
            msg_text = request.POST.get('message', '').strip()
            notif_type = request.POST.get('notif_type', 'announcement')
            scheme_id = request.POST.get('scheme_id') or None
            scheme_ref = Scheme.objects.filter(id=scheme_id).first() if scheme_id else None
            is_active = request.POST.get('is_active') == 'on'

            if not title or not msg_text:
                messages.error(request, 'Notification title and message are required.')
            elif notif_id:
                notif = get_object_or_404(PortalNotification, id=notif_id)
                notif.title = title
                notif.message = msg_text
                notif.notif_type = notif_type
                notif.scheme = scheme_ref
                notif.is_active = is_active
                notif.save()
                messages.success(request, 'Notification updated successfully.')
            else:
                PortalNotification.objects.create(
                    title=title,
                    message=msg_text,
                    notif_type=notif_type,
                    scheme=scheme_ref,
                    is_active=is_active,
                )
                messages.success(request, 'Announcement / Notification published to users.')
            return redirect('/admin-dashboard/?tab=notifications')

        elif action == 'toggle_notification':
            notif = get_object_or_404(PortalNotification, id=request.POST.get('notif_id'))
            notif.is_active = not notif.is_active
            notif.save()
            messages.info(request, f'Notification "{notif.title}" status updated.')
            return redirect('/admin-dashboard/?tab=notifications')

        elif action == 'delete_notification':
            PortalNotification.objects.filter(id=request.POST.get('notif_id')).delete()
            messages.info(request, 'Notification deleted.')
            return redirect('/admin-dashboard/?tab=notifications')

        # 3. Manage Users
        elif action == 'toggle_user_active':
            target = get_object_or_404(User, id=request.POST.get('user_id'))
            if target == request.user:
                messages.error(request, 'You cannot deactivate your own active admin account.')
            else:
                target.is_active = not target.is_active
                target.save()
                messages.success(request, f'User "{target.username}" is now {"Active" if target.is_active else "Deactivated"}.')
            return redirect('/admin-dashboard/?tab=users')

        elif action == 'set_user_role':
            target = get_object_or_404(User, id=request.POST.get('user_id'))
            new_role = request.POST.get('role', 'citizen')
            if target == request.user:
                messages.error(request, 'You cannot change your own role here.')
            else:
                if new_role == 'superadmin':
                    target.is_staff = True
                    target.is_superuser = True
                elif new_role == 'admin':
                    target.is_staff = True
                    target.is_superuser = False
                else:
                    target.is_staff = False
                    target.is_superuser = False
                target.save()
                messages.success(request, f'Role updated for "{target.username}".')
            return redirect('/admin-dashboard/?tab=users')

        # 4. Admin Profile Update
        elif action == 'update_admin_profile':
            request.user.first_name = request.POST.get('first_name', '').strip()
            request.user.last_name = request.POST.get('last_name', '').strip()
            request.user.email = request.POST.get('email', '').strip()
            request.user.save()
            admin_profile.phone = request.POST.get('phone', '').strip()
            admin_profile.state = request.POST.get('state', 'Madhya Pradesh').strip() or 'Madhya Pradesh'
            admin_profile.district = request.POST.get('district', '').strip()
            admin_profile.save()
            messages.success(request, 'Admin profile updated successfully.')
            return redirect('/admin-dashboard/?tab=profile')

        # 5. HelpAI Knowledge Base & RAG Management
        elif action == 'upload_knowledge_doc':
            title = request.POST.get('doc_title', '').strip()
            doc_file = request.FILES.get('doc_file')
            if not title or not doc_file:
                messages.error(request, 'Document title and file are required.')
            else:
                ok, err = validate_uploaded_document(doc_file)
                if not ok:
                    messages.error(request, err)
                else:
                    doc = KnowledgeDocument.objects.create(
                        title=title,
                        file=doc_file,
                        uploaded_by=request.user,
                    )
                    try:
                        extracted = extract_text_from_document(doc.file.path)
                        chunks = chunk_text(extracted)
                        doc.extracted_text = extracted
                        doc.chunk_count = len(chunks)
                        doc.is_indexed = bool(chunks)
                        doc.save()
                        invalidate_rag_cache()
                        messages.success(request, f'Uploaded "{doc.title}" and indexed {doc.chunk_count} RAG chunks.')
                    except Exception as exc:
                        messages.warning(request, f'Document saved, but text extraction failed: {exc}')
            return redirect('/admin-dashboard/?tab=helpai')

        elif action == 'delete_knowledge_doc':
            KnowledgeDocument.objects.filter(id=request.POST.get('doc_id')).delete()
            invalidate_rag_cache()
            messages.info(request, 'Knowledge document removed from RAG index.')
            return redirect('/admin-dashboard/?tab=helpai')

        elif action == 'save_faq':
            q = request.POST.get('question', '').strip()
            ans_s = request.POST.get('answer_simple', '').strip()
            ans_d = request.POST.get('answer_detailed', '').strip()
            tag = request.POST.get('category_tag', 'General').strip() or 'General'
            if q and ans_s:
                FAQ.objects.create(question=q, answer_simple=ans_s, answer_detailed=ans_d, category_tag=tag)
                invalidate_rag_cache()
                messages.success(request, 'FAQ added and indexed for HelpAI.')
            else:
                messages.error(request, 'FAQ question and simple answer are required.')
            return redirect('/admin-dashboard/?tab=helpai')

        elif action == 'save_scheme_knowledge':
            sname = request.POST.get('scheme_name', '').strip()
            if sname:
                SchemeKnowledge.objects.update_or_create(
                    scheme_name=sname,
                    defaults={
                        'description': request.POST.get('description', '').strip(),
                        'eligibility': request.POST.get('eligibility', '').strip(),
                        'benefits': request.POST.get('benefits', '').strip(),
                        'required_documents': request.POST.get('required_documents', '').strip(),
                        'application_procedure': request.POST.get('application_procedure', '').strip(),
                        'official_website': request.POST.get('official_website', 'https://www.myscheme.gov.in/').strip(),
                        'source_document': request.POST.get('source_document', 'Admin Verified').strip(),
                        'is_active': True,
                    },
                )
                invalidate_rag_cache()
                messages.success(request, f'Verified SchemeKnowledge "{sname}" saved.')
            return redirect('/admin-dashboard/?tab=helpai')

        # 6. Government Scheme Automatic Monitoring
        elif action == 'save_gov_source':
            source_id = request.POST.get('source_id')
            scheme_obj = get_object_or_404(Scheme, id=request.POST.get('scheme_id'))
            name = request.POST.get('name', '').strip()
            source_type = request.POST.get('source_type', 'webpage')
            source_url = request.POST.get('source_url', '').strip()
            api_key_env_var = request.POST.get('api_key_env_var', '').strip()
            monitoring_enabled = request.POST.get('monitoring_enabled') == 'on'
            try:
                interval_hours = max(1, int(request.POST.get('check_interval_hours') or 6))
            except ValueError:
                interval_hours = 6

            mapping_raw = request.POST.get('field_mapping', '').strip()
            field_mapping = {}
            if mapping_raw:
                try:
                    parsed_map = json.loads(mapping_raw)
                    if isinstance(parsed_map, dict):
                        field_mapping = parsed_map
                    else:
                        messages.warning(request, 'Field mapping must be a JSON object; using empty mapping.')
                except json.JSONDecodeError:
                    messages.warning(request, 'Invalid JSON in field mapping; using empty mapping.')

            if not name or not source_url:
                messages.error(request, 'Source name and official URL are required.')
            elif source_id:
                src = get_object_or_404(GovernmentSource, id=source_id)
                src.scheme = scheme_obj
                src.name = name
                src.source_type = source_type
                src.source_url = source_url
                src.api_key_env_var = api_key_env_var
                src.field_mapping = field_mapping
                src.monitoring_enabled = monitoring_enabled
                src.check_interval_hours = interval_hours
                src.save()
                messages.success(request, f'Monitoring source "{src.name}" updated.')
            else:
                src, created = GovernmentSource.objects.update_or_create(
                    scheme=scheme_obj,
                    source_url=source_url,
                    defaults={
                        'name': name,
                        'source_type': source_type,
                        'api_key_env_var': api_key_env_var,
                        'field_mapping': field_mapping,
                        'monitoring_enabled': monitoring_enabled,
                        'check_interval_hours': interval_hours,
                    },
                )
                msg = 'New government source registered for monitoring.' if created else 'Existing government source updated.'
                messages.success(request, msg)
            return redirect('/admin-dashboard/?tab=monitoring')

        elif action == 'toggle_gov_source':
            src = get_object_or_404(GovernmentSource, id=request.POST.get('source_id'))
            src.monitoring_enabled = not src.monitoring_enabled
            src.save(update_fields=['monitoring_enabled', 'updated_at'])
            state = 'enabled' if src.monitoring_enabled else 'disabled'
            messages.info(request, f'Monitoring {state} for "{src.name}".')
            return redirect('/admin-dashboard/?tab=monitoring')

        elif action == 'delete_gov_source':
            GovernmentSource.objects.filter(id=request.POST.get('source_id')).delete()
            messages.info(request, 'Government monitoring source removed.')
            return redirect('/admin-dashboard/?tab=monitoring')

        elif action == 'sync_now_source':
            src = get_object_or_404(GovernmentSource, id=request.POST.get('source_id'))
            res = sync_source(src, force=True)
            if res['status'] == 'success':
                messages.success(
                    request,
                    f'Synchronized "{src.name}": {res["changes_detected"]} new change(s) detected for verification.',
                )
            elif res['status'] == 'manual_required':
                messages.warning(request, f'Manual verification needed for "{src.name}": {res.get("error", "")}')
            else:
                messages.error(request, f'Sync failed for "{src.name}": {res.get("error", "Unknown error")}')
            return redirect('/admin-dashboard/?tab=monitoring')

        elif action == 'sync_now_all':
            results = sync_all_due_sources(force=True)
            total_changes = sum(r.get('changes_detected', 0) for r in results)
            failed_count = sum(1 for r in results if r.get('status') == 'failed')
            manual_count = sum(1 for r in results if r.get('status') == 'manual_required')
            messages.info(
                request,
                f'Sync complete across {len(results)} enabled source(s): '
                f'{total_changes} change(s) detected, {failed_count} failed, {manual_count} manual verification.',
            )
            return redirect('/admin-dashboard/?tab=monitoring')

        elif action == 'approve_scheme_change':
            change = get_object_or_404(SchemeChange, id=request.POST.get('change_id'))
            review_note = request.POST.get('review_note', '').strip()
            try:
                approve_scheme_change(change, request.user, review_note=review_note)
                messages.success(
                    request,
                    f'Approved and published update to "{change.scheme.title}" ({change.field_label}).',
                )
            except ValueError as exc:
                messages.error(request, str(exc))
            return redirect('/admin-dashboard/?tab=monitoring')

        elif action == 'reject_scheme_change':
            change = get_object_or_404(SchemeChange, id=request.POST.get('change_id'))
            review_note = request.POST.get('review_note', '').strip()
            try:
                reject_scheme_change(change, request.user, review_note=review_note)
                messages.info(request, f'Rejected detected change for "{change.scheme.title}" ({change.field_label}).')
            except ValueError as exc:
                messages.error(request, str(exc))
            return redirect('/admin-dashboard/?tab=monitoring')

        elif action == 'record_manual_change':
            scheme_obj = get_object_or_404(Scheme, id=request.POST.get('scheme_id'))
            field_name = request.POST.get('field_name', '').strip()
            new_value = request.POST.get('new_value', '').strip()
            source_url = request.POST.get('source_url', '').strip() or scheme_obj.official_url
            if field_name not in SchemeChange.FIELD_LABELS or not new_value:
                messages.error(request, 'Valid field name and new value are required.')
            else:
                prev_val = getattr(scheme_obj, field_name, '')
                c_hash = compute_change_hash(
                    scheme_obj.id,
                    field_name,
                    normalize_value(prev_val),
                    normalize_value(new_value),
                )
                if SchemeChange.objects.filter(scheme=scheme_obj, change_hash=c_hash, status='pending').exists():
                    messages.warning(request, 'An identical pending change record already exists.')
                else:
                    SchemeChange.objects.create(
                        scheme=scheme_obj,
                        field_name=field_name,
                        change_type='removed' if field_name == 'is_discontinued' else 'modified',
                        previous_value=str(prev_val),
                        new_value=new_value,
                        source_url=source_url,
                        change_hash=c_hash,
                        status='pending',
                    )
                    messages.success(request, f'Manual verification change logged for "{scheme_obj.title}".')
            return redirect('/admin-dashboard/?tab=monitoring')

    policy_q = request.GET.get('q', '').strip()
    schemes_qs = Scheme.objects.select_related('category').order_by('-id')
    if policy_q:
        schemes_qs = schemes_qs.filter(
            Q(title__icontains=policy_q) | Q(ministry__icontains=policy_q) | Q(category__name__icontains=policy_q)
        )

    user_q = request.GET.get('uq', '').strip()
    users_qs = User.objects.select_related('profile').annotate(saved_count=Count('saved_policies')).order_by('-date_joined')
    if user_q:
        users_qs = users_qs.filter(
            Q(username__icontains=user_q)
            | Q(email__icontains=user_q)
            | Q(first_name__icontains=user_q)
            | Q(last_name__icontains=user_q)
            | Q(profile__phone__icontains=user_q)
        )

    categories = Category.objects.annotate(scheme_count=Count('schemes')).order_by('name')
    notifications = PortalNotification.objects.select_related('scheme').all()
    subscribers = Subscriber.objects.order_by('-created_at')

    total_users = User.objects.count()
    total_schemes = Scheme.objects.count()
    active_notifications = PortalNotification.objects.filter(is_active=True).count()
    total_saved = SavedPolicy.objects.count()

    max_cat = max((c.scheme_count for c in categories), default=1) or 1
    category_stats = [
        {'name': c.name, 'count': c.scheme_count, 'pct': round((c.scheme_count / max_cat) * 100)}
        for c in categories
    ]

    most_saved_policies = (
        Scheme.objects.select_related('category')
        .annotate(saves=Count('saved_by_users'))
        .order_by('-saves', '-id')[:6]
    )

    monthly_raw = (
        User.objects.annotate(month=TruncMonth('date_joined'))
        .values('month')
        .annotate(count=Count('id'))
        .order_by('month')
    )
    max_month = max((m['count'] for m in monthly_raw), default=1) or 1
    monthly_growth = [
        {
            'label': m['month'].strftime('%b %Y') if m['month'] else 'Unknown',
            'count': m['count'],
            'pct': round((m['count'] / max_month) * 100),
        }
        for m in monthly_raw
    ]

    notif_stats = {
        'total': notifications.count(),
        'active': active_notifications,
        'paused': notifications.filter(is_active=False).count(),
        'reads': UserNotificationRead.objects.count(),
        'announcements': notifications.filter(notif_type='announcement').count(),
        'scheme_updates': notifications.filter(notif_type='scheme_update').count(),
        'deadlines': notifications.filter(notif_type='deadline').count(),
    }

    seed_default_knowledge_if_empty()
    popular_questions = (
        ChatMessage.objects.filter(role='user')
        .values('content')
        .annotate(cnt=Count('id'))
        .order_by('-cnt')[:8]
    )

    gov_sources = GovernmentSource.objects.select_related('scheme').all()
    detected_changes = SchemeChange.objects.select_related('scheme', 'source', 'reviewed_by').all()[:50]
    recent_check_logs = SourceCheckLog.objects.select_related('source', 'scheme').all()[:25]
    pending_verification_count = SchemeChange.objects.filter(status='pending').count()
    monitored_schemes_count = gov_sources.filter(monitoring_enabled=True).values('scheme_id').distinct().count()
    synced_schemes_count = gov_sources.filter(last_status='success').values('scheme_id').distinct().count()
    failed_checks_count = gov_sources.filter(last_status='failed').count()
    last_sync_time = gov_sources.aggregate(latest=Max('last_checked_at'))['latest']

    return render(request, 'dashboards/admin_dashboard.html', {
        'active_tab': active_tab,
        'admin_profile': admin_profile,
        'monitoring_data': {
            'total_monitored_schemes': monitored_schemes_count,
            'synced_schemes_count': synced_schemes_count,
            'pending_verification': pending_verification_count,
            'failed_checks': failed_checks_count,
            'last_sync_time': last_sync_time,
            'sources': gov_sources,
            'edit_source': edit_source_obj,
            'detected_changes': detected_changes,
            'recent_logs': recent_check_logs,
            'source_type_choices': GovernmentSource.SOURCE_TYPE_CHOICES,
            'monitored_field_choices': list(SchemeChange.FIELD_LABELS.items()),
        },
        'helpai_data': {
            'docs': KnowledgeDocument.objects.all()[:20],
            'faqs': FAQ.objects.all()[:20],
            'knowledge_entries': SchemeKnowledge.objects.all()[:25],
            'recent_sessions': ChatSession.objects.prefetch_related('messages').all()[:12],
            'unanswered_msgs': ChatMessage.objects.filter(is_unanswered=True).order_by('-created_at')[:15],
            'feedbacks': UserFeedback.objects.select_related('message', 'user').all()[:15],
            'popular_questions': popular_questions,
            'usage_logs': AIUsageLog.objects.all()[:20],
        },
        'categories': categories,
        'schemes': schemes_qs,
        'policy_q': policy_q,
        'edit_scheme': edit_scheme_obj,
        'level_choices': Scheme.LEVEL_CHOICES,
        'group_choices': Scheme.GROUP_CHOICES,
        'notifications': notifications,
        'edit_notif': edit_notif_obj,
        'users_list': users_qs,
        'user_q': user_q,
        'viewed_user': viewed_user_obj,
        'subscribers': subscribers,
        'kpi': {
            'total_users': total_users,
            'total_schemes': total_schemes,
            'active_notifications': active_notifications,
            'total_saved': total_saved,
        },
        'analytics': {
            'category_stats': category_stats,
            'most_saved_policies': most_saved_policies,
            'monthly_growth': monthly_growth,
            'notif_stats': notif_stats,
            'central_count': Scheme.objects.filter(level='Central').count(),
            'state_count': Scheme.objects.exclude(level='Central').count(),
            'published_count': Scheme.objects.filter(is_published=True).count(),
            'subscribers_count': subscribers.count(),
        },
    })
