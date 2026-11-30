"""
Public views and JSON APIs for Policy Connect.

Handles initial database seeding, homepage rendering, category & scheme detail pages,
language switching API, filtered scheme search API, email subscription API,
and the HelpAI chatbot endpoint.
"""

import json
import uuid
from datetime import timedelta
from django.shortcuts import get_object_or_404, render
from django.http import JsonResponse
from django.db.models import Q, Sum
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from .models import Category, ChatMessage, ChatSession, HeroSlide, Scheme, SiteSettings, Subscriber, UserFeedback
from .ai_assistant import get_assistant_response
from .i18n import (
    SUPPORTED_CODES,
    DEFAULT_LANGUAGE,
    get_request_language,
    localize_category,
    localize_scheme,
    localize_hero_slides,
    get_chatbot_strings,
    get_subscribe_strings,
)


# --- Section: Initial Database Seeding Helpers ---
def seed_initial_data():
    if Category.objects.exists():
        return

    categories_data = [
        (1, 'Agriculture, Rural & Environment', 'agriculture-rural-environment', 963, 'fa-seedling'),
        (2, 'Business & Self-Employed', 'business-self-employed', 960, 'fa-briefcase'),
        (3, 'Citizenship, Visa & Passports', 'citizenship-visa-passports', 42, 'fa-passport'),
        (4, 'Benefits & Social Development', 'benefits-social-development', 1734, 'fa-hands-holding-circle'),
        (5, 'Driving & Transport', 'driving-transport', 150, 'fa-car'),
        (6, 'Education & Learning', 'education-learning', 1427, 'fa-graduation-cap'),
        (7, 'Defence & Foreign Affairs', 'defence-foreign-affairs', 85, 'fa-shield-halved'),
        (8, 'Health & Wellness', 'health-wellness', 335, 'fa-heart-pulse'),
        (9, 'Governance & Planning', 'governance-planning', 112, 'fa-landmark'),
    ]

    cat_map = {}
    for cid, name, slug, count, icon in categories_data:
        cat_obj = Category.objects.create(name=name, slug=slug, total_count=count, icon=icon)
        cat_map[cid] = cat_obj

    schemes_data = [
        {
            'cat': 1,
            'title': 'Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)',
            'ministry': 'Ministry of Agriculture & Farmers Welfare',
            'level': 'Central',
            'target_group': 'Farmer',
            'max_income': 500000,
            'benefits': 'Rs. 6,000 per year in three equal installments of Rs. 2,000 directly into Aadhaar-seeded bank accounts.',
            'eligibility': 'All landholding farmer families across India with cultivable land records.',
            'documents': 'Aadhaar Card, Landholding Papers (Khasra/Khatauni), Bank Passbook, Mobile Number.',
            'apply_procedure': '1. Visit pmkisan.gov.in\n2. Click New Farmer Registration\n3. Complete Aadhaar e-KYC\n4. Submit land records for verification.',
            'official_url': 'https://pmkisan.gov.in/',
            'is_new_update': True,
            'update_note': 'NEW UPDATE: Aadhaar-based e-KYC & NPCI bank seeding mandatory for upcoming installment.',
        },
        {
            'cat': 1,
            'title': 'Pradhan Mantri Fasal Bima Yojana (PMFBY)',
            'ministry': 'Ministry of Agriculture & Farmers Welfare',
            'level': 'Central',
            'target_group': 'Farmer',
            'max_income': 800000,
            'benefits': 'Comprehensive crop insurance against non-preventable natural risks at nominal farmer premium (2% Kharif, 1.5% Rabi).',
            'eligibility': 'Farmers including sharecroppers and tenant farmers growing notified crops in notified areas.',
            'documents': 'Aadhaar Card, Bank Account Details, Land Possession Certificate (LPC), Sowing Certificate.',
            'apply_procedure': '1. Visit pmfby.gov.in or nearest CSC\n2. Select Crop Season (Kharif/Rabi)\n3. Upload land & sowing details\n4. Pay nominal farmer share.',
            'official_url': 'https://pmfby.gov.in/',
            'is_new_update': False,
            'update_note': '',
        },
        {
            'cat': 2,
            'title': 'Pradhan Mantri MUDRA Yojana (PMMY)',
            'ministry': 'Ministry of Finance',
            'level': 'Central',
            'target_group': 'Entrepreneur',
            'max_income': 1500000,
            'benefits': 'Collateral-free micro-credit loans up to Rs. 20 Lakh under Shishu, Kishore, Tarun, and Tarun Plus categories.',
            'eligibility': 'Any Indian citizen with a viable non-farm income-generating business plan in manufacturing, trading, or services.',
            'documents': 'Identity Proof, Address Proof, Udyam Registration Certificate, Machinery Quotation, 6-month Bank Statement.',
            'apply_procedure': '1. Register on JanSamarth Portal (jansamarth.in)\n2. Select Business Activity Loan\n3. Upload business documents\n4. Choose preferred lender bank.',
            'official_url': 'https://www.jansamarth.in/',
            'is_new_update': True,
            'update_note': 'NEW UPDATE: Tarun Plus limit enhanced up to Rs. 20 Lakh for repeat borrowers.',
        },
        {
            'cat': 2,
            'title': 'PM SVANidhi (Street Vendors AtmaNirbhar Nidhi)',
            'ministry': 'Ministry of Housing & Urban Affairs',
            'level': 'Central',
            'target_group': 'Entrepreneur',
            'max_income': 300000,
            'benefits': 'Working capital loan starting at Rs. 10,000, scaling to Rs. 20,000 and Rs. 50,000 with 7% interest subsidy.',
            'eligibility': 'Street vendors vending in urban areas with Certificate of Vending or Letter of Recommendation.',
            'documents': 'Aadhaar Card, Voter ID, Vending Certificate / LOR from ULB, Bank Passbook.',
            'apply_procedure': '1. Visit pmsvanidhi.mohua.gov.in\n2. Verify mobile number via OTP\n3. Enter vending details and submit application.',
            'official_url': 'https://pmsvanidhi.mohua.gov.in/',
            'is_new_update': False,
            'update_note': '',
        },
        {
            'cat': 3,
            'title': 'Passport Seva & mPassport Police App Fast-Track Service',
            'ministry': 'Ministry of External Affairs (MEA)',
            'level': 'Central',
            'target_group': 'All',
            'max_income': 2000000,
            'benefits': 'Digital passport issuance, renewal, and Tatkaal processing with paperless DigiLocker document verification and 5-day police verification.',
            'eligibility': 'All Indian citizens applying for fresh Ordinary Passport, re-issue, or Police Clearance Certificate (PCC).',
            'documents': 'Aadhaar Card / DigiLocker e-Aadhaar, PAN Card, Birth Certificate / 10th Marksheet, Address Proof.',
            'apply_procedure': '1. Register on passportindia.gov.in\n2. Fill online application form\n3. Pay fee & book PSK/POPSK appointment\n4. Complete biometric & document verification.',
            'official_url': 'https://www.passportindia.gov.in/',
            'is_new_update': True,
            'update_note': 'NEW UPDATE: DigiLocker paperless verification & mPassport Police App active across all Passport Seva Kendras.',
        },
        {
            'cat': 3,
            'title': 'Overseas Citizen of India (OCI) Card & e-Visa Facilitation',
            'ministry': 'Ministry of Home Affairs (MHA)',
            'level': 'Central',
            'target_group': 'All',
            'max_income': 2000000,
            'benefits': 'Multiple-entry, multi-purpose lifelong visa for visiting India and parity with NRIs in economic, financial, and educational fields.',
            'eligibility': 'Foreign nationals of Indian origin eligible for Indian citizenship on 26.01.1950 or from territories integrated into India.',
            'documents': 'Current Foreign Passport, Proof of Indian Origin, Address Proof, Recent Photograph.',
            'apply_procedure': '1. Apply online at ociservices.gov.in\n2. Upload documents & photo\n3. Submit application at nearest Indian Mission / FRRO.',
            'official_url': 'https://ociservices.gov.in/',
            'is_new_update': False,
            'update_note': '',
        },
        {
            'cat': 4,
            'title': 'Mukhyamantri Ladli Behna Yojana (Madhya Pradesh)',
            'ministry': 'Women & Child Development Dept, Govt. of MP',
            'level': 'State (MP)',
            'target_group': 'Woman',
            'max_income': 250000,
            'benefits': 'Monthly financial assistance of Rs. 1,250 transferred directly via DBT to eligible women.',
            'eligibility': 'Married/widowed/divorced women aged 21-60 years who are permanent residents of Madhya Pradesh with family income below Rs. 2.5 Lakh.',
            'documents': 'Samagra ID, Aadhaar Card, DBT-enabled Bank Account, Registered Mobile Number.',
            'apply_procedure': '1. Visit Gram Panchayat / Ward Office with Samagra & Aadhaar\n2. Complete live photograph & e-KYC\n3. Collect acknowledgement receipt.',
            'official_url': 'https://cmladlibahna.mp.gov.in/',
            'is_new_update': True,
            'update_note': 'NEW UPDATE: Monthly DBT installment window active; verify Samagra e-KYC status.',
        },
        {
            'cat': 4,
            'title': 'Pradhan Mantri Awas Yojana - Urban (PMAY-U 2.0)',
            'ministry': 'Ministry of Housing & Urban Affairs',
            'level': 'Central',
            'target_group': 'All',
            'max_income': 900000,
            'benefits': 'Financial assistance and interest subsidy for constructing or purchasing an all-weather pucca house.',
            'eligibility': 'EWS, LIG, and MIG urban families not owning a pucca house anywhere in India.',
            'documents': 'Aadhaar Details of family members, Income Certificate, Bank Passbook, Land/Property Documents.',
            'apply_procedure': '1. Visit pmaymis.gov.in\n2. Select Citizen Assessment\n3. Enter Aadhaar & family details\n4. Submit application.',
            'official_url': 'https://pmaymis.gov.in/',
            'is_new_update': True,
            'update_note': 'NEW UPDATE: PMAY-U 2.0 beneficiary registration open for EWS/LIG/MIG households.',
        },
        {
            'cat': 5,
            'title': 'PM E-DRIVE Electric Vehicle Subsidy Scheme',
            'ministry': 'Ministry of Heavy Industries',
            'level': 'Central',
            'target_group': 'All',
            'max_income': 1500000,
            'benefits': 'Upfront purchase incentive on electric two-wheelers, three-wheelers, e-ambulances, and e-trucks via e-Voucher.',
            'eligibility': 'Indian citizens and fleet operators purchasing registered EVs with advanced battery technology.',
            'documents': 'Aadhaar Card, Driving Licence, Vehicle Registration (Vahan), Dealer Invoice.',
            'apply_procedure': '1. Purchase eligible EV at authorized dealer\n2. Generate Aadhaar-authenticated e-Voucher on portal\n3. Avail upfront discount.',
            'official_url': 'https://pmedrive.heavyindustries.gov.in/',
            'is_new_update': True,
            'update_note': 'NEW UPDATE: Aadhaar-authenticated e-Voucher generation mandatory at dealership.',
        },
        {
            'cat': 5,
            'title': 'Sarathi Parivahan Contactless Driving Licence & RC Services',
            'ministry': 'Ministry of Road Transport & Highways (MoRTH)',
            'level': 'Central',
            'target_group': 'All',
            'max_income': 2000000,
            'benefits': 'Faceless online Learner Licence test, DL renewal, address change, and digital RC/DL storage via DigiLocker & mParivahan.',
            'eligibility': 'Indian citizens aged 18+ (16+ for gearless vehicles up to 50cc) with valid Aadhaar authentication.',
            'documents': 'Aadhaar Card, Age Proof, Address Proof, Medical Certificate (Form 1A where applicable).',
            'apply_procedure': '1. Visit parivahan.gov.in\n2. Select State\n3. Choose Aadhaar e-KYC contactless service\n4. Complete online test / upload documents.',
            'official_url': 'https://parivahan.gov.in/',
            'is_new_update': False,
            'update_note': '',
        },
        {
            'cat': 6,
            'title': 'National Scholarship Portal (NSP) Post-Matric Scholarship',
            'ministry': 'Ministry of Electronics & IT / Social Justice',
            'level': 'Central',
            'target_group': 'Student',
            'max_income': 250000,
            'benefits': 'Full tuition fee reimbursement and monthly maintenance allowance for higher education students.',
            'eligibility': 'Students belonging to SC/ST/OBC/Minority categories studying in Class 11 to PhD with family income up to Rs. 2.5 Lakh.',
            'documents': 'NSP OTR ID, Aadhaar Card, Previous Year Marksheet, Caste & Income Certificate, Bonafide Certificate.',
            'apply_procedure': '1. Complete One-Time Registration (OTR) on scholarships.gov.in\n2. Fill scholarship form\n3. Complete institute biometric verification.',
            'official_url': 'https://scholarships.gov.in/',
            'is_new_update': True,
            'update_note': 'NEW UPDATE: NSP OTR & biometric authentication window open for Academic Session 2026-27.',
        },
        {
            'cat': 6,
            'title': 'Mukhyamantri Medhavi Vidyarthi Yojana (MMVY - MP)',
            'ministry': 'Dept. of Technical Education, Govt. of MP',
            'level': 'State (MP)',
            'target_group': 'Student',
            'max_income': 600000,
            'benefits': '100% tuition fee waiver for meritorious students admitted to engineering, medical, law, and undergraduate colleges.',
            'eligibility': 'MP domicile students scoring 70%+ in MP Board (or 85%+ in CBSE/ICSE) Class 12 with annual family income below Rs. 6 Lakh.',
            'documents': 'Samagra ID, Class 10 & 12 Marksheets, JEE/NEET Scorecard, College Admission Slip, Income Certificate.',
            'apply_procedure': '1. Register on MP State Scholarship Portal 2.0\n2. Upload admission & fee receipt\n3. Submit for college nodal officer verification.',
            'official_url': 'https://scholarshipportal.mp.nic.in/',
            'is_new_update': False,
            'update_note': '',
        },
        {
            'cat': 7,
            'title': 'Agnipath Scheme & Agniveer Recruitment Portal',
            'ministry': 'Ministry of Defence',
            'level': 'Central',
            'target_group': 'Student',
            'max_income': 1500000,
            'benefits': '4-year service opportunity in Indian Army, Navy, and Air Force with monthly package up to Rs. 40,000, Rs. 48 Lakh insurance cover, and Rs. 11.71 Lakh tax-free Seva Nidhi exit package.',
            'eligibility': 'Unmarried Indian youth aged 17.5 to 21 years meeting Class 10/12 educational and physical standards.',
            'documents': 'Aadhaar Card, Class 10/12 Marksheets, Domicile Certificate, Caste/NCC Certificates, Character Certificate.',
            'apply_procedure': '1. Register on joinindianarmy.nic.in / agnipathvayu.cdac.in\n2. Appear for Online CEE\n3. Complete Physical Fitness & Medical Test.',
            'official_url': 'https://joinindianarmy.nic.in/',
            'is_new_update': True,
            'update_note': 'NEW UPDATE: Online Common Entrance Exam (CEE) registration window open for Agniveer intake.',
        },
        {
            'cat': 7,
            'title': 'Prime Minister Scholarship Scheme (PMSS) for Wards of Armed Forces',
            'ministry': 'Kendriya Sainik Board, Ministry of Defence',
            'level': 'Central',
            'target_group': 'Student',
            'max_income': 1500000,
            'benefits': 'Monthly scholarship of Rs. 3,000 for girls and Rs. 2,500 for boys pursuing professional degree courses (B.Tech, MBBS, BBA, BCA, MBA).',
            'eligibility': 'Dependent wards and widows of Ex-Servicemen and Ex-Coast Guard personnel enrolled in first-year professional courses.',
            'documents': 'Ex-Servicemen Identity Card, PPO Copy, Class 12 Marksheet, Bonafide College Certificate, Aadhaar-seeded Bank Passbook.',
            'apply_procedure': '1. Apply online at ksb.gov.in\n2. Upload Zila Sainik Board verified documents\n3. Submit for KSB approval.',
            'official_url': 'https://ksb.gov.in/',
            'is_new_update': False,
            'update_note': '',
        },
        {
            'cat': 8,
            'title': 'Ayushman Bharat Pradhan Mantri Jan Arogya Yojana (AB-PMJAY)',
            'ministry': 'National Health Authority (NHA)',
            'level': 'Central',
            'target_group': 'Senior Citizen',
            'max_income': 1000000,
            'benefits': 'Cashless secondary and tertiary hospitalisation cover of Rs. 5 Lakh per family per year across empanelled hospitals.',
            'eligibility': 'Bottom 40% economically vulnerable families and all senior citizens aged 70 years and above (irrespective of income).',
            'documents': 'Aadhaar Card, Ration Card / Samagra ID, Mobile Number for OTP.',
            'apply_procedure': '1. Visit beneficiary.nha.gov.in\n2. Login with Mobile OTP\n3. Verify e-KYC\n4. Download Ayushman Card.',
            'official_url': 'https://beneficiary.nha.gov.in/',
            'is_new_update': True,
            'update_note': 'NEW UPDATE: Ayushman Vay Vandana Card active for all senior citizens aged 70+.',
        },
        {
            'cat': 8,
            'title': 'Pradhan Mantri Bhartiya Janaushadhi Pariyojana (PMBJP)',
            'ministry': 'Ministry of Chemicals & Fertilizers',
            'level': 'Central',
            'target_group': 'All',
            'max_income': 2000000,
            'benefits': 'Quality generic medicines and surgical items at 50% to 80% lower prices than branded equivalents across 14,000+ Janaushadhi Kendras.',
            'eligibility': 'All citizens across India can purchase generic medicines with a valid doctor prescription.',
            'documents': 'Doctor Prescription, Aadhaar Card (for Kendra entrepreneurship application).',
            'apply_procedure': '1. Locate nearest Kendra on janaushadhi.gov.in or Sugam App\n2. Present prescription\n3. Purchase affordable generic medicines.',
            'official_url': 'https://janaushadhi.gov.in/',
            'is_new_update': False,
            'update_note': '',
        },
        {
            'cat': 9,
            'title': 'Digital India UMANG & DigiLocker Unified Governance Portal',
            'ministry': 'Ministry of Electronics & Information Technology (MeitY)',
            'level': 'Central',
            'target_group': 'All',
            'max_income': 2000000,
            'benefits': 'Single mobile & web platform integrating 2,000+ Central/State e-Governance services (EPFO, PAN, Ration Card, Caste/Income Certificates) with legally valid digital documents.',
            'eligibility': 'Every Indian resident with an Aadhaar-linked mobile number.',
            'documents': 'Aadhaar Card, Registered Mobile Number.',
            'apply_procedure': '1. Visit web.umang.gov.in or digilocker.gov.in\n2. Sign up with Mobile/Aadhaar OTP\n3. Access certificates & citizen services.',
            'official_url': 'https://web.umang.gov.in/',
            'is_new_update': True,
            'update_note': 'NEW UPDATE: One Nation One Subscription & Digital Birth/Income Certificate integration live on UMANG.',
        },
        {
            'cat': 9,
            'title': 'MP e-District Lok Seva Guarantee Portal',
            'ministry': 'Dept. of Public Service Management, Govt. of MP',
            'level': 'State (MP)',
            'target_group': 'All',
            'max_income': 2000000,
            'benefits': 'Time-bound online issuance of Domicile (Mool Niwasi), Income, Caste, and Birth/Death certificates within guaranteed SLA days.',
            'eligibility': 'Permanent residents of Madhya Pradesh requiring statutory citizen certificates.',
            'documents': 'Samagra ID, Aadhaar Card, Self-Declaration Affidavit, Passport Photo.',
            'apply_procedure': '1. Apply online at mpedistrict.gov.in or visit nearest Lok Seva Kendra\n2. Submit application & track status via SMS.',
            'official_url': 'https://mpedistrict.gov.in/',
            'is_new_update': False,
            'update_note': '',
        },
    ]

    for s in schemes_data:
        Scheme.objects.create(
            category=cat_map[s['cat']],
            title=s['title'],
            ministry=s['ministry'],
            level=s['level'],
            target_group=s['target_group'],
            max_income=s['max_income'],
            benefits=s['benefits'],
            eligibility=s['eligibility'],
            documents=s['documents'],
            apply_procedure=s['apply_procedure'],
            official_url=s['official_url'],
            is_new_update=s['is_new_update'],
            update_note=s['update_note'],
        )


