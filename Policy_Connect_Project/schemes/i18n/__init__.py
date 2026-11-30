"""
Internationalization (i18n) helpers for Policy Connect.
Default language is English ('en').
"""
from .ui_translations import (
    SUPPORTED_LANGUAGES,
    DEFAULT_LANGUAGE,
    UI_TRANSLATIONS,
    CATEGORY_TRANSLATIONS,
    LEVEL_TRANSLATIONS,
    GROUP_TRANSLATIONS,
    SITE_SETTINGS_TRANSLATIONS,
    HERO_SLIDE_TRANSLATIONS,
)
from .scheme_translations import (
    SCHEME_TRANSLATIONS,
    CHATBOT_STRINGS,
    SUBSCRIBE_STRINGS,
)
from .dashboard_translations import DASHBOARD_TRANSLATIONS

SUPPORTED_CODES = {item['code'] for item in SUPPORTED_LANGUAGES}


# --- Section: Language Resolution Helpers ---
def get_request_language(request):
    """Return active language code from session or cookie, defaulting to 'en'."""
    lang = None
    if hasattr(request, 'session'):
        lang = request.session.get('pc_lang')
    if not lang and hasattr(request, 'COOKIES'):
        lang = request.COOKIES.get('pc_lang')
    if lang in SUPPORTED_CODES:
        return lang
    return DEFAULT_LANGUAGE


def get_language_meta(lang):
    """Return metadata dict (code, name, native label, short label) for a language code."""
    for item in SUPPORTED_LANGUAGES:
        if item['code'] == lang:
            return item
    return SUPPORTED_LANGUAGES[0]


