"""
Database models for the Policy Connect application.

Defines scheme categories, government schemes, email subscribers,
homepage hero slides, singleton site settings, user profiles,
saved/bookmarked policies, and portal notifications.
"""

from django.conf import settings
from django.db import models


# --- Section: Scheme Category Model ---
class Category(models.Model):
    """Represents a government policy sector/category (e.g., Agriculture, Education)."""

    name = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)  # URL-friendly unique identifier
    total_count = models.IntegerField(default=0)  # Total indexed schemes displayed on UI
    icon = models.CharField(max_length=50, default='fa-folder')  # FontAwesome icon class

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return f"{self.name} ({self.total_count})"


# --- Section: Government Scheme Model ---
class Scheme(models.Model):
    """Stores details of a Central or State (Madhya Pradesh) government welfare scheme."""

    LEVEL_CHOICES = [
        ('Central', 'Central Government'),
        ('State (MP)', 'State Government (Madhya Pradesh)'),
    ]
    GROUP_CHOICES = [
        ('All', 'All Citizens'),
        ('Student', 'Student'),
        ('Farmer', 'Farmer'),
        ('Woman', 'Woman'),
        ('Entrepreneur', 'Entrepreneur / Business'),
        ('Senior Citizen', 'Senior Citizen'),
    ]

    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='schemes')
    title = models.CharField(max_length=255)
    ministry = models.CharField(max_length=255)
    level = models.CharField(max_length=50, choices=LEVEL_CHOICES, default='Central')
    target_group = models.CharField(max_length=100, choices=GROUP_CHOICES, default='All')
    max_income = models.IntegerField(default=1000000, help_text="Annual family income ceiling in INR")
    benefits = models.TextField()
    eligibility = models.TextField()
    documents = models.TextField()
    apply_procedure = models.TextField()
    official_url = models.URLField(default='https://www.myscheme.gov.in/')  # Verified .gov.in portal link
    document_file = models.FileField(upload_to='scheme_docs/', blank=True, null=True)
    is_published = models.BooleanField(default=True)
    is_new_update = models.BooleanField(default=False)  # Highlights scheme in Latest Updates ticker/badge
    is_discontinued = models.BooleanField(default=False)  # Only toggled via verified/approved update
    update_note = models.CharField(max_length=255, blank=True, default='')
    last_verified_at = models.DateTimeField(null=True, blank=True)
    recently_updated_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateField(auto_now=True)

    def __str__(self):
        return self.title


# --- Section: Email Alert Subscriber Model ---
class Subscriber(models.Model):
    """Stores citizens subscribed to email alerts for scheme updates."""

    email = models.EmailField(unique=True)
    preferred_category = models.CharField(max_length=150, default='All')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email


# --- Section: Home Hero Carousel Slide Model ---
class HeroSlide(models.Model):
    """Configurable hero banner slides displayed in the homepage carousel."""

    THEME_CHOICES = [
        ('slide-theme-1', 'Sky Blue & Warm Gold'),
        ('slide-theme-2', 'Fresh Green & Cream'),
        ('slide-theme-3', 'Rose & Soft Blue'),
        ('slide-theme-4', 'Lavender & Teal'),
    ]

    kicker = models.CharField(max_length=160, default='POLICY CONNECT | Digital Citizen Portal')
    title = models.CharField(max_length=200)
    highlight_text = models.CharField(max_length=120, blank=True, default='')
    description = models.TextField()
    primary_btn_text = models.CharField(max_length=80, default='Explore Sectors')
    primary_btn_url = models.CharField(max_length=255, default='#categories')
    secondary_btn_text = models.CharField(max_length=80, blank=True, default='')
    secondary_btn_url = models.CharField(max_length=255, blank=True, default='')
    theme = models.CharField(max_length=30, choices=THEME_CHOICES, default='slide-theme-1')
    badge_value = models.CharField(max_length=40, blank=True, default='')
    badge_label = models.CharField(max_length=100, blank=True, default='')
    order = models.PositiveIntegerField(default=1)  # Controls slide display sequence
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = "Home Hero Slide"
        verbose_name_plural = "Home Hero Slides"

    def __str__(self):
        return f"{self.order}. {self.title}"