def seed_hero_slides():
    if HeroSlide.objects.exists():
        return
    slides = [
        {
            'kicker': 'POLICY CONNECT | Digital Citizen Portal | One Nation, One Policy',
            'title': 'Centralised Government Schemes,',
            'highlight_text': 'Direct Official Access!',
            'description': 'Check eligibility across Central & State (MP) welfare schemes and apply directly on verified .gov.in portals.',
            'primary_btn_text': 'Explore All Sectors',
            'primary_btn_url': '#categories',
            'secondary_btn_text': 'About Portal',
            'secondary_btn_url': '#about',
            'theme': 'slide-theme-1',
            'badge_value': '5808+',
            'badge_label': 'Verified Official Schemes',
            'order': 1,
        },
        {
            'kicker': 'AGRICULTURE & FARMERS WELFARE | FLAGSHIP CENTRAL SCHEME',
            'title': 'PM-KISAN Samman Nidhi —',
            'highlight_text': '₹6,000 Annual Support',
            'description': 'Direct Benefit Transfer (DBT) of ₹2,000 in three equal installments to landholding farmer families across India.',
            'primary_btn_text': 'Open pmkisan.gov.in',
            'primary_btn_url': 'https://pmkisan.gov.in/',
            'secondary_btn_text': 'Agriculture Schemes',
            'secondary_btn_url': '/category/agriculture-rural-environment/',
            'theme': 'slide-theme-2',
            'badge_value': '963+',
            'badge_label': 'Agriculture & Rural Schemes',
            'order': 2,
        },
        {
            'kicker': 'NATIONAL HEALTH AUTHORITY | AB-PMJAY & VAY VANDANA',
            'title': 'Ayushman Bharat —',
            'highlight_text': '₹5 Lakh Cashless Health Cover',
            'description': 'Free secondary & tertiary hospitalisation across empanelled hospitals, now covering all Senior Citizens aged 70+.',
            'primary_btn_text': 'Visit Ayushman Portal',
            'primary_btn_url': 'https://beneficiary.nha.gov.in/',
            'secondary_btn_text': 'Health Schemes',
            'secondary_btn_url': '/category/health-wellness/',
            'theme': 'slide-theme-3',
            'badge_value': '₹5 Lakh',
            'badge_label': 'Annual Family Health Cover',
            'order': 3,
        },
        {
            'kicker': 'EDUCATION & SOCIAL WELFARE | CENTRAL & MP STATE',
            'title': 'Scholarships, MUDRA Loans &',
            'highlight_text': 'Ladli Behna Yojana',
            'description': 'Find financial support for students, women, entrepreneurs, and citizens with instant official portal access.',
            'primary_btn_text': 'Browse Sectors',
            'primary_btn_url': '#categories',
            'secondary_btn_text': 'Open NSP Portal',
            'secondary_btn_url': 'https://scholarships.gov.in/',
            'theme': 'slide-theme-4',
            'badge_value': '1,427+',
            'badge_label': 'Education & Learning Schemes',
            'order': 4,
        },
    ]
    for sl in slides:
        HeroSlide.objects.create(**sl)


