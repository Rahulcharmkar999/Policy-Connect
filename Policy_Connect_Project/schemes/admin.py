"""
Django Admin configuration for Policy Connect.

Registers Category, Scheme, Subscriber, HeroSlide, SiteSettings,
UserProfile, SavedPolicy, and PortalNotification with custom list views,
inline editing, and bulk actions (CSV export & update badges).
"""

import csv
from django.contrib import admin
from django.http import HttpResponse
from .models import (
    AIUsageLog,
    Category,
    ChatMessage,
    ChatSession,
    FAQ,
    GovernmentSource,
    HeroSlide,
    KnowledgeDocument,
    PortalNotification,
    SavedPolicy,
    Scheme,
    SchemeChange,
    SchemeKnowledge,
    SiteSettings,
    SourceCheckLog,
    Subscriber,
    UserFeedback,
    UserProfile,
)

# --- Section: Admin Branding ---
admin.site.site_header = "Policy Connect — Admin Panel"
admin.site.site_title = "Policy Connect Admin"
admin.site.index_title = "Manage Categories, Schemes, Official Links & Subscribers"


# --- Section: Category & Inline Scheme Admin ---
class SchemeInline(admin.TabularInline):
    """Allows quick editing/adding of schemes directly inside a Category page."""

    model = Scheme
    extra = 1
    fields = ('title', 'level', 'target_group', 'official_url', 'is_new_update')
    show_change_link = True


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Admin configuration for policy Categories."""

    list_display = ('name', 'slug', 'total_count', 'icon', 'verified_schemes_count')
    list_editable = ('total_count', 'icon')
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [SchemeInline]

    @admin.display(description='Added Schemes')
    def verified_schemes_count(self, obj):
        """Return the number of Scheme records linked to this category."""
        return obj.schemes.count()


# --- Section: Scheme Bulk Actions & Admin ---
@admin.action(description="Mark selected schemes as Latest Update")
def mark_latest_update(modeladmin, request, queryset):
    """Bulk action to flag selected schemes with the 'Latest Update' badge."""
    queryset.update(is_new_update=True)


@admin.action(description="Clear Latest Update badge from selected schemes")
def clear_latest_update(modeladmin, request, queryset):
    """Bulk action to remove the 'Latest Update' badge from selected schemes."""
    queryset.update(is_new_update=False)


@admin.register(Scheme)
class SchemeAdmin(admin.ModelAdmin):
    """Admin configuration for Government Schemes."""
    list_display = (
        'title', 'category', 'level', 'target_group',
        'max_income', 'is_new_update', 'updated_at',
    )
    list_editable = ('level', 'target_group', 'is_new_update')
    list_filter = ('category', 'level', 'target_group', 'is_new_update')
    search_fields = ('title', 'ministry', 'benefits', 'eligibility', 'documents', 'official_url')
    actions = [mark_latest_update, clear_latest_update]
    fieldsets = (
        ('Basic Information', {
            'fields': ('category', 'title', 'ministry', 'level', 'target_group', 'max_income')
        }),
        ('Benefits, Eligibility & Documents', {
            'fields': ('benefits', 'eligibility', 'documents', 'apply_procedure')
        }),
        ('Official Website & Live Updates', {
            'fields': ('official_url', 'is_new_update', 'update_note')
        }),
    )


# --- Section: Subscriber Export & Admin ---
@admin.action(description="Export selected subscribers to CSV")
def export_subscribers_csv(modeladmin, request, queryset):
    """Download selected email subscribers as a CSV file."""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="policy_connect_subscribers.csv"'
    writer = csv.writer(response)
    writer.writerow(['Email', 'Preferred Category', 'Subscribed At'])
    for sub in queryset:
        writer.writerow([sub.email, sub.preferred_category, sub.created_at])
    return response


@admin.register(Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    """Admin configuration for email alert Subscribers."""

    list_display = ('email', 'preferred_category', 'created_at')
    list_filter = ('preferred_category', 'created_at')
    search_fields = ('email', 'preferred_category')
    actions = [export_subscribers_csv]


# --- Section: Hero Slide & Site Settings Admin ---
@admin.register(HeroSlide)
class HeroSlideAdmin(admin.ModelAdmin):
    """Admin configuration for homepage hero carousel slides."""

    list_display = ('order', 'title', 'highlight_text', 'theme', 'is_active')
    list_display_links = ('title',)
    list_editable = ('order', 'theme', 'is_active')
    list_filter = ('is_active', 'theme')
    search_fields = ('title', 'highlight_text', 'description')


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    """Admin configuration for the singleton SiteSettings model."""

    fieldsets = (
        ('Header & Topbar', {
            'fields': ('topbar_text', 'portal_kicker', 'site_name', 'site_tagline')
        }),
        ('About Section', {
            'fields': ('about_heading', 'about_paragraph_1', 'about_paragraph_2', 'about_paragraph_3', 'about_card_title')
        }),
        ('What Policy Connect Does Section', {
            'fields': ('does_kicker', 'does_heading', 'does_subheading')
        }),
        ('Footer & Credits', {
            'fields': ('footer_about', 'footer_credits_title', 'footer_credits_details', 'footer_copyright')
        }),
    )

    def has_add_permission(self, request):
        """Allow creating SiteSettings only if no record exists yet (singleton)."""
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        """Prevent deleting the singleton SiteSettings record."""
        return False


# --- Section: User Profile, Saved Policies & Notification Admin ---
@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'citizen_group', 'state', 'annual_income', 'phone')
    list_filter = ('citizen_group', 'state')
    search_fields = ('user__username', 'user__email', 'phone', 'district')


@admin.register(SavedPolicy)
class SavedPolicyAdmin(admin.ModelAdmin):
    list_display = ('user', 'scheme', 'saved_at')
    search_fields = ('user__username', 'scheme__title')


@admin.register(PortalNotification)
class PortalNotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'notif_type', 'scheme', 'is_active', 'created_at')
    list_filter = ('notif_type', 'is_active')
    list_editable = ('is_active',)
    search_fields = ('title', 'message')


# --- Section: HelpAI Knowledge Base, Chat Logs & Feedback Admin ---
@admin.register(SchemeKnowledge)
class SchemeKnowledgeAdmin(admin.ModelAdmin):
    list_display = ('scheme_name', 'official_website', 'last_verified_date', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('scheme_name', 'description', 'eligibility', 'benefits')


@admin.register(KnowledgeDocument)
class KnowledgeDocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'chunk_count', 'is_indexed', 'uploaded_by', 'uploaded_at')
    list_filter = ('is_indexed',)
    search_fields = ('title',)


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ('question', 'category_tag', 'language', 'order', 'is_active')
    list_filter = ('category_tag', 'language', 'is_active')
    list_editable = ('order', 'is_active')
    search_fields = ('question', 'answer_simple', 'answer_detailed')


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ('session_key', 'user', 'preferred_language', 'response_mode', 'updated_at')
    list_filter = ('preferred_language', 'response_mode')


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ('session', 'role', 'detected_language', 'source_type', 'is_unanswered', 'created_at')
    list_filter = ('role', 'source_type', 'is_unanswered')
    search_fields = ('content',)


@admin.register(UserFeedback)
class UserFeedbackAdmin(admin.ModelAdmin):
    list_display = ('rating', 'message', 'user', 'created_at')
    list_filter = ('rating',)


@admin.register(AIUsageLog)
class AIUsageLogAdmin(admin.ModelAdmin):
    list_display = ('provider', 'model_name', 'status', 'latency_ms', 'created_at')
    list_filter = ('provider', 'status')
    search_fields = ('query_preview', 'error_message')


@admin.register(GovernmentSource)
class GovernmentSourceAdmin(admin.ModelAdmin):
    list_display = ('name', 'scheme', 'source_type', 'monitoring_enabled', 'last_status', 'last_checked_at')
    list_filter = ('source_type', 'monitoring_enabled', 'last_status')
    search_fields = ('name', 'scheme__title', 'source_url')


@admin.register(SourceCheckLog)
class SourceCheckLogAdmin(admin.ModelAdmin):
    list_display = ('source', 'scheme', 'status', 'changes_detected', 'http_status', 'checked_at')
    list_filter = ('status',)
    search_fields = ('source__name', 'scheme__title', 'error_message')


@admin.register(SchemeChange)
class SchemeChangeAdmin(admin.ModelAdmin):
    list_display = ('scheme', 'field_name', 'change_type', 'status', 'detected_at', 'reviewed_by')
    list_filter = ('status', 'change_type', 'field_name')
    search_fields = ('scheme__title', 'previous_value', 'new_value', 'source_url')
