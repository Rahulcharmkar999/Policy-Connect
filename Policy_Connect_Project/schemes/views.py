import json
from django.shortcuts import get_object_or_404, render
from django.http import JsonResponse
from django.db.models import Q, Sum
from django.views.decorators.csrf import csrf_exempt
from .models import Category, Scheme, Subscriber, HeroSlide, SiteSettings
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


def index(request):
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


def category_detail(request, category_slug):
    seed_initial_data()
    lang = get_request_language(request)
    raw_category = get_object_or_404(Category, slug=category_slug)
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
        'category': localize_category(raw_category, lang),
        'schemes': [localize_scheme(s, lang) for s in raw_schemes],
        'primary_official_url': primary_official_url,
        'other_schemes': [localize_scheme(s, lang) for s in raw_other_schemes],
        'latest_important_schemes': [localize_scheme(s, lang) for s in raw_latest_important],
    })


def scheme_detail(request, scheme_id):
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


@csrf_exempt
def api_set_language(request):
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
    resp = JsonResponse({'status': 'ok', 'lang': lang})
    resp.set_cookie('pc_lang', lang, max_age=365 * 24 * 60 * 60, samesite='Lax')
    return resp


def api_schemes(request):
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


@csrf_exempt
def api_subscribe(request):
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


@csrf_exempt
def api_chatbot(request):
    seed_initial_data()
    lang = get_request_language(request)
    bot_str = get_chatbot_strings(lang)
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            msg = data.get('message', '').strip()
        except Exception:
            msg = ''
    else:
        msg = request.GET.get('q', '').strip()

    if not msg:
        return JsonResponse({
            'reply': bot_str['empty'],
            'schemes': [],
        })

    low = msg.lower()
    greetings = {'hi', 'hello', 'hey', 'namaste', 'hii', 'help', 'नमस्ते', 'नमस्कार', 'வணக்கம்', 'నమస్తే'}
    if low in greetings or low.startswith('hi ') or low.startswith('hello '):
        return JsonResponse({
            'reply': bot_str['greeting'],
            'schemes': [],
        })

    stop_words = {
        'what', 'is', 'are', 'the', 'for', 'how', 'to', 'apply', 'in', 'of', 'and',
        'about', 'tell', 'me', 'scheme', 'schemes', 'yojana', 'kya', 'hai', 'ke',
        'liye', 'ka', 'ki', 'ko', 'kaise', 'chahiye', 'documents', 'document',
        'eligibility', 'eligible', 'benefits', 'benefit', 'official', 'website', 'link',
    }
    synonyms = {
        'kisan': 'farmer',
        'krishi': 'agriculture',
        'mahila': 'woman',
        'women': 'woman',
        'ladies': 'woman',
        'behna': 'ladli',
        'padhai': 'student',
        'students': 'student',
        'college': 'student',
        'loan': 'mudra',
        'business': 'entrepreneur',
        'startup': 'entrepreneur',
        'hospital': 'ayushman',
        'medical': 'health',
        'bima': 'insurance',
        'senior': 'senior citizen',
        'old': 'senior citizen',
        'ghar': 'awas',
        'house': 'awas',
        'पीएम-किसान': 'pm-kisan',
        'किसान': 'farmer',
        'लाड़ली': 'ladli',
        'आयुष्मान': 'ayushman',
        'छात्रवृत्ति': 'scholarship',
        'पात्रता': 'eligibility',
        'दस्तावेज़': 'documents',
        'लाभ': 'benefits',
    }

    tokens = []
    for raw in low.replace('?', ' ').replace(',', ' ').split():
        word = synonyms.get(raw, raw)
        if len(word) >= 2 and word not in stop_words:
            tokens.append(word)

    qs = Scheme.objects.select_related('category').all()
    matched = []
    if tokens:
        scored = []
        for s in qs:
            loc_s = localize_scheme(s, lang)
            haystack = ' '.join([
                s.title, s.ministry, s.category.name, s.target_group,
                s.level, s.benefits, s.eligibility, s.documents,
                loc_s.title, loc_s.ministry, loc_s.benefits, loc_s.eligibility,
            ]).lower()
            score = 0
            for t in tokens:
                if t in s.title.lower() or t in loc_s.title.lower():
                    score += 4
                elif t in s.target_group.lower() or t in s.category.name.lower():
                    score += 3
                elif t in haystack:
                    score += 1
            if score > 0:
                scored.append((score, s))
        scored.sort(key=lambda x: (-x[0], not x[1].is_new_update, x[1].id))
        matched = [item[1] for item in scored[:3]]

    if not matched:
        return JsonResponse({
            'reply': bot_str['not_found'],
            'schemes': [],
        })

    top = localize_scheme(matched[0], lang)
    if any(k in low for k in ['doc', 'paper', 'kagaz', 'certificate', 'दस्तावेज़', 'कागदपत्रे', 'ஆவணங்கள்', 'పత్రాలు']):
        reply = bot_str['docs_reply'].format(title=top.title, documents=top.documents)
    elif any(k in low for k in ['eligib', 'criteria', 'income', 'age', 'who', 'patra', 'पात्रता', 'தகுதி', 'అర్హత']):
        reply = bot_str['elig_reply'].format(title=top.title, eligibility=top.eligibility, income=top.max_income)
    elif any(k in low for k in ['apply', 'procedure', 'step', 'kaise', 'register', 'आवेदन', 'अर्ज', 'விண்ணப்ப', 'దరఖాస్తు']):
        steps = top.apply_procedure.replace('\n', ' | ')
        reply = bot_str['apply_reply'].format(title=top.title, steps=steps)
    else:
        reply = bot_str['default_reply'].format(
            title=top.title, level=top.level_display, benefits=top.benefits, eligibility=top.eligibility
        )

    scheme_cards = []
    for s in matched:
        ls = localize_scheme(s, lang)
        scheme_cards.append({
            'id': s.id,
            'title': ls.title,
            'official_url': s.official_url,
            'level': ls.level_display,
        })

    return JsonResponse({
        'reply': reply,
        'schemes': scheme_cards,
    })