# --- Section: Home Page View ---
def index(request):
    """Render the homepage with localized categories, hero carousel slides, and latest updates."""
    seed_initial_data()
    seed_hero_slides()
    SiteSettings.get_solo()
    lang = get_request_language(request)
    raw_categories = Category.objects.all().order_by('id')
    total_schemes = raw_categories.aggregate(total=Sum('total_count'))['total'] or 0
    categories = [localize_category(c, lang) for c in raw_categories]
    latest_updates = [
        localize_scheme(s, lang)
        for s in Scheme.objects.filter(is_new_update=True).select_related('category')
    ]
    hero_slides = localize_hero_slides(HeroSlide.objects.filter(is_active=True), lang)
    return render(request, 'index.html', {
        'categories': categories,
        'total_schemes': total_schemes,
        'latest_updates': latest_updates,
        'hero_slides': hero_slides,
    })


# --- Section: Category Banner Configuration & Detail Views ---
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


def scheme_detail(request, scheme_id):
    """Display full details (benefits, eligibility, documents, apply steps) for a single scheme."""
    seed_initial_data()
    lang = get_request_language(request)
    raw_scheme = get_object_or_404(Scheme.objects.select_related('category'), pk=scheme_id)
    raw_other_schemes = (
        Scheme.objects.exclude(pk=raw_scheme.id)
        .select_related('category')
        .order_by('-is_new_update', 'title')
    )
    return render(request, 'scheme_detail.html', {
        'scheme': localize_scheme(raw_scheme, lang),
        'other_schemes': [localize_scheme(s, lang) for s in raw_other_schemes],
    })