# --- Section: Top Policies & National Policies Directory Translations (10 Languages) ---
TOP_POLICIES_TRANSLATIONS = {
    'en': {
        'top_policies_title': 'Top Policies',
        'top_policies_desc': "India's landmark national policies — click any policy icon to open its official website",
        'other_policies_btn': 'Other Policies',
        'op_dir_title': 'National Policies Directory',
        'op_dir_desc': "Explore India's New & Old Policies — click any policy card to visit its official portal.",
        'op_all': 'All',
        'op_new': 'New Policies',
        'op_old': 'Old Policies',
        'op_new_sec': 'New Policies (2012 – Present)',
        'op_old_sec': 'Old Policies (1988 – 2006)',
        'op_count_6': '6 Policies',
        'pol_nep': 'National Education Policy (NEP)',
        'pol_health': 'National Health Policy',
        'pol_youth': 'National Youth Policy',
        'pol_water': 'National Water Policy',
        'pol_env': 'National Environment Policy',
        'pol_agri': 'National Agriculture Policy',
        'pol_pop': 'National Population Policy',
        'pol_women': 'National Policy for Empowerment of Women',
        'pol_forest': 'National Forest Policy',
        'pol_nutrition': 'National Nutrition Policy',
        'pol_logistics': 'National Logistics Policy',
        'pol_green_h2': 'National Green Hydrogen Mission',
    },
    'hi': {
        'top_policies_title': 'प्रमुख नीतियाँ (Top Policies)',
        'top_policies_desc': 'भारत की प्रमुख राष्ट्रीय नीतियाँ — आधिकारिक वेबसाइट खोलने के लिए किसी भी नीति पर क्लिक करें',
        'other_policies_btn': 'अन्य नीतियाँ',
        'op_dir_title': 'राष्ट्रीय नीति निर्देशिका',
        'op_dir_desc': 'भारत की नई और पुरानी नीतियाँ देखें — आधिकारिक पोर्टल पर जाने के लिए किसी भी कार्ड पर क्लिक करें।',
        'op_all': 'सभी',
        'op_new': 'नई नीतियाँ',
        'op_old': 'पुरानी नीतियाँ',
        'op_new_sec': 'नई नीतियाँ (2012 – वर्तमान)',
        'op_old_sec': 'पुरानी नीतियाँ (1988 – 2006)',
        'op_count_6': '6 नीतियाँ',
        'pol_nep': 'राष्ट्रीय शिक्षा नीति (NEP)',
        'pol_health': 'राष्ट्रीय स्वास्थ्य नीति',
        'pol_youth': 'राष्ट्रीय युवा नीति',
        'pol_water': 'राष्ट्रीय जल नीति',
        'pol_env': 'राष्ट्रीय पर्यावरण नीति',
        'pol_agri': 'राष्ट्रीय कृषि नीति',
        'pol_pop': 'राष्ट्रीय जनसंख्या नीति',
        'pol_women': 'राष्ट्रीय महिला सशक्तिकरण नीति',
        'pol_forest': 'राष्ट्रीय वन नीति',
        'pol_nutrition': 'राष्ट्रीय पोषण नीति',
        'pol_logistics': 'राष्ट्रीय लॉजिस्टिक्स नीति',
        'pol_green_h2': 'राष्ट्रीय हरित हाइड्रोजन मिशन',
    },
    'mr': {
        'top_policies_title': 'प्रमुख धोरणे',
        'top_policies_desc': 'भारताची प्रमुख राष्ट्रीय धोरणे — अधिकृत वेबसाइट उघडण्यासाठी कोणत्याही धोरणावर क्लिक करा',
        'other_policies_btn': 'इतर धोरणे',
        'op_dir_title': 'राष्ट्रीय धोरण निर्देशिका',
        'op_dir_desc': 'भारताची नवीन आणि जुनी धोरणे पहा — अधिकृत पोर्टलवर जाण्यासाठी कोणत्याही कार्डवर क्लिक करा.',
        'op_all': 'सर्व',
        'op_new': 'नवीन धोरणे',
        'op_old': 'जुनी धोरणे',
        'op_new_sec': 'नवीन धोरणे (2012 – वर्तमान)',
        'op_old_sec': 'जुनी धोरणे (1988 – 2006)',
        'op_count_6': '6 धोरणे',
        'pol_nep': 'राष्ट्रीय शिक्षण धोरण (NEP)',
        'pol_health': 'राष्ट्रीय आरोग्य धोरण',
        'pol_youth': 'राष्ट्रीय युवा धोरण',
        'pol_water': 'राष्ट्रीय जल धोरण',
        'pol_env': 'राष्ट्रीय पर्यावरण धोरण',
        'pol_agri': 'राष्ट्रीय कृषी धोरण',
        'pol_pop': 'राष्ट्रीय लोकसंख्या धोरण',
        'pol_women': 'राष्ट्रीय महिला सक्षमीकरण धोरण',
        'pol_forest': 'राष्ट्रीय वन धोरण',
        'pol_nutrition': 'राष्ट्रीय पोषण धोरण',
        'pol_logistics': 'राष्ट्रीय लॉजिस्टिक्स धोरण',
        'pol_green_h2': 'राष्ट्रीय हरित हायड्रोजन अभियान',
    },
    'ta': {
        'top_policies_title': 'முக்கிய கொள்கைகள்',
        'top_policies_desc': 'இந்தியாவின் முக்கிய தேசிய கொள்கைகள் — அதிகாரப்பூர்வ தளத்தைத் திறக்க கிளிக் செய்யவும்',
        'other_policies_btn': 'பிற கொள்கைகள்',
        'op_dir_title': 'தேசிய கொள்கைகள் பட்டியல்',
        'op_dir_desc': 'இந்தியாவின் புதிய மற்றும் பழைய கொள்கைகளைப் பார்க்கவும் — அதிகாரப்பூர்வ தளத்திற்குச் செல்ல கிளிக் செய்யவும்.',
        'op_all': 'அனைத்தும்',
        'op_new': 'புதிய கொள்கைகள்',
        'op_old': 'பழைய கொள்கைகள்',
        'op_new_sec': 'புதிய கொள்கைகள் (2012 – தற்போது)',
        'op_old_sec': 'பழைய கொள்கைகள் (1988 – 2006)',
        'op_count_6': '6 கொள்கைகள்',
        'pol_nep': 'தேசிய கல்விக் கொள்கை (NEP)',
        'pol_health': 'தேசிய சுகாதாரக் கொள்கை',
        'pol_youth': 'தேசிய இளைஞர் கொள்கை',
        'pol_water': 'தேசிய நீர்க் கொள்கை',
        'pol_env': 'தேசிய சுற்றுச்சூழல் கொள்கை',
        'pol_agri': 'தேசிய வேளாண் கொள்கை',
        'pol_pop': 'தேசிய மக்கள்தொகை கொள்கை',
        'pol_women': 'மகளிர் மேம்பாட்டுக்கான தேசிய கொள்கை',
        'pol_forest': 'தேசிய வனக் கொள்கை',
        'pol_nutrition': 'தேசிய ஊட்டச்சத்து கொள்கை',
        'pol_logistics': 'தேசிய தளவாடக் கொள்கை',
        'pol_green_h2': 'தேசிய பசுமை ஹைட்ரஜன் இயக்கம்',
    },
    'te': {
        'top_policies_title': 'ప్రధాన విధానాలు',
        'top_policies_desc': 'భారతదేశపు ముఖ్యమైన జాతీయ విధానాలు — అధికారిక వెబ్‌సైట్ తెరవడానికి క్లిక్ చేయండి',
        'other_policies_btn': 'ఇతర విధానాలు',
        'op_dir_title': 'జాతీయ విధానాల డైరెక్టరీ',
        'op_dir_desc': 'భారతదేశపు కొత్త మరియు పాత విధానాలను చూడండి — అధికారిక పోర్టల్‌కు వెళ్లడానికి కార్డ్‌పై క్లిక్ చేయండి.',
        'op_all': 'అన్నీ',
        'op_new': 'కొత్త విధానాలు',
        'op_old': 'పాత విధానాలు',
        'op_new_sec': 'కొత్త విధానాలు (2012 – ప్రస్తుతం)',
        'op_old_sec': 'పాత విధానాలు (1988 – 2006)',
        'op_count_6': '6 విధానాలు',
        'pol_nep': 'జాతీయ విద్యా విధానం (NEP)',
        'pol_health': 'జాతీయ ఆరోగ్య విధానం',
        'pol_youth': 'జాతీయ యువజన విధానం',
        'pol_water': 'జాతీయ జల విధానం',
        'pol_env': 'జాతీయ పర్యావరణ విధానం',
        'pol_agri': 'జాతీయ వ్యవసాయ విధానం',
        'pol_pop': 'జాతీయ జనాభా విధానం',
        'pol_women': 'మహిళా సాధికారత జాతీయ విధానం',
        'pol_forest': 'జాతీయ అటవీ విధానం',
        'pol_nutrition': 'జాతీయ పోషకాహార విధానం',
        'pol_logistics': 'జాతీయ లాజిస్టిక్స్ విధానం',
        'pol_green_h2': 'జాతీయ గ్రీన్ హైడ్రోజన్ మిషన్',
    },
    'bn': {
        'top_policies_title': 'শীর্ষ নীতিমালা',
        'top_policies_desc': 'ভারতের উল্লেখযোগ্য জাতীয় নীতিমালা — অফিসিয়াল ওয়েবসাইট খুলতে যেকোনো নীতিতে ক্লিক করুন',
        'other_policies_btn': 'অন্যান্য নীতি',
        'op_dir_title': 'জাতীয় নীতি নির্দেশিকা',
        'op_dir_desc': 'ভারতের নতুন ও পুরনো নীতিমালা দেখুন — অফিসিয়াল পোর্টালে যেতে যেকোনো কার্ডে ক্লিক করুন।',
        'op_all': 'সব',
        'op_new': 'নতুন নীতি',
        'op_old': 'পুরনো নীতি',
        'op_new_sec': 'নতুন নীতি (২০১২ – বর্তমান)',
        'op_old_sec': 'পুরনো নীতি (১৯৮৮ – ২০০৬)',
        'op_count_6': '৬টি নীতি',
        'pol_nep': 'জাতীয় শিক্ষানীতি (NEP)',
        'pol_health': 'জাতীয় স্বাস্থ্য নীতি',
        'pol_youth': 'জাতীয় যুব নীতি',
        'pol_water': 'জাতীয় জল নীতি',
        'pol_env': 'জাতীয় পরিবেশ নীতি',
        'pol_agri': 'জাতীয় কৃষি নীতি',
        'pol_pop': 'জাতীয় জনসংখ্যা নীতি',
        'pol_women': 'নারী ক্ষমতায়নের জাতীয় নীতি',
        'pol_forest': 'জাতীয় বন নীতি',
        'pol_nutrition': 'জাতীয় পুষ্টি নীতি',
        'pol_logistics': 'জাতীয় লজিস্টিকস নীতি',
        'pol_green_h2': 'জাতীয় গ্রিন হাইড্রোজেন মিশন',
    },
    'gu': {
        'top_policies_title': 'મુખ્ય નીતિઓ',
        'top_policies_desc': 'ભારતની મહત્વપૂર્ણ રાષ્ટ્રીય નીતિઓ — સત્તાવાર વેબસાઇટ ખોલવા માટે કોઈપણ નીતિ પર ક્લિક કરો',
        'other_policies_btn': 'અન્ય નીતિઓ',
        'op_dir_title': 'રાષ્ટ્રીય નીતિ નિર્દેશિકા',
        'op_dir_desc': 'ભારતની નવી અને જૂની નીતિઓ જુઓ — સત્તાવાર પોર્ટલ પર જવા માટે કોઈપણ કાર્ડ પર ક્લિક કરો.',
        'op_all': 'બધી',
        'op_new': 'નવી નીતિઓ',
        'op_old': 'જૂની નીતિઓ',
        'op_new_sec': 'નવી નીતિઓ (2012 – હાલ)',
        'op_old_sec': 'જૂની નીતિઓ (1988 – 2006)',
        'op_count_6': '6 નીતિઓ',
        'pol_nep': 'રાષ્ટ્રીય શિક્ષણ નીતિ (NEP)',
        'pol_health': 'રાષ્ટ્રીય આરોગ્ય નીતિ',
        'pol_youth': 'રાષ્ટ્રીય યુવા નીતિ',
        'pol_water': 'રાષ્ટ્રીય જળ નીતિ',
        'pol_env': 'રાષ્ટ્રીય પર્યાવરણ નીતિ',
        'pol_agri': 'રાષ્ટ્રીય કૃષિ નીતિ',
        'pol_pop': 'રાષ્ટ્રીય વસ્તી નીતિ',
        'pol_women': 'મહિલા સશક્તિકરણ માટે રાષ્ટ્રીય નીતિ',
        'pol_forest': 'રાષ્ટ્રીય વન નીતિ',
        'pol_nutrition': 'રાષ્ટ્રીય પોષણ નીતિ',
        'pol_logistics': 'રાષ્ટ્રીય લોજિસ્ટિક્સ નીતિ',
        'pol_green_h2': 'રાષ્ટ્રીય ગ્રીન હાઇડ્રોજન મિશન',
    },
    'kn': {
        'top_policies_title': 'ಪ್ರಮುಖ ನೀತಿಗಳು',
        'top_policies_desc': 'ಭಾರತದ ಪ್ರಮುಖ ರಾಷ್ಟ್ರೀಯ ನೀತಿಗಳು — ಅಧಿಕೃತ ವೆಬ್‌ಸೈಟ್ ತೆರೆಯಲು ಯಾವುದೇ ನೀತಿಯ ಮೇಲೆ ಕ್ಲಿಕ್ ಮಾಡಿ',
        'other_policies_btn': 'ಇತರ ನೀತಿಗಳು',
        'op_dir_title': 'ರಾಷ್ಟ್ರೀಯ ನೀತಿಗಳ ಕೈಪಿಡಿ',
        'op_dir_desc': 'ಭಾರತದ ಹೊಸ ಮತ್ತು ಹಳೆಯ ನೀತಿಗಳನ್ನು ನೋಡಿ — ಅಧಿಕೃತ ಪೋರ್ಟಲ್‌ಗೆ ಭೇಟಿ ನೀಡಲು ಕ್ಲಿಕ್ ಮಾಡಿ.',
        'op_all': 'ಎಲ್ಲಾ',
        'op_new': 'ಹೊಸ ನೀತಿಗಳು',
        'op_old': 'ಹಳೆಯ ನೀತಿಗಳು',
        'op_new_sec': 'ಹೊಸ ನೀತಿಗಳು (2012 – ಪ್ರಸ್ತುತ)',
        'op_old_sec': 'ಹಳೆಯ ನೀತಿಗಳು (1988 – 2006)',
        'op_count_6': '6 ನೀತಿಗಳು',
        'pol_nep': 'ರಾಷ್ಟ್ರೀಯ ಶಿಕ್ಷಣ ನೀತಿ (NEP)',
        'pol_health': 'ರಾಷ್ಟ್ರೀಯ ಆರೋಗ್ಯ ನೀತಿ',
        'pol_youth': 'ರಾಷ್ಟ್ರೀಯ ಯುವ ನೀತಿ',
        'pol_water': 'ರಾಷ್ಟ್ರೀಯ ಜಲ ನೀತಿ',
        'pol_env': 'ರಾಷ್ಟ್ರೀಯ ಪರಿಸರ ನೀತಿ',
        'pol_agri': 'ರಾಷ್ಟ್ರೀಯ ಕೃಷಿ ನೀತಿ',
        'pol_pop': 'ರಾಷ್ಟ್ರೀಯ ಜನಸಂಖ್ಯಾ ನೀತಿ',
        'pol_women': 'ಮಹಿಳಾ ಸಬಲೀಕರಣದ ರಾಷ್ಟ್ರೀಯ ನೀತಿ',
        'pol_forest': 'ರಾಷ್ಟ್ರೀಯ ಅರಣ್ಯ ನೀತಿ',
        'pol_nutrition': 'ರಾಷ್ಟ್ರೀಯ ಪೌಷ್ಟಿಕಾಂಶ ನೀತಿ',
        'pol_logistics': 'ರಾಷ್ಟ್ರೀಯ ಲಾಜಿಸ್ಟಿಕ್ಸ್ ನೀತಿ',
        'pol_green_h2': 'ರಾಷ್ಟ್ರೀಯ ಹಸಿರು ಹೈಡ್ರೋಜನ್ ಮಿಷನ್',
    },
    'ml': {
        'top_policies_title': 'പ്രധാന നയങ്ങൾ',
        'top_policies_desc': 'ഇന്ത്യയുടെ പ്രധാന ദേശീയ നയങ്ങൾ — ഔദ്യോഗിക വെബ്സൈറ്റ് തുറക്കാൻ ഏതെങ്കിലും നയത്തിൽ ക്ലിക്ക് ചെയ്യുക',
        'other_policies_btn': 'മറ്റ് നയങ്ങൾ',
        'op_dir_title': 'ദേശീയ നയ ഡയറക്ടറി',
        'op_dir_desc': 'ഇന്ത്യയുടെ പുതിയതും പഴയതുമായ നയങ്ങൾ കാണുക — ഔദ്യോഗിക പോർട്ടലിലേക്ക് പോകാൻ ക്ലിക്ക് ചെയ്യുക.',
        'op_all': 'എല്ലാം',
        'op_new': 'പുതിയ നയങ്ങൾ',
        'op_old': 'പഴയ നയങ്ങൾ',
        'op_new_sec': 'പുതിയ നയങ്ങൾ (2012 – ഇതുവരെ)',
        'op_old_sec': 'പഴയ നയങ്ങൾ (1988 – 2006)',
        'op_count_6': '6 നയങ്ങൾ',
        'pol_nep': 'ദേശീയ വിദ്യാഭ്യാസ നയം (NEP)',
        'pol_health': 'ദേശീയ ആരോഗ്യ നയം',
        'pol_youth': 'ദേശീയ യുവജന നയം',
        'pol_water': 'ദേശീയ ജല നയം',
        'pol_env': 'ദേശീയ പരിസ്ഥിതി നയം',
        'pol_agri': 'ദേശീയ കാർഷിക നയം',
        'pol_pop': 'ദേശീയ ജനസംഖ്യാ നയം',
        'pol_women': 'സ്ത്രീ ശാക്തീകരണത്തിനുള്ള ദേശീയ നയം',
        'pol_forest': 'ദേശീയ വന നയം',
        'pol_nutrition': 'ദേശീയ പോഷകാഹാര നയം',
        'pol_logistics': 'ദേശീയ ലോജിസ്റ്റിക്സ് നയം',
        'pol_green_h2': 'ദേശീയ ഗ്രീൻ ഹൈഡ്രജൻ മിഷൻ',
    },
    'pa': {
        'top_policies_title': 'ਪ੍ਰਮੁੱਖ ਨੀਤੀਆਂ',
        'top_policies_desc': 'ਭਾਰਤ ਦੀਆਂ ਮਹੱਤਵਪੂਰਨ ਰਾਸ਼ਟਰੀ ਨੀਤੀਆਂ — ਅਧਿਕਾਰਤ ਵੈੱਬਸਾਈਟ ਖੋਲ੍ਹਣ ਲਈ ਕਿਸੇ ਵੀ ਨੀਤੀ ਤੇ ਕਲਿੱਕ ਕਰੋ',
        'other_policies_btn': 'ਹੋਰ ਨੀਤੀਆਂ',
        'op_dir_title': 'ਰਾਸ਼ਟਰੀ ਨੀਤੀ ਡਾਇਰੈਕਟਰੀ',
        'op_dir_desc': 'ਭਾਰਤ ਦੀਆਂ ਨਵੀਆਂ ਅਤੇ ਪੁਰਾਣੀਆਂ ਨੀਤੀਆਂ ਦੇਖੋ — ਅਧਿਕਾਰਤ ਪੋਰਟਲ ਤੇ ਜਾਣ ਲਈ ਕਲਿੱਕ ਕਰੋ।',
        'op_all': 'ਸਾਰੀਆਂ',
        'op_new': 'ਨਵੀਆਂ ਨੀਤੀਆਂ',
        'op_old': 'ਪੁਰਾਣੀਆਂ ਨੀਤੀਆਂ',
        'op_new_sec': 'ਨਵੀਆਂ ਨੀਤੀਆਂ (2012 – ਮੌਜੂਦਾ)',
        'op_old_sec': 'ਪੁਰਾਣੀਆਂ ਨੀਤੀਆਂ (1988 – 2006)',
        'op_count_6': '6 ਨੀਤੀਆਂ',
        'pol_nep': 'ਰਾਸ਼ਟਰੀ ਸਿੱਖਿਆ ਨੀਤੀ (NEP)',
        'pol_health': 'ਰਾਸ਼ਟਰੀ ਸਿਹਤ ਨੀਤੀ',
        'pol_youth': 'ਰਾਸ਼ਟਰੀ ਯੁਵਾ ਨੀਤੀ',
        'pol_water': 'ਰਾਸ਼ਟਰੀ ਜਲ ਨੀਤੀ',
        'pol_env': 'ਰਾਸ਼ਟਰੀ ਵਾਤਾਵਰਣ ਨੀਤੀ',
        'pol_agri': 'ਰਾਸ਼ਟਰੀ ਖੇਤੀਬਾੜੀ ਨੀਤੀ',
        'pol_pop': 'ਰਾਸ਼ਟਰੀ ਆਬਾਦੀ ਨੀਤੀ',
        'pol_women': 'ਮਹਿਲਾ ਸਸ਼ਕਤੀਕਰਨ ਲਈ ਰਾਸ਼ਟਰੀ ਨੀਤੀ',
        'pol_forest': 'ਰਾਸ਼ਟਰੀ ਜੰਗਲਾਤ ਨੀਤੀ',
        'pol_nutrition': 'ਰਾਸ਼ਟਰੀ ਪੋਸ਼ਣ ਨੀਤੀ',
        'pol_logistics': 'ਰਾਸ਼ਟਰੀ ਲੌਜਿਸਟਿਕਸ ਨੀਤੀ',
        'pol_green_h2': 'ਰਾਸ਼ਟਰੀ ਗ੍ਰੀਨ ਹਾਈਡ੍ਰੋਜਨ ਮਿਸ਼ਨ',
    },
}


