"""
Authentication, Citizen User Dashboard, Bookmark API, and Staff Admin Dashboard views.

Supports login via username, email, or phone number; citizen profile & saved
policy management; notification read tracking; and staff CRUD/analytics.
"""

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import (
    AIUsageLog,
    Category,
    ChatMessage,
    ChatSession,
    FAQ,
    KnowledgeDocument,
    PortalNotification,
    SavedPolicy,
    Scheme,
    SchemeKnowledge,
    Subscriber,
    UserFeedback,
    UserNotificationRead,
    UserProfile,
)
from .rag_engine import (
    chunk_text,
    extract_text_from_document,
    invalidate_rag_cache,
    seed_default_knowledge_if_empty,
    validate_uploaded_document,
)


# --- Section: Profile & Notification Seeding Helpers ---
def _ensure_profile(user):
    """Fetch or create a UserProfile for the given user."""
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile


def _seed_notifications_if_empty():
    """Populate initial portal notifications from recently updated schemes if none exist."""
    if PortalNotification.objects.exists():
        return
    updated_schemes = Scheme.objects.filter(is_new_update=True)[:6]
    for s in updated_schemes:
        PortalNotification.objects.create(
            title=f"Scheme Update: {s.title}",
            message=s.update_note or f"New guidelines and application details updated for {s.title}.",
            scheme=s,
            notif_type='scheme_update',
            is_active=True,
        )
    if not PortalNotification.objects.exists():
        PortalNotification.objects.create(
            title="Welcome to PolicyConnect",
            message="Discover Central and State Government welfare schemes, check eligibility, and bookmark policies in your dashboard.",
            notif_type='announcement',
            is_active=True,
        )


# --- Section: Authentication Views (Login, Register, Logout) ---
def user_login(request):
    """Handle both Sign In (by username, phone, or email) and Sign Up on the auth page."""
    if request.user.is_authenticated:
        return redirect('user_dashboard')

    next_url = request.GET.get('next') or request.POST.get('next') or ''
    active_mode = request.GET.get('mode', 'signin')

    if request.method == 'POST':
        form_mode = request.POST.get('form_mode', 'signin')

        if form_mode == 'signup':
            active_mode = 'signup'
            username = request.POST.get('username', '').strip()
            email = request.POST.get('email', '').strip()
            phone = request.POST.get('phone', '').strip()
            first_name = request.POST.get('first_name', '').strip()
            last_name = request.POST.get('last_name', '').strip()
            password = request.POST.get('password', '')
            confirm_password = request.POST.get('confirm_password', '')
            citizen_group = request.POST.get('citizen_group', 'All')
            state = request.POST.get('state', 'Madhya Pradesh').strip() or 'Madhya Pradesh'

            if not username or not password:
                messages.error(request, 'Username and password are required.')
            elif password != confirm_password:
                messages.error(request, 'Passwords do not match.')
            elif User.objects.filter(username=username).exists():
                messages.error(request, 'That username is already taken.')
            else:
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                )
                UserProfile.objects.create(
                    user=user,
                    phone=phone,
                    citizen_group=citizen_group,
                    state=state,
                )
                messages.success(request, 'Account created successfully! Please Sign In to open your User Dashboard.')
                return redirect('user_login')
        else:
            identifier = (
                request.POST.get('identifier')
                or request.POST.get('username')
                or ''
            ).strip()
            password = request.POST.get('password', '')

            resolved_username = identifier
            if identifier and not User.objects.filter(username=identifier).exists():
                profile_match = UserProfile.objects.select_related('user').filter(phone=identifier).first()
                if profile_match:
                    resolved_username = profile_match.user.username
                else:
                    email_match = User.objects.filter(email__iexact=identifier).first()
                    if email_match:
                        resolved_username = email_match.username

            user = authenticate(request, username=resolved_username, password=password)
            if user is not None:
                login(request, user)
                _ensure_profile(user)
                if next_url:
                    return redirect(next_url)
                if user.is_staff:
                    return redirect('admin_dashboard')
                return redirect('user_dashboard')
            messages.error(request, 'Invalid credentials. Please check your Mobile / Username / Email and PIN/Password.')

    return render(request, 'auth/login.html', {
        'next_url': next_url,
        'active_mode': active_mode,
        'group_choices': Scheme.GROUP_CHOICES,
    })