# --- Section: Singleton Website Settings Model ---
class SiteSettings(models.Model):
    """Singleton model holding editable portal branding, About text, and footer credits."""
    topbar_text = models.CharField(
        max_length=200,
        default='भारत सरकार | Government of India • Citizen Welfare Portal',
    )
    portal_kicker = models.CharField(max_length=100, default='NATIONAL SCHEME DISCOVERY PORTAL')
    site_name = models.CharField(max_length=100, default='Policy Connect')
    site_tagline = models.CharField(
        max_length=160,
        default='One Nation, One Policy Platform • Central & State Schemes',
    )
    about_heading = models.CharField(max_length=100, default='About')
    about_paragraph_1 = models.TextField(
        default='Policy Connect is a National Citizen Portal that aims to offer one-stop search and discovery of Central & State (Madhya Pradesh) Government schemes.',
    )
    about_paragraph_2 = models.TextField(
        default='It provides an organised, citizen-friendly platform to discover scheme information based on sector, eligibility criteria, required documents, and step-by-step application procedures.',
    )
    about_paragraph_3 = models.TextField(
        default='The platform helps citizens find the right Government schemes for them and redirects directly to their verified official .gov.in portals — so there is no need to search across multiple scattered websites.',
    )
    about_card_title = models.CharField(max_length=120, default='One Nation, One Policy Platform')
    does_kicker = models.CharField(max_length=80, default='HOW IT WORKS')
    does_heading = models.CharField(max_length=140, default='What Policy Connect Actually Does')
    does_subheading = models.CharField(
        max_length=255,
        default='Everything you need to discover schemes, verify eligibility, and apply on official .gov.in portals.',
    )
    footer_about = models.TextField(
        default='A centralised citizen portal to discover verified Central and State Government welfare schemes, check eligibility, and navigate directly to official .gov.in portals.',
    )
    footer_credits_title = models.CharField(
        max_length=140,
        default='Developed by: Rahul Charmkar & Team',
    )
    footer_credits_details = models.TextField(
        default='Sagar Institute of Science & Technology (SISTec), Bhopal | Dept. of CSE — Artificial Intelligence & Data Science | Coordinator: Prof. Ruchi Jain',
    )
    footer_copyright = models.CharField(
        max_length=255,
        default='© 2026 Policy Connect — Citizen Welfare & Scheme Discovery Portal. All scheme applications redirect to their respective official government websites.',
    )

    class Meta:
        verbose_name = "Website Settings"
        verbose_name_plural = "Website Settings"

    def __str__(self):
        return f"{self.site_name} Settings"

    @classmethod
    def get_solo(cls):
        """Return the single SiteSettings row (pk=1), creating it with defaults if missing."""
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


# --- Section: Citizen User Profile Model ---
class UserProfile(models.Model):
    """Stores citizen demographics (group, state, income) for personalized scheme matching."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=20, blank=True, default='')
    state = models.CharField(max_length=80, default='Madhya Pradesh')
    district = models.CharField(max_length=80, blank=True, default='')
    citizen_group = models.CharField(max_length=100, choices=Scheme.GROUP_CHOICES, default='All')
    annual_income = models.IntegerField(default=300000, help_text="Annual family income in INR")
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile: {self.user.username}"


# --- Section: Saved / Bookmarked Policy Model ---
class SavedPolicy(models.Model):
    """Links a user to a bookmarked Scheme with optional personal notes."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='saved_policies')
    scheme = models.ForeignKey(Scheme, on_delete=models.CASCADE, related_name='saved_by_users')
    notes = models.CharField(max_length=255, blank=True, default='')
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'scheme')  # Prevent duplicate bookmarks of the same scheme
        ordering = ['-saved_at']
        verbose_name_plural = "Saved Policies"

    def __str__(self):
        return f"{self.user.username} -> {self.scheme.title}"