# --- Section: Global Auth, Dashboard & Dynamic JS Translations (10 Languages) ---
EXTRA_UI_TRANSLATIONS = {
    'en': {
        'sign_in': 'Sign In',
        'sign_out': 'Sign Out',
        'admin_btn': 'Admin',
        'user_dashboard': 'User Dashboard',
        'admin_dashboard': 'Admin Dashboard',
        'contact_us': 'Contact Us',
        'save_policy': 'Save Policy',
        'saved_policy': 'Saved',
        'total_label': 'Total',
        'schemes_available_label': 'schemes available',
        'showing_verified_records': 'verified records',
        'reset_filters': 'Reset Filters',
        'no_matching_filter': 'No matching schemes found for the selected filter criteria.',
        'ud_dashboard': 'Dashboard',
        'ud_all_schemes': 'All Policies & Schemes',
        'ud_new_updates': 'New Updates',
        'ud_ai_assistant': 'AI Policy Assistant',
        'ud_saved_policies': 'Saved Policies',
        'ud_app_guide': 'Application Guide',
        'ud_my_profile': 'My Profile',
        'ud_about_us': 'About Us',
        'ud_search_placeholder': 'Search for schemes... (e.g. PM Kisan, Ayushman Bharat)',
    },
    'hi': {
        'sign_in': 'साइन इन',
        'sign_out': 'साइन आउट',
        'admin_btn': 'एडमिन',
        'user_dashboard': 'यूज़र डैशबोर्ड',
        'admin_dashboard': 'एडमिन डैशबोर्ड',
        'contact_us': 'संपर्क करें',
        'save_policy': 'योजना सेव करें',
        'saved_policy': 'सेव किया गया',
        'total_label': 'कुल',
        'schemes_available_label': 'योजनाएं उपलब्ध',
        'showing_verified_records': 'सत्यापित रिकॉर्ड',
        'reset_filters': 'फ़िल्टर रीसेट करें',
        'no_matching_filter': 'चयनित फ़िल्टर के लिए कोई योजना नहीं मिली।',
        'ud_dashboard': 'डैशबोर्ड',
        'ud_all_schemes': 'सभी नीतियाँ एवं योजनाएं',
        'ud_new_updates': 'नए अपडेट',
        'ud_ai_assistant': 'AI नीति सहायक',
        'ud_saved_policies': 'सेव की गई योजनाएं',
        'ud_app_guide': 'आवेदन मार्गदर्शिका',
        'ud_my_profile': 'मेरी प्रोफ़ाइल',
        'ud_about_us': 'हमारे बारे में',
        'ud_search_placeholder': 'योजनाएं खोजें... (जैसे पीएम किसान, आयुष्मान भारत)',
    },
    'mr': {
        'sign_in': 'साइन इन',
        'sign_out': 'साइन आउट',
        'admin_btn': 'अॅडमिन',
        'user_dashboard': 'युजर डॅशबोर्ड',
        'admin_dashboard': 'अॅडमिन डॅशबोर्ड',
        'contact_us': 'संपर्क साधा',
        'save_policy': 'योजना जतन करा',
        'saved_policy': 'जतन केले',
        'total_label': 'एकूण',
        'schemes_available_label': 'योजना उपलब्ध',
        'showing_verified_records': 'सत्यापित नोंदी',
        'reset_filters': 'फिल्टर रीसेट करा',
        'no_matching_filter': 'निवडलेल्या निकषांनुसार कोणतीही योजना सापडली नाही.',
        'ud_dashboard': 'डॅशबोर्ड',
        'ud_all_schemes': 'सर्व धोरणे व योजना',
        'ud_new_updates': 'नवीन अपडेट्स',
        'ud_ai_assistant': 'AI धोरण सहाय्यक',
        'ud_saved_policies': 'जतन केलेल्या योजना',
        'ud_app_guide': 'अर्ज मार्गदर्शिका',
        'ud_my_profile': 'माझी प्रोफाइल',
        'ud_about_us': 'आमच्याबद्दल',
        'ud_search_placeholder': 'योजना शोधा... (उदा. पीएम किसान, आयुष्मान भारत)',
    },
    'ta': {
        'sign_in': 'உள்நுழைக',
        'sign_out': 'வெளியேறு',
        'admin_btn': 'நிர்வாகி',
        'user_dashboard': 'பயனர் டாஷ்போர்டு',
        'admin_dashboard': 'நிர்வாக டாஷ்போர்டு',
        'contact_us': 'தொடர்பு கொள்ள',
        'save_policy': 'திட்டத்தை சேமி',
        'saved_policy': 'சேமிக்கப்பட்டது',
        'total_label': 'மொத்தம்',
        'schemes_available_label': 'திட்டங்கள் உள்ளன',
        'showing_verified_records': 'சரிபார்க்கப்பட்ட பதிவுகள்',
        'reset_filters': 'வடிகட்டிகளை மீட்டமை',
        'no_matching_filter': 'தேர்ந்தெடுக்கப்பட்ட அளவுகோல்களுக்கு திட்டங்கள் இல்லை.',
        'ud_dashboard': 'டாஷ்போர்டு',
        'ud_all_schemes': 'அனைத்து திட்டங்கள்',
        'ud_new_updates': 'புதிய அறிவிப்புகள்',
        'ud_ai_assistant': 'AI திட்ட உதவியாளர்',
        'ud_saved_policies': 'சேமித்த திட்டங்கள்',
        'ud_app_guide': 'விண்ணப்ப வழிகாட்டி',
        'ud_my_profile': 'என் சுயவிவரம்',
        'ud_about_us': 'எங்களைப் பற்றி',
        'ud_search_placeholder': 'திட்டங்களைத் தேடுங்கள்...',
    },
    'te': {
        'sign_in': 'సైన్ ఇన్',
        'sign_out': 'సైన్ అవుట్',
        'admin_btn': 'అడ్మిన్',
        'user_dashboard': 'యూజర్ డ్యాష్‌బోర్డ్',
        'admin_dashboard': 'అడ్మిన్ డ్యాష్‌బోర్డ్',
        'contact_us': 'సంప్రదించండి',
        'save_policy': 'పథకాన్ని సేవ్ చేయండి',
        'saved_policy': 'సేవ్ చేయబడింది',
        'total_label': 'మొత్తం',
        'schemes_available_label': 'పథకాలు అందుబాటులో ఉన్నాయి',
        'showing_verified_records': 'ధృవీకరించబడిన రికార్డులు',
        'reset_filters': 'ఫిల్టర్లను రీసెట్ చేయండి',
        'no_matching_filter': 'ఎంచుకున్న ఫిల్టర్లకు పథకాలు కనుగొనబడలేదు.',
        'ud_dashboard': 'డ్యాష్‌బోర్డ్',
        'ud_all_schemes': 'అన్ని విధానాలు & పథకాలు',
        'ud_new_updates': 'కొత్త అప్‌డేట్లు',
        'ud_ai_assistant': 'AI పాలసీ సహాయకుడు',
        'ud_saved_policies': 'సేవ్ చేసిన పథకాలు',
        'ud_app_guide': 'దరఖాస్తు గైడ్',
        'ud_my_profile': 'నా ప్రొఫైల్',
        'ud_about_us': 'మా గురించి',
        'ud_search_placeholder': 'పథకాలను వెతకండి...',
    },
    'bn': {
        'sign_in': 'সাইন ইন',
        'sign_out': 'সাইন আউট',
        'admin_btn': 'অ্যাডমিন',
        'user_dashboard': 'ইউজার ড্যাশবোর্ড',
        'admin_dashboard': 'অ্যাডমিন ড্যাশবোর্ড',
        'contact_us': 'যোগাযোগ করুন',
        'save_policy': 'প্রকল্প সেভ করুন',
        'saved_policy': 'সেভ করা হয়েছে',
        'total_label': 'মোট',
        'schemes_available_label': 'প্রকল্প উপলব্ধ',
        'showing_verified_records': 'যাচাইকৃত রেকর্ড',
        'reset_filters': 'ফিল্টার রিসেট করুন',
        'no_matching_filter': 'নির্বাচিত ফিল্টারের জন্য কোনো প্রকল্প পাওয়া যায়নি।',
        'ud_dashboard': 'ড্যাশবোর্ড',
        'ud_all_schemes': 'সকল নীতি ও প্রকল্প',
        'ud_new_updates': 'নতুন আপডেট',
        'ud_ai_assistant': 'AI নীতি সহায়ক',
        'ud_saved_policies': 'সংরক্ষিত প্রকল্প',
        'ud_app_guide': 'আবেদন নির্দেশিকা',
        'ud_my_profile': 'আমার প্রোফাইল',
        'ud_about_us': 'আমাদের সম্পর্কে',
        'ud_search_placeholder': 'প্রকল্প খুঁজুন...',
    },
    'gu': {
        'sign_in': 'સાઇન ઇન',
        'sign_out': 'સાઇન આઉટ',
        'admin_btn': 'એડમિન',
        'user_dashboard': 'યુઝર ડેશબોર્ડ',
        'admin_dashboard': 'એડમિન ડેશબોર્ડ',
        'contact_us': 'સંપર્ક કરો',
        'save_policy': 'યોજના સેવ કરો',
        'saved_policy': 'સેવ કરેલ',
        'total_label': 'કુલ',
        'schemes_available_label': 'યોજનાઓ ઉપલબ્ધ',
        'showing_verified_records': 'ચકાસાયેલ રેકોર્ડ્સ',
        'reset_filters': 'ફિલ્ટર્સ રીસેટ કરો',
        'no_matching_filter': 'પસંદ કરેલ ફિલ્ટર્સ માટે કોઈ યોજના મળી નથી.',
        'ud_dashboard': 'ડેશબોર્ડ',
        'ud_all_schemes': 'બધી નીતિઓ અને યોજનાઓ',
        'ud_new_updates': 'નવા અપડેટ્સ',
        'ud_ai_assistant': 'AI નીતિ સહાયક',
        'ud_saved_policies': 'સેવ કરેલ યોજનાઓ',
        'ud_app_guide': 'અરજી માર્ગદર્શિકા',
        'ud_my_profile': 'મારી પ્રોફાઇલ',
        'ud_about_us': 'અમારા વિશે',
        'ud_search_placeholder': 'યોજનાઓ શોધો...',
    },
    'kn': {
        'sign_in': 'ಸೈನ್ ಇನ್',
        'sign_out': 'ಸೈನ್ ಔಟ್',
        'admin_btn': 'ನಿರ್ವಾಹಕ',
        'user_dashboard': 'ಬಳಕೆದಾರ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್',
        'admin_dashboard': 'ನಿರ್ವಾಹಕ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್',
        'contact_us': 'ಸಂಪರ್ಕಿಸಿ',
        'save_policy': 'ಯೋಜನೆ ಉಳಿಸಿ',
        'saved_policy': 'ಉಳಿಸಲಾಗಿದೆ',
        'total_label': 'ಒಟ್ಟು',
        'schemes_available_label': 'ಯೋಜನೆಗಳು ಲಭ್ಯವಿದೆ',
        'showing_verified_records': 'ಪರಿಶೀಲಿಸಿದ ದಾಖಲೆಗಳು',
        'reset_filters': 'ಫಿಲ್ಟರ್ ಮರುಹೊಂದಿಸಿ',
        'no_matching_filter': 'ಆಯ್ಕೆಮಾಡಿದ ಫಿಲ್ಟರ್‌ಗಳಿಗೆ ಯಾವುದೇ ಯೋಜನೆಗಳು ಕಂಡುಬಂದಿಲ್ಲ.',
        'ud_dashboard': 'ಡ್ಯಾಶ್‌ಬೋರ್ಡ್',
        'ud_all_schemes': 'ಎಲ್ಲಾ ನೀತಿಗಳು ಮತ್ತು ಯೋಜನೆಗಳು',
        'ud_new_updates': 'ಹೊಸ ನವೀಕರಣಗಳು',
        'ud_ai_assistant': 'AI ನೀತಿ ಸಹಾಯಕ',
        'ud_saved_policies': 'ಉಳಿಸಿದ ಯೋಜನೆಗಳು',
        'ud_app_guide': 'ಅರ್ಜಿ ಮಾರ್ಗದರ್ಶಿ',
        'ud_my_profile': 'ನನ್ನ ಪ್ರೊಫೈಲ್',
        'ud_about_us': 'ನಮ್ಮ ಬಗ್ಗೆ',
        'ud_search_placeholder': 'ಯೋಜನೆಗಳನ್ನು ಹುಡುಕಿ...',
    },
    'ml': {
        'sign_in': 'സൈൻ ഇൻ',
        'sign_out': 'സൈൻ ഔട്ട്',
        'admin_btn': 'അഡ്മിൻ',
        'user_dashboard': 'യൂസർ ഡാഷ്ബോർഡ്',
        'admin_dashboard': 'അഡ്മിൻ ഡാഷ്ബോർഡ്',
        'contact_us': 'ബന്ധപ്പെടുക',
        'save_policy': 'പദ്ധതി സേവ് ചെയ്യുക',
        'saved_policy': 'സേവ് ചെയ്തു',
        'total_label': 'ആകെ',
        'schemes_available_label': 'പദ്ധതികൾ ലഭ്യമാണ്',
        'showing_verified_records': 'പരിശോധിച്ച രേഖകൾ',
        'reset_filters': 'ഫിൽട്ടറുകൾ റീസെറ്റ് ചെയ്യുക',
        'no_matching_filter': 'തിരഞ്ഞെടുത്ത ഫിൽട്ടറുകൾക്ക് പദ്ധതികൾ കണ്ടെത്തിയില്ല.',
        'ud_dashboard': 'ഡാഷ്ബോർഡ്',
        'ud_all_schemes': 'എല്ലാ നയങ്ങളും പദ്ധതികളും',
        'ud_new_updates': 'പുതിയ അപ്‌ഡേറ്റുകൾ',
        'ud_ai_assistant': 'AI നയ സഹായി',
        'ud_saved_policies': 'സേവ് ചെയ്ത പദ്ധതികൾ',
        'ud_app_guide': 'അപേക്ഷാ ഗൈഡ്',
        'ud_my_profile': 'എന്റെ പ്രൊഫൈൽ',
        'ud_about_us': 'ഞങ്ങളെക്കുറിച്ച്',
        'ud_search_placeholder': 'പദ്ധതികൾ തിരയുക...',
    },
    'pa': {
        'sign_in': 'ਸਾਈਨ ਇਨ',
        'sign_out': 'ਸਾਈਨ ਆਉਟ',
        'admin_btn': 'ਐਡਮਿਨ',
        'user_dashboard': 'ਯੂਜ਼ਰ ਡੈਸ਼ਬੋਰਡ',
        'admin_dashboard': 'ਐਡਮਿਨ ਡੈਸ਼ਬੋਰਡ',
        'contact_us': 'ਸੰਪਰਕ ਕਰੋ',
        'save_policy': 'ਯੋਜਨਾ ਸੇਵ ਕਰੋ',
        'saved_policy': 'ਸੇਵ ਕੀਤਾ',
        'total_label': 'ਕੁੱਲ',
        'schemes_available_label': 'ਯੋਜਨਾਵਾਂ ਉਪਲਬਧ',
        'showing_verified_records': 'ਤਸਦੀਕਸ਼ੁਦਾ ਰਿਕਾਰਡ',
        'reset_filters': 'ਫਿਲਟਰ ਰੀਸੈੱਟ ਕਰੋ',
        'no_matching_filter': 'ਚੁਣੇ ਗਏ ਫਿਲਟਰਾਂ ਲਈ ਕੋਈ ਯੋਜਨਾ ਨਹੀਂ ਮਿਲੀ।',
        'ud_dashboard': 'ਡੈਸ਼ਬੋਰਡ',
        'ud_all_schemes': 'ਸਾਰੀਆਂ ਨੀਤੀਆਂ ਅਤੇ ਯੋਜਨਾਵਾਂ',
        'ud_new_updates': 'ਨਵੇਂ ਅੱਪਡੇਟ',
        'ud_ai_assistant': 'AI ਨੀਤੀ ਸਹਾਇਕ',
        'ud_saved_policies': 'ਸੇਵ ਕੀਤੀਆਂ ਯੋਜਨਾਵਾਂ',
        'ud_app_guide': 'ਅਰਜ਼ੀ ਗਾਈਡ',
        'ud_my_profile': 'ਮੇਰੀ ਪ੍ਰੋਫਾਈਲ',
        'ud_about_us': 'ਸਾਡੇ ਬਾਰੇ',
        'ud_search_placeholder': 'ਯੋਜਨਾਵਾਂ ਖੋਜੋ...',
    },
}