def user_register(request):
    """Register a new citizen account and create its associated UserProfile."""
    if request.user.is_authenticated:
        return redirect('user_dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        citizen_group = request.POST.get('citizen_group', 'All')
        state = request.POST.get('state', 'Madhya Pradesh').strip() or 'Madhya Pradesh'

        if not username or not password:
            messages.error(request, 'Username and password are required.')
        elif password != confirm_password:
            messages.error(request, 'Passwords do not match.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'That username is already taken.')
        else:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
            )
            UserProfile.objects.create(
                user=user,
                phone=phone,
                citizen_group=citizen_group,
                state=state,
            )
            messages.success(request, 'Account created successfully! Please Sign In to open your User Dashboard.')
            return redirect('user_login')

    return render(request, 'auth/register.html', {
        'group_choices': Scheme.GROUP_CHOICES,
    })


def user_logout(request):
    """Sign out the current user and redirect to the homepage."""
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('index')


# --- Section: Citizen User Dashboard ---
@login_required(login_url='user_login')
def user_dashboard(request):
    """Render and handle POST actions for the citizen's personal dashboard (profile, saved policies, notifications, recommendations)."""
    profile = _ensure_profile(request.user)
    _seed_notifications_if_empty()

    active_tab = request.GET.get('tab', 'overview')
    if active_tab not in ('overview', 'profile', 'saved', 'notifications', 'guide'):
        active_tab = 'overview'

    if request.method == 'POST':
        action = request.POST.get('action', '')
        if action == 'update_profile':
            request.user.first_name = request.POST.get('first_name', '').strip()
            request.user.last_name = request.POST.get('last_name', '').strip()
            request.user.email = request.POST.get('email', '').strip()
            request.user.save()

            profile.phone = request.POST.get('phone', '').strip()
            profile.state = request.POST.get('state', 'Madhya Pradesh').strip() or 'Madhya Pradesh'
            profile.district = request.POST.get('district', '').strip()
            profile.citizen_group = request.POST.get('citizen_group', 'All')
            try:
                profile.annual_income = int(request.POST.get('annual_income') or 300000)
            except ValueError:
                profile.annual_income = 300000
            profile.save()
            messages.success(request, 'Your profile has been updated successfully.')
            return redirect('/user-dashboard/?tab=profile')

        elif action == 'remove_saved':
            saved_id = request.POST.get('saved_id')
            SavedPolicy.objects.filter(id=saved_id, user=request.user).delete()
            messages.info(request, 'Scheme removed from your saved policies.')
            return redirect('/user-dashboard/?tab=saved')

        elif action == 'update_note':
            saved_id = request.POST.get('saved_id')
            note = request.POST.get('notes', '').strip()[:255]
            SavedPolicy.objects.filter(id=saved_id, user=request.user).update(notes=note)
            messages.success(request, 'Note updated.')
            return redirect('/user-dashboard/?tab=saved')

        elif action == 'mark_all_read':
            active_notifs = PortalNotification.objects.filter(is_active=True)
            for n in active_notifs:
                UserNotificationRead.objects.get_or_create(user=request.user, notification=n)
            messages.success(request, 'All notifications marked as read.')
            return redirect('/user-dashboard/?tab=notifications')

        elif action == 'mark_single_read':
            notif_id = request.POST.get('notif_id')
            notif = PortalNotification.objects.filter(id=notif_id).first()
            if notif:
                UserNotificationRead.objects.get_or_create(user=request.user, notification=notif)
            return redirect('/user-dashboard/?tab=notifications')

    saved_policies = SavedPolicy.objects.filter(user=request.user).select_related('scheme', 'scheme__category')
    notifications = PortalNotification.objects.filter(is_active=True).select_related('scheme')
    read_ids = set(
        UserNotificationRead.objects.filter(user=request.user).values_list('notification_id', flat=True)
    )
    unread_count = sum(1 for n in notifications if n.id not in read_ids)

    recommended_schemes = Scheme.objects.select_related('category').filter(
        max_income__gte=profile.annual_income
    )
    if profile.citizen_group != 'All':
        recommended_schemes = recommended_schemes.filter(
            Q(target_group=profile.citizen_group) | Q(target_group='All')
        )
    recommended_schemes = recommended_schemes[:6]

    latest_update_scheme = Scheme.objects.filter(is_new_update=True).order_by('-updated_at', '-id').first() or Scheme.objects.order_by('-id').first()

    return render(request, 'dashboards/user_dashboard.html', {
        'active_tab': active_tab,
        'profile': profile,
        'group_choices': Scheme.GROUP_CHOICES,
        'saved_policies': saved_policies,
        'saved_count': saved_policies.count(),
        'notifications': notifications,
        'read_ids': read_ids,
        'unread_count': unread_count,
        'recommended_schemes': recommended_schemes,
        'latest_update_scheme': latest_update_scheme,
    })


# --- Section: Bookmark / Save Policy Toggle API ---
@require_POST
def api_toggle_save(request, scheme_id):
    """AJAX endpoint to bookmark or unbookmark a scheme for the authenticated user."""
    if not request.user.is_authenticated:
        return JsonResponse({
            'ok': False,
            'login_required': True,
            'login_url': f'/login/?next=/scheme/{scheme_id}/',
            'message': 'Please sign in to bookmark schemes.',
        }, status=401)

    scheme = get_object_or_404(Scheme, id=scheme_id)
    existing = SavedPolicy.objects.filter(user=request.user, scheme=scheme).first()
    if existing:
        existing.delete()
        saved = False
    else:
        SavedPolicy.objects.create(user=request.user, scheme=scheme)
        saved = True

    count = SavedPolicy.objects.filter(user=request.user).count()
    return JsonResponse({
        'ok': True,
        'saved': saved,
        'saved_count': count,
    })


# --- Section: Staff / Admin Dashboard ---
@login_required(login_url='user_login')
def admin_dashboard(request):
    """Staff-only portal dashboard for managing schemes, notifications, users, and viewing analytics."""
    if not request.user.is_staff:
        messages.error(request, 'Admin access is required to view the Admin Dashboard.')
        return redirect('user_dashboard')

    admin_profile = _ensure_profile(request.user)
    _seed_notifications_if_empty()

    active_tab = request.GET.get('tab', 'overview')
    if active_tab not in ('overview', 'policies', 'notifications', 'users', 'analytics', 'helpai', 'profile'):
        active_tab = 'overview'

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

    # Queries for rendering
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

    # Analytics & Overview Stats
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

    return render(request, 'dashboards/admin_dashboard.html', {
        'active_tab': active_tab,
        'admin_profile': admin_profile,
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