# --- Section: Language Switcher API ---
@csrf_exempt
def api_set_language(request):
    """Persist the user's selected UI language in session and a long-lived cookie."""
    lang = DEFAULT_LANGUAGE
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            lang = (data.get('lang') or DEFAULT_LANGUAGE).strip()
        except Exception:
            lang = DEFAULT_LANGUAGE
    else:
        lang = (request.GET.get('lang') or DEFAULT_LANGUAGE).strip()

    if lang not in SUPPORTED_CODES:
        lang = DEFAULT_LANGUAGE

    request.session['pc_lang'] = lang
    request.session.modified = True
    resp = JsonResponse({'status': 'ok', 'lang': lang})
    resp.set_cookie('pc_lang', lang, max_age=365 * 24 * 60 * 60, path='/', samesite='Lax')
    return resp


# --- Section: Scheme Search & Filter JSON API ---
def api_schemes(request):
    """Return localized schemes filtered by category, search query, citizen group, level, income, and update status."""
    seed_initial_data()
    lang = get_request_language(request)
    category_slug = request.GET.get('category', '').strip()
    query = request.GET.get('q', '').strip()
    target_group = request.GET.get('group', '').strip()
    level = request.GET.get('level', '').strip()
    max_income = request.GET.get('income', '').strip()
    only_updates = request.GET.get('updates', '').strip()

    qs = Scheme.objects.select_related('category').all().order_by('-is_new_update', '-updated_at')

    category_info = None
    if category_slug and category_slug != 'all':
        try:
            cat = Category.objects.get(slug=category_slug)
            loc_cat = localize_category(cat, lang)
            category_info = {
                'name': loc_cat.name,
                'slug': cat.slug,
                'total_count': cat.total_count,
            }
            qs = qs.filter(category=cat)
        except Category.DoesNotExist:
            qs = qs.none()

    if target_group and target_group != 'All':
        qs = qs.filter(Q(target_group=target_group) | Q(target_group='All'))

    if level and level != 'All':
        qs = qs.filter(level__icontains=level)

    if max_income and max_income.isdigit():
        qs = qs.filter(max_income__gte=int(max_income))

    if only_updates == '1':
        qs = qs.filter(is_new_update=True)

    results = []
    q_lower = query.lower()
    for s in qs:
        loc_s = localize_scheme(s, lang)
        if q_lower:
            haystack = ' '.join([
                s.title, s.ministry, s.benefits, s.eligibility,
                loc_s.title, loc_s.ministry, loc_s.benefits, loc_s.eligibility,
            ]).lower()
            if q_lower not in haystack:
                continue
        results.append({
            'id': s.id,
            'title': loc_s.title,
            'category': loc_s.category.name,
            'ministry': loc_s.ministry,
            'level': loc_s.level_display,
            'is_central': 'Central' in s.level,
            'target_group': loc_s.target_group_display,
            'max_income': s.max_income,
            'benefits': loc_s.benefits,
            'eligibility': loc_s.eligibility,
            'documents': loc_s.documents,
            'apply_procedure': loc_s.apply_procedure,
            'official_url': s.official_url,
            'is_new_update': s.is_new_update,
            'update_note': loc_s.update_note,
            'updated_at': s.updated_at.strftime('%d %b %Y'),
        })

    return JsonResponse({
        'category_info': category_info,
        'count': len(results),
        'schemes': results,
    })