def get_ui_strings(lang):
    """Return full UI translation dict with English fallback for any missing key."""
    base = dict(UI_TRANSLATIONS['en'])
    base.update(TOP_POLICIES_TRANSLATIONS['en'])
    base.update(EXTRA_UI_TRANSLATIONS['en'])
    base.update(DASHBOARD_TRANSLATIONS['en'])
    if lang != 'en' and lang in UI_TRANSLATIONS:
        base.update(UI_TRANSLATIONS[lang])
    if lang != 'en' and lang in TOP_POLICIES_TRANSLATIONS:
        base.update(TOP_POLICIES_TRANSLATIONS[lang])
    if lang != 'en' and lang in EXTRA_UI_TRANSLATIONS:
        base.update(EXTRA_UI_TRANSLATIONS[lang])
    if lang != 'en' and lang in DASHBOARD_TRANSLATIONS:
        base.update(DASHBOARD_TRANSLATIONS[lang])
    return base


# --- Section: Site Settings & Hero Slide Localization ---
def localize_site_settings(settings_obj, lang):
    """Return a dict of SiteSettings fields translated into `lang` with English defaults."""
    if settings_obj is None:
        return None
    fields = [
        'topbar_text', 'portal_kicker', 'site_name', 'site_tagline',
        'about_heading', 'about_paragraph_1', 'about_paragraph_2', 'about_paragraph_3',
        'about_card_title', 'does_kicker', 'does_heading', 'does_subheading',
        'footer_about', 'footer_credits_title', 'footer_credits_details', 'footer_copyright',
    ]
    data = {f: getattr(settings_obj, f, '') for f in fields}
    if lang != 'en' and lang in SITE_SETTINGS_TRANSLATIONS:
        for k, v in SITE_SETTINGS_TRANSLATIONS[lang].items():
            if v:
                data[k] = v
    return data


