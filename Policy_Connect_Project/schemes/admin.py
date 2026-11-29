import csv
from django.contrib import admin
from django.http import HttpResponse
from .models import Category, Scheme, Subscriber, HeroSlide, SiteSettings, UserProfile, SavedPolicy, PortalNotification

# --- Section: Admin Branding ---
admin.site.site_header = "Policy Connect — Admin Panel"
admin.site.site_title = "Policy Connect Admin"
admin.site.index_title = "Manage Categories, Schemes, Official Links & Subscribers"


# --- Section: Category & Inline Scheme Admin ---
class SchemeInline(admin.TabularInline):
    model = Scheme
    extra = 1
    fields = ('title', 'level', 'target_group', 'official_url', 'is_new_update')
    show_change_link = True


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'total_count', 'icon', 'verified_schemes_count')
    list_editable = ('total_count', 'icon')
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [SchemeInline]

    @admin.display(description='Added Schemes')
    def verified_schemes_count(self, obj):
        return obj.schemes.count()


# --- Section: Scheme Bulk Actions & Admin ---
@admin.action(description="Mark selected schemes as Latest Update")
def mark_latest_update(modeladmin, request, queryset):
    queryset.update(is_new_update=True)


@admin.action(description="Clear Latest Update badge from selected schemes")
def clear_latest_update(modeladmin, request, queryset):
    queryset.update(is_new_update=False)


@admin.register(Scheme)
class SchemeAdmin(admin.ModelAdmin):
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
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="policy_connect_subscribers.csv"'
    writer = csv.writer(response)
    writer.writerow(['Email', 'Preferred Category', 'Subscribed At'])
    for sub in queryset:
        writer.writerow([sub.email, sub.preferred_category, sub.created_at])
    return response


@admin.register(Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = ('email', 'preferred_category', 'created_at')
    list_filter = ('preferred_category', 'created_at')
    search_fields = ('email', 'preferred_category')
    actions = [export_subscribers_csv]


# --- Section: Hero Slide & Site Settings Admin ---
@admin.register(HeroSlide)
class HeroSlideAdmin(admin.ModelAdmin):
    list_display = ('order', 'title', 'highlight_text', 'theme', 'is_active')
    list_display_links = ('title',)
    list_editable = ('order', 'theme', 'is_active')
    list_filter = ('is_active', 'theme')
    search_fields = ('title', 'highlight_text', 'description')


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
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
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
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