# --- Section: Email Subscription API ---
@csrf_exempt
def api_subscribe(request):
    """Subscribe a citizen's email address to scheme update alerts."""
    lang = get_request_language(request)
    sub_str = get_subscribe_strings(lang)
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            email = data.get('email', '').strip()
            pref = data.get('category', 'All').strip()
            if not email or '@' not in email:
                return JsonResponse({'status': 'error', 'message': sub_str['invalid_email']}, status=400)
            Subscriber.objects.get_or_create(email=email, defaults={'preferred_category': pref})
            return JsonResponse({'status': 'ok', 'message': sub_str['success'].format(email=email)})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


# --- Section: Policy Connect Sahayak (HelpAI) Chatbot APIs ---
def _get_or_create_chat_session(request, requested_key=None):
    """Fetch or create a persistent ChatSession tied to the Django session or client key."""
    if not request.session.session_key:
        request.session.create()
    session_key = (requested_key or request.session.get('helpai_session_key') or '').strip()[:64]
    if not session_key:
        session_key = uuid.uuid4().hex
    request.session['helpai_session_key'] = session_key

    chat_session, _ = ChatSession.objects.get_or_create(
        session_key=session_key,
        defaults={'user': request.user if request.user.is_authenticated else None},
    )
    if request.user.is_authenticated and chat_session.user is None:
        chat_session.user = request.user
        chat_session.save(update_fields=['user'])
    return chat_session