def localize_hero_slides(slides, lang):
    """Return a list of HeroSlide dicts with translated text fields for `lang`."""
    result = []
    for sl in slides:
        item = {
            'id': sl.id,
            'kicker': sl.kicker,
            'title': sl.title,
            'highlight_text': sl.highlight_text,
            'description': sl.description,
            'primary_btn_text': sl.primary_btn_text,
            'primary_btn_url': sl.primary_btn_url,
            'secondary_btn_text': sl.secondary_btn_text,
            'secondary_btn_url': sl.secondary_btn_url,
            'theme': sl.theme,
            'badge_value': sl.badge_value,
            'badge_label': sl.badge_label,
            'order': sl.order,
        }
        if lang != 'en':
            tr = HERO_SLIDE_TRANSLATIONS.get(sl.order, {}).get(lang)
            if tr:
                item.update(tr)
        result.append(item)
    return result


# --- Section: Localized Category & Scheme Proxy Classes ---
class LocalizedCategory:
    """Lightweight proxy around Category with localized name."""

    def __init__(self, cat, lang):
        self._cat = cat
        self.id = cat.id
        self.slug = cat.slug
        self.total_count = cat.total_count
        self.icon = cat.icon
        if lang != 'en':
            self.name = CATEGORY_TRANSLATIONS.get(cat.slug, {}).get(lang, cat.name)
        else:
            self.name = cat.name