# --- Section: Portal Notification & Read Tracking Models ---
class PortalNotification(models.Model):
    """Broadcast notifications (scheme updates, announcements, deadlines) shown to users."""

    TYPE_CHOICES = [
        ('scheme_update', 'Scheme Update'),
        ('announcement', 'Portal Announcement'),
        ('deadline', 'Deadline Alert'),
    ]

    title = models.CharField(max_length=200)
    message = models.TextField()
    scheme = models.ForeignKey(Scheme, null=True, blank=True, on_delete=models.SET_NULL, related_name='notifications')
    notif_type = models.CharField(max_length=30, choices=TYPE_CHOICES, default='announcement')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class UserNotificationRead(models.Model):
    """Tracks which PortalNotification entries a user has already marked as read."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='read_notifications')
    notification = models.ForeignKey(PortalNotification, on_delete=models.CASCADE, related_name='read_by')
    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'notification')

    def __str__(self):
        return f"{self.user.username} read {self.notification.title}"


# --- Section: HelpAI Conversation, RAG Knowledge Base, Feedback & Usage Models ---
class ChatSession(models.Model):
    """Stores a persistent HelpAI conversation session for a logged-in user or anonymous visitor."""

    MODE_CHOICES = [
        ('auto', 'Auto Mode'),
        ('simple', 'Simple Explanation'),
        ('detailed', 'Detailed Explanation'),
        ('technical', 'Technical Explanation'),
    ]

    session_key = models.CharField(max_length=64, unique=True, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='helpai_sessions'
    )
    preferred_language = models.CharField(max_length=20, default='auto')
    response_mode = models.CharField(max_length=20, choices=MODE_CHOICES, default='auto')
    user_category = models.CharField(max_length=60, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        owner = self.user.username if self.user else 'Guest'
        return f"HelpAI Session ({owner} - {self.session_key[:8]})"


class ChatMessage(models.Model):
    """Stores individual user and assistant turns within a ChatSession."""

    ROLE_CHOICES = [
        ('user', 'User'),
        ('assistant', 'Assistant'),
    ]

    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name='messages')
    role = models.CharField(max_length=15, choices=ROLE_CHOICES)
    content = models.TextField()
    detected_language = models.CharField(max_length=20, blank=True, default='en')
    response_mode = models.CharField(max_length=20, blank=True, default='auto')
    source_type = models.CharField(max_length=30, blank=True, default='local')
    is_unanswered = models.BooleanField(default=False)
    retrieved_sources = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']

    def __str__(self):
        return f"[{self.role}] {self.content[:50]}"


class SchemeKnowledge(models.Model):
    """Structured verified government scheme knowledge record used by the RAG retriever."""

    scheme = models.ForeignKey(Scheme, null=True, blank=True, on_delete=models.SET_NULL, related_name='knowledge_entries')
    scheme_name = models.CharField(max_length=255, unique=True)
    description = models.TextField()
    objectives = models.TextField(blank=True, default='')
    eligibility = models.TextField()
    benefits = models.TextField()
    required_documents = models.TextField()
    application_procedure = models.TextField()
    important_dates = models.CharField(max_length=255, blank=True, default='Open year-round / check official portal')
    official_website = models.URLField(default='https://www.myscheme.gov.in/')
    source_document = models.CharField(max_length=255, blank=True, default='Official Government Portal')
    last_verified_date = models.DateField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['scheme_name']
        verbose_name_plural = "Scheme Knowledge Entries"

    def __str__(self):
        return self.scheme_name


class KnowledgeDocument(models.Model):
    """Uploaded government PDF/text document indexed into chunks for HelpAI RAG retrieval."""

    title = models.CharField(max_length=255)
    file = models.FileField(upload_to='knowledge_docs/')
    extracted_text = models.TextField(blank=True, default='')
    chunk_count = models.PositiveIntegerField(default=0)
    is_indexed = models.BooleanField(default=False)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.title} ({self.chunk_count} chunks)"


class FAQ(models.Model):
    """Admin-managed Frequently Asked Questions with both Simple and Detailed answers."""

    question = models.CharField(max_length=300)
    answer_simple = models.TextField()
    answer_detailed = models.TextField(blank=True, default='')
    category_tag = models.CharField(max_length=80, default='General')
    language = models.CharField(max_length=20, default='en')
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = "HelpAI FAQ"
        verbose_name_plural = "HelpAI FAQs"

    def __str__(self):
        return self.question


class UserFeedback(models.Model):
    """Stores citizen helpful/not-helpful ratings and optional comments on HelpAI replies."""

    RATING_CHOICES = [
        ('helpful', 'Helpful'),
        ('not_helpful', 'Not Helpful'),
    ]

    message = models.ForeignKey(ChatMessage, on_delete=models.CASCADE, related_name='feedbacks')
    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name='feedbacks')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    rating = models.CharField(max_length=20, choices=RATING_CHOICES)
    comment = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.rating} on msg #{self.message_id}"


class AIUsageLog(models.Model):
    """Tracks LLM/RAG API usage, latency, and errors for admin monitoring."""

    STATUS_CHOICES = [
        ('success', 'Success'),
        ('error', 'Error'),
        ('rate_limited', 'Rate Limited'),
        ('invalid_key', 'Invalid API Key'),
        ('fallback', 'Local RAG Fallback'),
    ]

    provider = models.CharField(max_length=30, default='local')
    model_name = models.CharField(max_length=80, blank=True, default='')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='success')
    latency_ms = models.PositiveIntegerField(default=0)
    error_message = models.CharField(max_length=300, blank=True, default='')
    query_preview = models.CharField(max_length=200, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.provider} ({self.status}) - {self.latency_ms}ms"


# --- Section: Government Scheme Automatic Monitoring & Change Detection Models ---
class GovernmentSource(models.Model):
    """Registered official government data source monitored for scheme updates."""

    SOURCE_TYPE_CHOICES = [
        ('data_gov_in', 'data.gov.in Official API'),
        ('dept_api', 'Official Department JSON API'),
        ('rss_feed', 'Official RSS / Atom Feed'),
        ('webpage', 'Official Government Webpage (robots.txt checked)'),
        ('pdf_circular', 'Official Government PDF / Circular'),
        ('manual', 'Manual Source Verification'),
    ]

    STATUS_CHOICES = [
        ('never', 'Never Checked'),
        ('success', 'Synchronized'),
        ('failed', 'Failed'),
        ('manual_required', 'Manual Verification Required'),
    ]

    scheme = models.ForeignKey(Scheme, on_delete=models.CASCADE, related_name='monitoring_sources')
    name = models.CharField(max_length=200)
    source_type = models.CharField(max_length=30, choices=SOURCE_TYPE_CHOICES, default='webpage')
    source_url = models.URLField(max_length=500)
    api_key_env_var = models.CharField(
        max_length=100,
        blank=True,
        default='',
        help_text="Name of environment variable holding the API key (never store raw keys here).",
    )
    field_mapping = models.JSONField(
        default=dict,
        blank=True,
        help_text="Optional JSON mapping from source payload keys to Scheme fields.",
    )
    monitoring_enabled = models.BooleanField(default=True)
    check_interval_hours = models.PositiveIntegerField(default=6)
    last_checked_at = models.DateTimeField(null=True, blank=True)
    last_success_at = models.DateTimeField(null=True, blank=True)
    last_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='never')
    last_error = models.TextField(blank=True, default='')
    last_content_hash = models.CharField(max_length=64, blank=True, default='')
    last_snapshot = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['scheme__title', 'name']
        unique_together = ('scheme', 'source_url')

    def __str__(self):
        return f"{self.name} ({self.scheme.title})"


class SourceCheckLog(models.Model):
    """Audit log recording every automated or manual source synchronization check."""

    STATUS_CHOICES = [
        ('success', 'Success'),
        ('no_change', 'No Change'),
        ('failed', 'Failed'),
        ('manual_required', 'Manual Verification Required'),
    ]

    source = models.ForeignKey(GovernmentSource, on_delete=models.CASCADE, related_name='check_logs')
    scheme = models.ForeignKey(Scheme, on_delete=models.CASCADE, related_name='source_check_logs')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='success')
    http_status = models.IntegerField(null=True, blank=True)
    changes_detected = models.PositiveIntegerField(default=0)
    error_message = models.TextField(blank=True, default='')
    checked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-checked_at']

    def __str__(self):
        return f"{self.source.name} [{self.status}] @ {self.checked_at:%Y-%m-%d %H:%M}"


class SchemeChange(models.Model):
    """Detected change in a government scheme awaiting or having received admin verification."""

    CHANGE_TYPE_CHOICES = [
        ('modified', 'Modified'),
        ('added', 'Added'),
        ('removed', 'Removed / Discontinued'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending Verification'),
        ('approved', 'Approved & Published'),
        ('rejected', 'Rejected'),
    ]

    FIELD_LABELS = {
        'title': 'Scheme Title',
        'ministry': 'Ministry / Department',
        'benefits': 'Benefits / Financial Assistance',
        'eligibility': 'Eligibility Criteria',
        'documents': 'Required Documents',
        'apply_procedure': 'Application Procedure / Guidelines',
        'max_income': 'Annual Income Ceiling (INR)',
        'official_url': 'Official Portal URL',
        'update_note': 'Deadline / Update Note',
        'is_discontinued': 'Scheme Application Status',
    }

    scheme = models.ForeignKey(Scheme, on_delete=models.CASCADE, related_name='changes')
    source = models.ForeignKey(
        GovernmentSource, null=True, blank=True, on_delete=models.SET_NULL, related_name='detected_changes'
    )
    field_name = models.CharField(max_length=100)
    change_type = models.CharField(max_length=20, choices=CHANGE_TYPE_CHOICES, default='modified')
    previous_value = models.TextField(blank=True, default='')
    new_value = models.TextField(blank=True, default='')
    source_url = models.URLField(max_length=500, default='https://www.myscheme.gov.in/')
    change_hash = models.CharField(max_length=64, db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    detected_at = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='reviewed_scheme_changes',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_note = models.CharField(max_length=255, blank=True, default='')
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-detected_at', '-id']

    @property
    def field_label(self):
        return self.FIELD_LABELS.get(self.field_name, self.field_name.replace('_', ' ').title())

    def __str__(self):
        return f"{self.scheme.title} | {self.field_label} ({self.status})"