@csrf_exempt
def api_chatbot(request):
    """Handle HelpAI chatbot queries with DB session memory, RAG, adaptive modes, and rate limiting."""
    seed_initial_data()
    lang = get_request_language(request)
    history = []
    response_mode = 'auto'
    chat_lang = 'auto'
    requested_key = None

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            msg = (data.get('message') or '').strip()
            history = data.get('history') or []
            response_mode = (data.get('response_mode') or 'auto').strip()
            chat_lang = (data.get('chat_lang') or 'auto').strip()
            requested_key = data.get('session_id')
        except Exception:
            msg = ''
    else:
        msg = request.GET.get('q', '').strip()

    if len(msg) > 1000:
        return JsonResponse({'error': 'Message too long (max 1000 characters).'}, status=400)

    chat_session = _get_or_create_chat_session(request, requested_key)
    if response_mode in ('auto', 'simple', 'detailed', 'technical') and chat_session.response_mode != response_mode:
        chat_session.response_mode = response_mode
        chat_session.save(update_fields=['response_mode'])
    if chat_lang and chat_session.preferred_language != chat_lang:
        chat_session.preferred_language = chat_lang[:20]
        chat_session.save(update_fields=['preferred_language'])

    # Basic per-session rate limit: max 25 user messages per minute
    one_min_ago = timezone.now() - timedelta(minutes=1)
    recent_count = ChatMessage.objects.filter(session=chat_session, role='user', created_at__gte=one_min_ago).count()
    if recent_count >= 25:
        return JsonResponse({
            'reply': 'Too many messages sent quickly. Please wait a few seconds before asking again.',
            'schemes': [],
            'sources': [],
            'session_id': chat_session.session_key,
            'source': 'rate-limit',
        }, status=429)

    # Load DB conversation history if client didn't pass one
    if not history:
        recent_msgs = list(chat_session.messages.order_by('-created_at', '-id')[:8])
        recent_msgs.reverse()
        history = [{'role': m.role, 'content': m.content} for m in recent_msgs]

    result = get_assistant_response(
        msg, lang=lang, history=history, response_mode=response_mode, chat_lang=chat_lang
    )

    message_id = None
    if msg:
        ChatMessage.objects.create(
            session=chat_session,
            role='user',
            content=msg,
            detected_language=result.get('detected_lang', lang),
            response_mode=result.get('mode', response_mode),
        )
        bot_msg = ChatMessage.objects.create(
            session=chat_session,
            role='assistant',
            content=result['reply'],
            detected_language=result.get('detected_lang', lang),
            response_mode=result.get('mode', response_mode),
            source_type=result.get('source', 'local'),
            is_unanswered=bool(result.get('is_unanswered')),
            retrieved_sources=json.dumps(result.get('sources', [])),
        )
        message_id = bot_msg.id

    result['session_id'] = chat_session.session_key
    result['message_id'] = message_id
    return JsonResponse(result)