class LocalizedScheme:
    """Lightweight proxy around Scheme with localized fields and English fallback."""

    def __init__(self, scheme, lang):
        self._scheme = scheme
        self.id = scheme.id
        self.official_url = scheme.official_url
        self.is_new_update = scheme.is_new_update
        self.updated_at = scheme.updated_at
        self.max_income = scheme.max_income
        self.level = scheme.level
        self.target_group = scheme.target_group
        self.category = LocalizedCategory(scheme.category, lang)

        tr = SCHEME_TRANSLATIONS.get(scheme.title, {}).get(lang, {}) if lang != 'en' else {}
        self.title = tr.get('title', scheme.title)
        self.ministry = tr.get('ministry', scheme.ministry)
        self.benefits = tr.get('benefits', scheme.benefits)
        self.eligibility = tr.get('eligibility', scheme.eligibility)
        self.documents = tr.get('documents', scheme.documents)
        self.apply_procedure = tr.get('apply_procedure', scheme.apply_procedure)
        self.update_note = tr.get('update_note', scheme.update_note)

        self.level_display = LEVEL_TRANSLATIONS.get(scheme.level, {}).get(
            lang, scheme.get_level_display()
        )
        self.target_group_display = GROUP_TRANSLATIONS.get(scheme.target_group, {}).get(
            lang, scheme.get_target_group_display()
        )

    def get_level_display(self):
        return self.level_display

    def get_target_group_display(self):
        return self.target_group_display


def localize_category(cat, lang):
    """Wrap a Category instance in a LocalizedCategory proxy for `lang`."""
    return LocalizedCategory(cat, lang)


def localize_scheme(scheme, lang):
    """Wrap a Scheme instance in a LocalizedScheme proxy for `lang`."""
    return LocalizedScheme(scheme, lang)


def get_chatbot_strings(lang):
    """Return localized HelpAI chatbot UI/fallback strings for `lang`."""
    return CHATBOT_STRINGS.get(lang, CHATBOT_STRINGS['en'])


def get_subscribe_strings(lang):
    """Return localized email subscription response messages for `lang`."""
    return SUBSCRIBE_STRINGS.get(lang, SUBSCRIBE_STRINGS['en'])
