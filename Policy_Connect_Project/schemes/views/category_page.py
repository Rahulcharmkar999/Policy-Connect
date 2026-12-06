"""
Category / Sector Detail page view for Policy Connect.

Displays localized banner, highlights, and all schemes within a selected sector.
"""

from django.shortcuts import get_object_or_404, render

from ..i18n import get_request_language, localize_category, localize_scheme
from ..models import Category, Scheme
from .seed_initial_data import seed_initial_data


CATEGORY_BANNERS = {
    'agriculture-rural-environment': {
        'theme': 'cat-theme-agriculture',
        'bg_image': 'images/banners/agriculture.jpg',
        'gov_all_schemes_url': 'https://agriwelfare.gov.in/',
        'kicker_en': 'AGRICULTURE & FARMER WELFARE',
        'kicker_hi': 'कृषि एवं किसान कल्याण',
        'subtitle_en': 'Direct income support, crop insurance, soil health, and rural livelihood schemes for Indian farmers.',
        'subtitle_hi': 'भारतीय किसानों के लिए प्रत्यक्ष आय सहायता, फसल बीमा, मृदा स्वास्थ्य और ग्रामीण आजीविका योजनाएं।',
        'highlights_en': [
            ('fa-indian-rupee-sign', 'Direct Benefit Transfer'),
            ('fa-wheat-awn', 'Crop Insurance & MSP'),
            ('fa-tractor', 'Farm Equipment Subsidies'),
        ],
        'highlights_hi': [
            ('fa-indian-rupee-sign', 'प्रत्यक्ष लाभ अंतरण'),
            ('fa-wheat-awn', 'फसल बीमा एवं एमएसपी'),
            ('fa-tractor', 'कृषि उपकरण सब्सिडी'),
        ],
    },
    'business-self-employed': {
        'theme': 'cat-theme-business',
        'bg_image': 'images/banners/business.jpg',
        'gov_all_schemes_url': 'https://msme.gov.in/all-schemes',
        'kicker_en': 'MSME, STARTUPS & SELF-EMPLOYMENT',
        'kicker_hi': 'एमएसएमई, स्टार्टअप एवं स्वरोजगार',
        'subtitle_en': 'Collateral-free business loans, Mudra credit, startup incubation, and self-employment subsidies.',
        'subtitle_hi': 'बिना गारंटी व्यापार ऋण, मुद्रा लोन, स्टार्टअप सहायता और स्वरोजगार सब्सिडी योजनाएं।',
        'highlights_en': [
            ('fa-coins', 'Collateral-Free Loans'),
            ('fa-rocket', 'Startup & MSME Support'),
            ('fa-shop', 'Street Vendor Credit'),
        ],
        'highlights_hi': [
            ('fa-coins', 'बिना गारंटी ऋण'),
            ('fa-rocket', 'स्टार्टअप एवं एमएसएमई सहायता'),
            ('fa-shop', 'स्ट्रीट वेंडर क्रेडिट'),
        ],
    },
    'citizenship-visa-passports': {
        'theme': 'cat-theme-citizenship',
        'bg_image': 'images/banners/citizenship.jpg',
        'gov_all_schemes_url': 'https://www.passportindia.gov.in/',
        'kicker_en': 'CITIZENSHIP, PASSPORT & IDENTITY',
        'kicker_hi': 'नागरिकता, पासपोर्ट एवं पहचान',
        'subtitle_en': 'Passport Seva, visa services, Aadhaar/DigiLocker identity verification, and citizen documentation.',
        'subtitle_hi': 'पासपोर्ट सेवा, वीजा सेवाएं, आधार/डिजिलॉकर पहचान सत्यापन और नागरिक दस्तावेज सेवाएं।',
        'highlights_en': [
            ('fa-passport', 'Passport Seva Portal'),
            ('fa-id-card', 'Digital Identity & e-KYC'),
            ('fa-plane-departure', 'Visa & Travel Services'),
        ],
        'highlights_hi': [
            ('fa-passport', 'पासपोर्ट सेवा पोर्टल'),
            ('fa-id-card', 'डिजिटल पहचान एवं ई-केवाईसी'),
            ('fa-plane-departure', 'वीजा एवं यात्रा सेवाएं'),
        ],
    },
    'benefits-social-development': {
        'theme': 'cat-theme-social',
        'bg_image': 'images/banners/social.svg',
        'gov_all_schemes_url': 'https://www.myscheme.gov.in/',
        'kicker_en': 'SOCIAL WELFARE & EMPOWERMENT',
        'kicker_hi': 'सामाजिक कल्याण एवं सशक्तिकरण',
        'subtitle_en': 'Financial assistance, women empowerment, housing, pension, and social security schemes for families.',
        'subtitle_hi': 'परिवारों के लिए वित्तीय सहायता, महिला सशक्तिकरण, आवास, पेंशन और सामाजिक सुरक्षा योजनाएं।',
        'highlights_en': [
            ('fa-person-dress', 'Women & Child Welfare'),
            ('fa-house-chimney', 'Affordable Housing'),
            ('fa-hand-holding-heart', 'Social Security & Pension'),
        ],
        'highlights_hi': [
            ('fa-person-dress', 'महिला एवं बाल कल्याण'),
            ('fa-house-chimney', 'किफायती आवास'),
            ('fa-hand-holding-heart', 'सामाजिक सुरक्षा एवं पेंशन'),
        ],
    },
    'driving-transport': {
        'theme': 'cat-theme-transport',
        'bg_image': 'images/banners/transport.svg',
        'gov_all_schemes_url': 'https://parivahan.gov.in/',
        'kicker_en': 'TRANSPORT, LICENSING & MOBILITY',
        'kicker_hi': 'परिवहन, लाइसेंस एवं मोबिलिटी',
        'subtitle_en': 'Driving licences, Parivahan vehicle registration, EV subsidies, and public transport initiatives.',
        'subtitle_hi': 'ड्राइविंग लाइसेंस, परिवहन वाहन पंजीकरण, ईवी सब्सिडी और सार्वजनिक परिवहन पहल।',
        'highlights_en': [
            ('fa-id-badge', 'Driving Licence Services'),
            ('fa-bolt', 'EV Purchase Incentives'),
            ('fa-road', 'Parivahan & RC Portal'),
        ],
        'highlights_hi': [
            ('fa-id-badge', 'ड्राइविंग लाइसेंस सेवाएं'),
            ('fa-bolt', 'ईवी खरीद प्रोत्साहन'),
            ('fa-road', 'परिवहन एवं आरसी पोर्टल'),
        ],
    },
    'education-learning': {
        'theme': 'cat-theme-education',
        'bg_image': 'images/banners/education.svg',
        'gov_all_schemes_url': 'https://scholarships.gov.in/',
        'kicker_en': 'EDUCATION, SCHOLARSHIPS & SKILLS',
        'kicker_hi': 'शिक्षा, छात्रवृत्ति एवं कौशल विकास',
        'subtitle_en': 'National scholarships, higher education loans, skill training, and digital learning portals for students.',
        'subtitle_hi': 'छात्रों के लिए राष्ट्रीय छात्रवृत्ति, उच्च शिक्षा ऋण, कौशल प्रशिक्षण और डिजिटल लर्निंग पोर्टल।',
        'highlights_en': [
            ('fa-award', 'Merit & Means Scholarships'),
            ('fa-laptop-code', 'Skill India Training'),
            ('fa-book-open', 'Student Education Loans'),
        ],
        'highlights_hi': [
            ('fa-award', 'छात्रवृत्ति योजनाएं'),
            ('fa-laptop-code', 'स्किल इंडिया प्रशिक्षण'),
            ('fa-book-open', 'छात्र शिक्षा ऋण'),
        ],
    },
    'defence-foreign-affairs': {
        'theme': 'cat-theme-defence',
        'bg_image': 'images/banners/defence.svg',
        'gov_all_schemes_url': 'https://ksb.gov.in/',
        'kicker_en': 'DEFENCE, VETERANS & EX-SERVICEMEN',
        'kicker_hi': 'रक्षा, पूर्व सैनिक एवं विदेश मामले',
        'subtitle_en': 'Welfare schemes, pension portals, healthcare, and education grants for armed forces & veterans.',
        'subtitle_hi': 'सशस्त्र बलों और पूर्व सैनिकों के लिए कल्याण योजनाएं, पेंशन पोर्टल, स्वास्थ्य और शिक्षा सहायता।',
        'highlights_en': [
            ('fa-medal', 'Ex-Servicemen Welfare'),
            ('fa-file-shield', 'SPARSH Pension Portal'),
            ('fa-user-shield', 'Agnipath & Cadets'),
        ],
        'highlights_hi': [
            ('fa-medal', 'पूर्व सैनिक कल्याण'),
            ('fa-file-shield', 'स्पर्श पेंशन पोर्टल'),
            ('fa-user-shield', 'अग्निपथ एवं कैडेट्स'),
        ],
    },
    'health-wellness': {
        'theme': 'cat-theme-health',
        'bg_image': 'images/banners/health.svg',
        'gov_all_schemes_url': 'https://nha.gov.in/',
        'kicker_en': 'HEALTHCARE & WELLNESS MISSION',
        'kicker_hi': 'स्वास्थ्य एवं कल्याण मिशन',
        'subtitle_en': 'Cashless hospitalisation up to Rs. 5 Lakh, maternal care, generic medicines, and health IDs.',
        'subtitle_hi': '5 लाख रुपये तक कैशलेस इलाज, मातृ देखभाल, जेनेरिक दवाएं और आयुष्मान भारत स्वास्थ्य कार्ड।',
        'highlights_en': [
            ('fa-hospital', 'Cashless Treatment Cover'),
            ('fa-pills', 'Jan Aushadhi Medicines'),
            ('fa-notes-medical', 'ABHA Health Account'),
        ],
        'highlights_hi': [
            ('fa-hospital', 'कैशलेस उपचार कवर'),
            ('fa-pills', 'जन औषधि दवाएं'),
            ('fa-notes-medical', 'आभा हेल्थ अकाउंट'),
        ],
    },
    'governance-planning': {
        'theme': 'cat-theme-governance',
        'bg_image': 'images/banners/governance.svg',
        'gov_all_schemes_url': 'https://www.india.gov.in/my-government/schemes',
        'kicker_en': 'GOVERNANCE, DIGITAL INDIA & PLANNING',
        'kicker_hi': 'शासन, डिजिटल इंडिया एवं योजना',
        'subtitle_en': 'E-Governance portals, public grievance redressal, RTI, and state/central planning initiatives.',
        'subtitle_hi': 'ई-गवर्नेंस पोर्टल, जन शिकायत निवारण, आरटीआई और राज्य/केंद्र योजना पहल।',
        'highlights_en': [
            ('fa-scale-balanced', 'Transparent Governance'),
            ('fa-comments', 'Public Grievance Redressal'),
            ('fa-network-wired', 'Digital India Services'),
        ],
        'highlights_hi': [
            ('fa-scale-balanced', 'पारदर्शी शासन'),
            ('fa-comments', 'जन शिकायत निवारण'),
            ('fa-network-wired', 'डिजिटल इंडिया सेवाएं'),
        ],
    },
}