@csrf_exempt
def api_chatbot_history(request):
    """Fetch or clear HelpAI conversation history for the active ChatSession."""
    chat_session = _get_or_create_chat_session(request)
    if request.method == 'DELETE' or (request.method == 'POST' and request.GET.get('clear') == '1'):
        chat_session.messages.all().delete()
        return JsonResponse({'ok': True, 'session_id': chat_session.session_key, 'messages': []})

    msgs = [
        {
            'id': m.id,
            'role': m.role,
            'content': m.content,
            'mode': m.response_mode,
            'detected_lang': m.detected_language,
            'sources': json.loads(m.retrieved_sources) if m.retrieved_sources else [],
        }
        for m in chat_session.messages.order_by('created_at', 'id')[:40]
    ]
    return JsonResponse({
        'ok': True,
        'session_id': chat_session.session_key,
        'response_mode': chat_session.response_mode,
        'preferred_language': chat_session.preferred_language,
        'messages': msgs,
    })


@csrf_exempt
def api_chatbot_feedback(request):
    """Record helpful / not_helpful feedback on a specific HelpAI assistant message."""
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'message': 'POST required'}, status=405)
    try:
        data = json.loads(request.body)
        msg_id = int(data.get('message_id'))
        rating = data.get('rating', '')
        comment = (data.get('comment') or '').strip()[:255]
    except Exception:
        return JsonResponse({'ok': False, 'message': 'Invalid payload'}, status=400)

    if rating not in ('helpful', 'not_helpful'):
        return JsonResponse({'ok': False, 'message': 'Invalid rating'}, status=400)

    chat_session = _get_or_create_chat_session(request)
    msg_obj = get_object_or_404(ChatMessage, id=msg_id, session=chat_session)
    UserFeedback.objects.create(
        message=msg_obj,
        session=chat_session,
        user=request.user if request.user.is_authenticated else None,
        rating=rating,
        comment=comment,
    )
    return JsonResponse({'ok': True})
