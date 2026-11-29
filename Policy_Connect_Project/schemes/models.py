from django.conf import settings
from django.db import models


# --- Section: Scheme Category Model ---
class Category(models.Model):
    name = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    total_count = models.IntegerField(default=0)
    icon = models.CharField(max_length=50, default='fa-folder')

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return f"{self.name} ({self.total_count})"


# --- Section: Government Scheme Model ---
class Scheme(models.Model):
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
    official_url = models.URLField(default='https://www.myscheme.gov.in/')
    document_file = models.FileField(upload_to='scheme_docs/', blank=True, null=True)
    is_published = models.BooleanField(default=True)
    is_new_update = models.BooleanField(default=False)
    update_note = models.CharField(max_length=255, blank=True, default='')
    updated_at = models.DateField(auto_now=True)

    def __str__(self):
        return self.title


# --- Section: Email Alert Subscriber Model ---
class Subscriber(models.Model):
    email = models.EmailField(unique=True)
    preferred_category = models.CharField(max_length=150, default='All')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email


# --- Section: Home Hero Carousel Slide Model ---
class HeroSlide(models.Model):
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
    order = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = "Home Hero Slide"
        verbose_name_plural = "Home Hero Slides"

    def __str__(self):
        return f"{self.order}. {self.title}"


# --- Section: Singleton Website Settings Model ---
class SiteSettings(models.Model):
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
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


# --- Section: Citizen User Profile Model ---
class UserProfile(models.Model):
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
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='saved_policies')
    scheme = models.ForeignKey(Scheme, on_delete=models.CASCADE, related_name='saved_by_users')
    notes = models.CharField(max_length=255, blank=True, default='')
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'scheme')
        ordering = ['-saved_at']
        verbose_name_plural = "Saved Policies"

    def __str__(self):
        return f"{self.user.username} -> {self.scheme.title}"


# --- Section: Portal Notification & Read Tracking Models ---
class PortalNotification(models.Model):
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
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='read_notifications')
    notification = models.ForeignKey(PortalNotification, on_delete=models.CASCADE, related_name='read_by')
    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'notification')

    def __str__(self):
        return f"{self.user.username} read {self.notification.title}"