def get_category_banner(category_slug, category_name, lang):
    """Return localized theme, background image, and highlight badges for a category banner."""
    cfg = CATEGORY_BANNERS.get(category_slug)
    is_hi = lang == 'hi'
    if not cfg:
        return {
            'theme': 'cat-theme-default',
            'bg_image': 'images/banners/governance.svg',
            'gov_all_schemes_url': 'https://www.myscheme.gov.in/',
            'kicker': 'GOVERNMENT WELFARE SECTOR' if not is_hi else 'सरकारी कल्याण क्षेत्र',
            'subtitle': (
                f'Explore verified Central and State Government schemes, eligibility, and official portals for {category_name}.'
                if not is_hi
                else f'{category_name} के लिए सत्यापित केंद्र और राज्य सरकार की योजनाएं, पात्रता और आधिकारिक पोर्टल देखें।'
            ),
            'highlights': [
                ('fa-circle-check', 'Verified Schemes' if not is_hi else 'सत्यापित योजनाएं'),
                ('fa-list-check', 'Eligibility & Docs' if not is_hi else 'पात्रता एवं दस्तावेज'),
                ('fa-globe', 'Official .gov.in Links' if not is_hi else 'आधिकारिक .gov.in लिंक'),
            ],
        }
    return {
        'theme': cfg['theme'],
        'bg_image': cfg['bg_image'],
        'gov_all_schemes_url': cfg['gov_all_schemes_url'],
        'kicker': cfg['kicker_hi'] if is_hi else cfg['kicker_en'],
        'subtitle': cfg['subtitle_hi'] if is_hi else cfg['subtitle_en'],
        'highlights': cfg['highlights_hi'] if is_hi else cfg['highlights_en'],
    }


def category_detail(request, category_slug):
    """Display all localized schemes within a selected sector/category."""
    seed_initial_data()
    lang = get_request_language(request)
    raw_category = get_object_or_404(Category, slug=category_slug)
    localized_cat = localize_category(raw_category, lang)
    raw_schemes = raw_category.schemes.order_by('-is_new_update', '-updated_at')
    primary_scheme = raw_schemes.first()
    primary_official_url = primary_scheme.official_url if primary_scheme else 'https://www.myscheme.gov.in/'
    raw_other_schemes = (
        Scheme.objects.exclude(category=raw_category)
        .select_related('category')
        .order_by('-is_new_update', 'title')
    )
    raw_latest_important = raw_schemes.filter(is_new_update=True)
    if not raw_latest_important.exists():
        raw_latest_important = raw_schemes[:2]
    return render(request, 'category_detail.html', {
        'category': localized_cat,
        'category_banner': get_category_banner(raw_category.slug, localized_cat.name, lang),
        'schemes': [localize_scheme(s, lang) for s in raw_schemes],
        'primary_official_url': primary_official_url,
        'other_schemes': [localize_scheme(s, lang) for s in raw_other_schemes],
        'latest_important_schemes': [localize_scheme(s, lang) for s in raw_latest_important],
    })
