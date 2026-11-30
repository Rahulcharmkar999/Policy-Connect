"""
Policy Connect — Dedicated AI Assistant (ChatGPT / OpenAI API)
--------------------------------------------------------------
Trained/grounded on the entire Policy Connect website, portal features,
categories, and live database of Central & State (MP) Government schemes.
"""

import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from django.conf import settings
from .models import AIUsageLog, Category, Scheme, SiteSettings
from .rag_engine import retrieve_context
from .i18n import (
    SUPPORTED_LANGUAGES,
    get_chatbot_strings,
    localize_scheme,
)


def _read_dotenv_vars():
    """Read key=value pairs from local .env files if present."""
    env_vars = {}
    for env_path in (Path(settings.BASE_DIR) / '.env', Path(settings.BASE_DIR).parent / '.env'):
        if env_path.is_file():
            try:
                for line in env_path.read_text(encoding='utf-8').splitlines():
                    line = line.strip()
                    if not line or line.startswith('#') or '=' not in line:
                        continue
                    k, v = line.split('=', 1)
                    env_vars[k.strip()] = v.strip().strip('"').strip("'")
            except OSError:
                pass
    return env_vars


def _get_llm_config():
    """Return configured LLM provider credentials from environment, settings, or .env."""
    dotenv = _read_dotenv_vars()
    provider = (os.environ.get('AI_PROVIDER') or dotenv.get('AI_PROVIDER') or 'auto').strip().lower()
    gemini_key = os.environ.get('GEMINI_API_KEY') or dotenv.get('GEMINI_API_KEY') or ''
    gemini_model = os.environ.get('GEMINI_MODEL') or dotenv.get('GEMINI_MODEL') or 'gemini-2.0-flash'
    openai_key = os.environ.get('OPENAI_API_KEY') or getattr(settings, 'OPENAI_API_KEY', '') or dotenv.get('OPENAI_API_KEY') or ''
    openai_model = os.environ.get('OPENAI_MODEL') or getattr(settings, 'OPENAI_MODEL', 'gpt-4o-mini') or dotenv.get('OPENAI_MODEL') or 'gpt-4o-mini'
    return {
        'provider': provider,
        'gemini_key': gemini_key,
        'gemini_model': gemini_model,
        'openai_key': openai_key,
        'openai_model': openai_model,
    }


def _get_openai_config():
    """Read OPENAI_API_KEY and OPENAI_MODEL from env, settings, or local .env file."""
    cfg = _get_llm_config()
    return cfg['openai_key'], cfg['openai_model']


# --- Section: Language Auto-Detection & Adaptive Mode Resolution ---
_HINGLISH_MARKERS = {
    'kya', 'hai', 'hain', 'kaise', 'mujhe', 'chahiye', 'batao', 'btao', 'yojana',
    'milega', 'milti', 'kitna', 'kitne', 'kaun', 'kon', 'kisan', 'mahila', 'ghar',
    'paisa', 'paise', 'madad', 'isme', 'iska', 'uska', 'mere', 'meri', 'hamare',
    'sarkari', 'form', 'bharna', 'kare', 'karen', 'samjhao', 'asaan', 'bhasha',
}
_BUNDELI_MARKERS = {'hamai', 'humai', 'kauno', 'kaha', 'kahe', 'maiya', 'bhaiya', 'batado', 'batayiye', 'hamaye'}


def detect_language(text, fallback_lang='en'):
    """Detect user's language (Hindi, Hinglish, Bundeli, regional scripts, or English)."""
    if not text or not text.strip():
        return fallback_lang or 'en'
    if re.search(r'[\u0900-\u097F]', text):
        # Devanagari script: distinguish Marathi cues vs Hindi
        low = text.lower()
        if any(w in low for w in ['आहे', 'तुम्ही', 'माझ्या', 'कसे', 'माहिती', 'योजनेचे']):
            return 'mr'
        return 'hi'
    if re.search(r'[\u0B80-\u0BFF]', text):
        return 'ta'
    if re.search(r'[\u0C00-\u0C7F]', text):
        return 'te'
    if re.search(r'[\u0980-\u09FF]', text):
        return 'bn'
    if re.search(r'[\u0A80-\u0AFF]', text):
        return 'gu'
    if re.search(r'[\u0C80-\u0CFF]', text):
        return 'kn'
    if re.search(r'[\u0D00-\u0D7F]', text):
        return 'ml'
    if re.search(r'[\u0A00-\u0A7F]', text):
        return 'pa'

    words = set(re.findall(r'[a-z]+', text.lower()))
    if words & _BUNDELI_MARKERS:
        return 'bundeli'
    if len(words & _HINGLISH_MARKERS) >= 1:
        return 'hinglish'
    return fallback_lang if fallback_lang in LANG_NAME_MAP else 'en'


def resolve_response_mode(user_message, requested_mode='auto'):
    """Resolve effective response style ('simple', 'detailed', or 'technical') from user request or complexity."""
    low = (user_message or '').lower()
    if any(k in low for k in ['explain simply', 'simple', 'asaan', 'easy', 'short answer', 'chhota', 'brief', 'samjhao']):
        return 'simple'
    if any(k in low for k in ['technically', 'technical', 'legal', 'policy depth', 'rules in depth']):
        return 'technical'
    if any(k in low for k in ['in detail', 'detail', 'detailed', 'full detail', 'vistar', 'poori jankari', 'with examples']):
        return 'detailed'

    if requested_mode in ('simple', 'detailed', 'technical'):
        return requested_mode

    # Auto mode: adapt to question length, terminology, and language
    detected = detect_language(user_message)
    if detected in ('hinglish', 'bundeli') or len(user_message.split()) <= 6:
        return 'simple'
    if any(k in low for k in ['eligibility', 'criteria', 'exclusions', 'procedure', 'documents', 'income ceiling', 'guidelines', 'compare']):
        return 'detailed'
    return 'simple'


# --- Section: Language Name Mapping ---
LANG_NAME_MAP = {item['code']: item['name'] for item in SUPPORTED_LANGUAGES}
LANG_NAME_MAP['hinglish'] = 'Hinglish (simple Hindi written in English/Roman script)'
LANG_NAME_MAP['bundeli'] = 'Bundeli / simple Hindi'

# --- Section: Multilingual Basic Q&A Strings (All 10 Languages) ---
BASIC_QA_STRINGS = {
    'en': {
        'website': "Policy Connect is a free, unified Government Scheme Discovery Portal. Browse 9 Ministry Sectors, filter schemes by Citizen Group, Level (Central/State MP), or Annual Income, view required documents & steps, and apply directly on verified .gov.in portals.",
        'login': "Click 'Sign In' at the top-right to log in or register using Mobile, Username, or Email. In your User Dashboard (/user-dashboard/), you can save/bookmark schemes, update your profile, and get personalized scheme recommendations.",
        'language': "Use the Language selector at the top-right of the navbar to switch Policy Connect between 10 Indian languages: English, Hindi, Marathi, Tamil, Telugu, Bengali, Gujarati, Kannada, Malayalam, and Punjabi.",
        'contact': "For help or support, email policyconnect.support@gmail.com or call +91 98765 43210 (Bhopal, Madhya Pradesh, India).",
        'free_official': "Policy Connect is 100% free for all citizens. It helps you discover schemes and redirects you directly to official government (.gov.in) portals to apply safely.",
        'ask_profession': "No problem! Just tell or speak your profession or need — such as Farmer, Student, Woman, Shopkeeper/Business, Senior Citizen, Health, or Housing — and I will tell you all matching schemes and benefits.",
        'prof_header': "Matching government schemes & benefits for your profile:",
        'benefits_prefix': "Key benefits of {title}: {benefits}",
    },
    'hi': {
        'website': "पॉलिसी कनेक्ट एक निःशुल्क सरकारी योजना खोज पोर्टल है। यहाँ आप 9 क्षेत्रों में केंद्र व राज्य सरकार की योजनाएं खोज सकते हैं, पात्रता व दस्तावेज़ देख सकते हैं, और सीधे आधिकारिक .gov.in पोर्टल पर आवेदन कर सकते हैं।",
        'login': "ऊपर दाईं ओर 'Sign In' पर क्लिक करके मोबाइल, यूज़रनेम या ईमेल से लॉगिन/रजिस्टर करें। यूज़र डैशबोर्ड में आप योजनाएं सेव कर सकते हैं और अपनी प्रोफ़ाइल के अनुसार सुझाव देख सकते हैं।",
        'language': "नेविगेशन बार में ऊपर दाईं ओर भाषा (Language) बटन से आप अंग्रेज़ी, हिन्दी, मराठी, तमिल, तेलुगु, बंगाली, गुजराती, कन्नड़, मलयालम और पंजाबी में से कोई भी भाषा चुन सकते हैं।",
        'contact': "सहायता के लिए policyconnect.support@gmail.com पर ईमेल करें या +91 98765 43210 पर संपर्क करें (भोपाल, मध्य प्रदेश)।",
        'free_official': "पॉलिसी कनेक्ट सभी नागरिकों के लिए 100% निःशुल्क है। यह आपको सही योजना खोजकर सीधे आधिकारिक सरकारी (.gov.in) वेबसाइट पर ले जाता है।",
        'ask_profession': "कोई बात नहीं! आप बस अपना पेशा या ज़रूरत बोलें या लिखें — जैसे किसान, छात्र, महिला, व्यापारी/दुकानदार, वरिष्ठ नागरिक, स्वास्थ्य या आवास — मैं आपको सभी उपयुक्त योजनाओं के लाभ बताऊंगा।",
        'prof_header': "आपके पेशे/श्रेणी के लिए उपयुक्त सरकारी योजनाएं और उनके लाभ:",
        'benefits_prefix': "{title} के मुख्य लाभ: {benefits}",
    },
    'mr': {
        'website': "पॉलिसी कनेक्ट हे मोफत सरकारी योजना शोध पोर्टल आहे. येथे तुम्ही केंद्र व राज्य सरकारच्या योजना शोधू शकता, पात्रता व कागदपत्रे पाहू शकता आणि थेट अधिकृत .gov.in पोर्टलवर अर्ज करू शकता.",
        'login': "वर उजवीकडे 'Sign In' वर क्लिक करून मोबाईल, युजरनेम किंवा ईमेलने लॉगिन/नोंदणी करा. युजर डॅशबोर्डमध्ये तुम्ही योजना सेव्ह करू शकता.",
        'language': "वरच्या उजव्या कोपऱ्यातील भाषा बटणावरून तुम्ही मराठीसह 10 भारतीय भाषांमध्ये पोर्टल वापरू शकता.",
        'contact': "मदतीसाठी policyconnect.support@gmail.com वर ईमेल करा किंवा +91 98765 43210 वर संपर्क साधा.",
        'free_official': "पॉलिसी कनेक्ट सर्व नागरिकांसाठी 100% मोफत आहे आणि थेट अधिकृत .gov.in वेबसाइटवर घेऊन जाते.",
        'ask_profession': "काही हरकत नाही! फक्त तुमचा व्यवसाय किंवा गरज सांगा — जसे शेतकरी, विद्यार्थी, महिला, दुकानदार/व्यवसाय, ज्येष्ठ नागरिक, आरोग्य किंवा घर — मी तुम्हाला सर्व योग्य योजनांचे फायदे सांगेन.",
        'prof_header': "तुमच्या व्यवसायासाठी/गटासाठी उपयुक्त सरकारी योजना आणि फायदे:",
        'benefits_prefix': "{title} चे मुख्य फायदे: {benefits}",
    },
    'ta': {
        'website': "பாலிசி கனெக்ட் ஒரு இலவச அரசு திட்ட தேடல் தளம். 9 துறைகளில் மத்திய மற்றும் மாநில அரசு திட்டங்களைத் தேடி, தகுதி மற்றும் ஆவணங்களைப் பார்த்து, அதிகாரப்பூர்வ .gov.in தளத்தில் விண்ணப்பிக்கலாம்.",
        'login': "மேல் வலதுபுறத்தில் உள்ள 'Sign In' மூலம் மொபைல், பயனர்பெயர் அல்லது மின்னஞ்சல் கொண்டு உள்நுழையலாம். டாஷ்போர்டில் திட்டங்களைச் சேமிக்கலாம்.",
        'language': "மேல் வலதுபுறத்தில் உள்ள மொழி பொத்தான் மூலம் தமிழ் உட்பட 10 இந்திய மொழிகளில் தளத்தைப் பயன்படுத்தலாம்.",
        'contact': "உதவிக்கு policyconnect.support@gmail.com என்ற மின்னஞ்சல் அல்லது +91 98765 43210 என்ற எண்ணைத் தொடர்பு கொள்ளவும்.",
        'free_official': "பாலிசி கனெக்ட் 100% இலவசம். இது உங்களை நேரடியாக அதிகாரப்பூர்வ .gov.in அரசு தளங்களுக்கு அழைத்துச் செல்லும்.",
        'ask_profession': "பரவாயில்லை! உங்கள் தொழில் அல்லது தேவையைச் சொல்லுங்கள் — விவசாயி, மாணவர், பெண், வியாபாரி, மூத்த குடிமகன், மருத்துவம் அல்லது வீடு — பொருத்தமான திட்டங்களைச் சொல்கிறேன்.",
        'prof_header': "உங்கள் தொழிலுக்குப் பொருத்தமான அரசு திட்டங்கள் மற்றும் நன்மைகள்:",
        'benefits_prefix': "{title} முக்கிய நன்மைகள்: {benefits}",
    },
    'te': {
        'website': "పాలసీ కనెక్ట్ ఒక ఉచిత ప్రభుత్వ పథకాల పోర్టల్. మీరు 9 రంగాలలో కేంద్ర మరియు రాష్ట్ర పథకాలను వెతకవచ్చు, అర్హత & పత్రాలు చూడవచ్చు మరియు అధికారిక .gov.in పోర్టల్‌లో దరఖాస్తు చేయవచ్చు.",
        'login': "పైభాగంలో కుడివైపు ఉన్న 'Sign In' ద్వారా మొబైల్, యూజర్‌నేమ్ లేదా ఇమెయిల్‌తో లాగిన్/రిజిస్టర్ అవ్వండి. డ్యాష్‌బోర్డ్‌లో పథకాలను సేవ్ చేసుకోవచ్చు.",
        'language': "పైభాగంలో ఉన్న Language బటన్ ద్వారా తెలుగు సహా 10 భారతీయ భాషలలో పోర్టల్‌ను ఉపయోగించవచ్చు.",
        'contact': "సహాయం కోసం policyconnect.support@gmail.com కు ఇమెయిల్ చేయండి లేదా +91 98765 43210 కు కాల్ చేయండి.",
        'free_official': "పాలసీ కనెక్ట్ 100% ఉచితం మరియు మిమ్మల్ని నేరుగా అధికారిక .gov.in వెబ్‌సైట్‌లకు తీసుకువెళుతుంది.",
        'ask_profession': "పర్వాలేదు! మీ వృత్తి లేదా అవసరాన్ని చెప్పండి — రైతు, విద్యార్థి, మహిళ, వ్యాపారి, సీనియర్ సిటిజన్, ఆరోగ్యం లేదా ఇల్లు — మీకు సరిపోయే పథకాల ప్రయోజనాలు చెప్తాను.",
        'prof_header': "మీ వృత్తి/వర్గానికి సరిపోయే ప్రభుత్వ పథకాలు మరియు ప్రయోజనాలు:",
        'benefits_prefix': "{title} ముఖ్య ప్రయోజనాలు: {benefits}",
    },
    'bn': {
        'website': "পলিসি কানেক্ট একটি বিনামূল্যের সরকারি প্রকল্প অনুসন্ধান পোর্টাল। এখানে আপনি ৯টি ক্ষেত্রে কেন্দ্রীয় ও রাজ্য প্রকল্প খুঁজতে পারবেন এবং সরাসরি অফিসিয়াল .gov.in পোর্টালে আবেদন করতে পারবেন।",
        'login': "উপরে ডানদিকে 'Sign In'-এ ক্লিক করে মোবাইল, ইউজারনেম বা ইমেল দিয়ে লগইন/রেজিস্টার করুন এবং ড্যাশবোর্ডে প্রকল্প সেভ করুন।",
        'language': "উপরে ডানদিকের ভাষা (Language) বাটন থেকে বাংলা সহ ১০টি ভারতীয় ভাষায় পোর্টাল ব্যবহার করতে পারবেন।",
        'contact': "সহায়তার জন্য policyconnect.support@gmail.com-এ ইমেল করুন অথবা +91 98765 43210 নম্বরে যোগাযোগ করুন।",
        'free_official': "পলিসি কানেক্ট ১০০% বিনামূল্যে এবং এটি আপনাকে সরাসরি অফিসিয়াল .gov.in সরকারি ওয়েবসাইটে নিয়ে যায়।",
        'ask_profession': "কোনো সমস্যা নেই! আপনার পেশা বা প্রয়োজন বলুন — যেমন কৃষক, ছাত্র, মহিলা, ব্যবসায়ী/দোকানদার, প্রবীণ নাগরিক, স্বাস্থ্য বা বাড়ি — আমি উপযুক্ত সব প্রকল্পের সুবিধা জানাব।",
        'prof_header': "আপনার পেশা/শ্রেণির জন্য উপযুক্ত সরকারি প্রকল্প ও সুবিধা:",
        'benefits_prefix': "{title}-এর মূল সুবিধা: {benefits}",
    },
    'gu': {
        'website': "પોલિસી કનેક્ટ એક મફત સરકારી યોજના શોધ પોર્ટલ છે. અહીં તમે 9 ક્ષેત્રોમાં કેન્દ્ર અને રાજ્યની યોજનાઓ શોધી શકો છો અને સીધા સત્તાવાર .gov.in પોર્ટલ પર અરજી કરી શકો છો.",
        'login': "ઉપર જમણી બાજુ 'Sign In' પર ક્લિક કરીને મોબાઇલ, યુઝરનેમ અથવા ઈમેલથી લોગિન/રજિસ્ટર કરો અને ડેશબોર્ડમાં યોજનાઓ સેવ કરો.",
        'language': "ઉપર જમણી બાજુના Language બટનથી તમે ગુજરાતી સહિત 10 ભારતીય ભાષાઓમાં પોર્ટલ વાપરી શકો છો.",
        'contact': "મદદ માટે policyconnect.support@gmail.com પર ઈમેલ કરો અથવા +91 98765 43210 પર સંપર્ક કરો.",
        'free_official': "પોલિસી કનેક્ટ 100% મફત છે અને તમને સીધા સત્તાવાર .gov.in સરકારી પોર્ટલ પર લઈ જાય છે.",
        'ask_profession': "કોઈ વાંધો નહીં! ફક્ત તમારો વ્યવસાય કે જરૂરિયાત જણાવો — જેમ કે ખેડૂત, વિદ્યાર્થી, મહિલા, વેપારી/દુકાનદાર, વરિષ્ઠ નાગરિક, આરોગ્ય કે ઘર — હું તમને બધી યોગ્ય યોજનાઓના લાભ જણાવીશ.",
        'prof_header': "તમારા વ્યવસાય/વર્ગ માટે યોગ્ય સરકારી યોજનાઓ અને લાભો:",
        'benefits_prefix': "{title} ના મુખ્ય લાભો: {benefits}",
    },
    'kn': {
        'website': "ಪಾಲಿಸಿ ಕನೆಕ್ಟ್ ಒಂದು ಉಚಿತ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳ ಪೋರ್ಟಲ್ ಆಗಿದೆ. ಇಲ್ಲಿ ನೀವು 9 ವಲಯಗಳಲ್ಲಿ ಕೇಂದ್ರ ಮತ್ತು ರಾಜ್ಯ ಯೋಜನೆಗಳನ್ನು ಹುಡುಕಬಹುದು ಮತ್ತು ಅಧಿಕೃತ .gov.in ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ಅರ್ಜಿ ಸಲ್ಲಿಸಬಹುದು.",
        'login': "ಮೇಲಿನ ಬಲಭಾಗದಲ್ಲಿ 'Sign In' ಕ್ಲಿಕ್ ಮಾಡಿ ಮೊಬೈಲ್, ಯೂಸರ್‌ನೇಮ್ ಅಥವಾ ಇಮೇಲ್ ಮೂಲಕ ಲಾಗಿನ್/ರಿಜಿಸ್ಟರ್ ಆಗಿ ಯೋಜನೆಗಳನ್ನು ಸೇವ್ ಮಾಡಬಹುದು.",
        'language': "ಮೇಲಿನ ಬಲಭಾಗದ Language ಬಟನ್ ಮೂಲಕ ಕನ್ನಡ ಸೇರಿದಂತೆ 10 ಭಾರತೀಯ ಭಾಷೆಗಳಲ್ಲಿ ಪೋರ್ಟಲ್ ಬಳಸಬಹುದು.",
        'contact': "ಸಹಾಯಕ್ಕಾಗಿ policyconnect.support@gmail.com ಗೆ ಇಮೇಲ್ ಮಾಡಿ ಅಥವಾ +91 98765 43210 ಗೆ ಕರೆ ಮಾಡಿ.",
        'free_official': "ಪಾಲಿಸಿ ಕನೆಕ್ಟ್ 100% ಉಚಿತವಾಗಿದೆ ಮತ್ತು ನಿಮ್ಮನ್ನು ನೇರವಾಗಿ ಅಧಿಕೃತ .gov.in ಸರ್ಕಾರಿ ವೆಬ್‌ಸೈಟ್‌ಗಳಿಗೆ ಕರೆದೊಯ್ಯುತ್ತದೆ.",
        'ask_profession': "ತೊಂದರೆ ಇಲ್ಲ! ನಿಮ್ಮ ವೃತ್ತಿ ಅಥವಾ ಅಗತ್ಯವನ್ನು ಹೇಳಿ — ರೈತ, ವಿದ್ಯಾರ್ಥಿ, ಮಹಿಳೆ, ವ್ಯಾಪಾರಿ, ಹಿರಿಯ ನಾಗರಿಕ, ಆರೋಗ್ಯ ಅಥವಾ ಮನೆ — ಸೂಕ್ತವಾದ ಯೋಜನೆಗಳು ಮತ್ತು ಪ್ರಯೋಜನಗಳನ್ನು ತಿಳಿಸುತ್ತೇನೆ.",
        'prof_header': "ನಿಮ್ಮ ವೃತ್ತಿ/ವರ್ಗಕ್ಕೆ ಸೂಕ್ತವಾದ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು ಮತ್ತು ಪ್ರಯೋಜನಗಳು:",
        'benefits_prefix': "{title} ಪ್ರಮುಖ ಪ್ರಯೋಜನಗಳು: {benefits}",
    },
    'ml': {
        'website': "പോളിസി കണക്ട് ഒരു സൗജന്യ സർക്കാർ പദ്ധതി പോർട്ടലാണ്. ഇവിടെ 9 മേഖലകളിലായി കേന്ദ്ര-സംസ്ഥാന പദ്ധതികൾ തിരയാനും ഔദ്യോഗിക .gov.in പോർട്ടലിൽ അപേക്ഷിക്കാനും സാധിക്കും.",
        'login': "മുകളിൽ വലതുവശത്തുള്ള 'Sign In' വഴി മൊബൈൽ, യൂസർനെയിം അല്ലെങ്കിൽ ഇമെയിൽ ഉപയോഗിച്ച് ലോഗിൻ ചെയ്ത് പദ്ധതികൾ സേവ് ചെയ്യാം.",
        'language': "മുകളിലുള്ള Language ബട്ടൺ വഴി മലയാളം ഉൾപ്പെടെ 10 ഇന്ത്യൻ ഭാഷകളിൽ പോർട്ടൽ ഉപയോഗിക്കാം.",
        'contact': "സഹായത്തിനായി policyconnect.support@gmail.com എന്ന ഇമെയിലിലോ +91 98765 43210 എന്ന നമ്പറിലോ ബന്ധപ്പെടുക.",
        'free_official': "പോളിസി കണക്ട് 100% സൗജന്യമാണ്, ഇത് നിങ്ങളെ നേരിട്ട് ഔദ്യോഗിക .gov.in വെബ്സൈറ്റുകളിലേക്ക് നയിക്കുന്നു.",
        'ask_profession': "കുഴപ്പമില്ല! നിങ്ങളുടെ തൊഴിലോ ആവശ്യമോ പറയൂ — കർഷകൻ, വിദ്യാർത്ഥി, സ്ത്രീ, വ്യാപാരി, മുതിർന്ന പൗരൻ, ആരോഗ്യം അല്ലെങ്കിൽ വീട് — അനുയോജ്യമായ പദ്ധതികളും ആനുകൂല്യങ്ങളും ഞാൻ പറഞ്ഞുതരാം.",
        'prof_header': "നിങ്ങളുടെ തൊഴിലിന് അനുയോജ്യമായ സർക്കാർ പദ്ധതികളും ആനുകൂല്യങ്ങളും:",
        'benefits_prefix': "{title} പ്രധാന ആനുകൂല്യങ്ങൾ: {benefits}",
    },
    'pa': {
        'website': "ਪਾਲਿਸੀ ਕਨੈਕਟ ਇੱਕ ਮੁਫ਼ਤ ਸਰਕਾਰੀ ਯੋਜਨਾ ਖੋਜ ਪੋਰਟਲ ਹੈ। ਇੱਥੇ ਤੁਸੀਂ 9 ਖੇਤਰਾਂ ਵਿੱਚ ਕੇਂਦਰ ਅਤੇ ਰਾਜ ਸਰਕਾਰ ਦੀਆਂ ਯੋਜਨਾਵਾਂ ਲੱਭ ਕੇ ਸਿੱਧੇ ਅਧਿਕਾਰਤ .gov.in ਪੋਰਟਲ 'ਤੇ ਅਰਜ਼ੀ ਦੇ ਸਕਦੇ ਹੋ।",
        'login': "ਉੱਪਰ ਸੱਜੇ ਪਾਸੇ 'Sign In' 'ਤੇ ਕਲਿੱਕ ਕਰਕੇ ਮੋਬਾਈਲ, ਯੂਜ਼ਰਨੇਮ ਜਾਂ ਈਮੇਲ ਨਾਲ ਲੌਗਇਨ/ਰਜਿਸਟਰ ਕਰੋ ਅਤੇ ਡੈਸ਼ਬੋਰਡ ਵਿੱਚ ਯੋਜਨਾਵਾਂ ਸੇਵ ਕਰੋ।",
        'language': "ਉੱਪਰ ਸੱਜੇ ਪਾਸੇ Language ਬਟਨ ਤੋਂ ਤੁਸੀਂ ਪੰਜਾਬੀ ਸਮੇਤ 10 ਭਾਰਤੀ ਭਾਸ਼ਾਵਾਂ ਵਿੱਚ ਪੋਰਟਲ ਵਰਤ ਸਕਦੇ ਹੋ।",
        'contact': "ਮਦਦ ਲਈ policyconnect.support@gmail.com 'ਤੇ ਈਮੇਲ ਕਰੋ ਜਾਂ +91 98765 43210 'ਤੇ ਸੰਪਰਕ ਕਰੋ।",
        'free_official': "ਪਾਲਿਸੀ ਕਨੈਕਟ 100% ਮੁਫ਼ਤ ਹੈ ਅਤੇ ਤੁਹਾਨੂੰ ਸਿੱਧੇ ਅਧਿਕਾਰਤ .gov.in ਸਰਕਾਰੀ ਪੋਰਟਲਾਂ 'ਤੇ ਲੈ ਜਾਂਦਾ ਹੈ।",
        'ask_profession': "ਕੋਈ ਗੱਲ ਨਹੀਂ! ਬੱਸ ਆਪਣਾ ਕਿੱਤਾ ਜਾਂ ਲੋੜ ਦੱਸੋ — ਜਿਵੇਂ ਕਿਸਾਨ, ਵਿਦਿਆਰਥੀ, ਔਰਤ, ਦੁਕਾਨਦਾਰ/ਕਾਰੋਬਾਰ, ਸੀਨੀਅਰ ਸਿਟੀਜ਼ਨ, ਸਿਹਤ ਜਾਂ ਘਰ — ਮੈਂ ਤੁਹਾਨੂੰ ਸਾਰੀਆਂ ਢੁਕਵੀਆਂ ਯੋਜਨਾਵਾਂ ਦੇ ਲਾਭ ਦੱਸਾਂਗਾ।",
        'prof_header': "ਤੁਹਾਡੇ ਕਿੱਤੇ/ਵਰਗ ਲਈ ਢੁਕਵੀਆਂ ਸਰਕਾਰੀ ਯੋਜਨਾਵਾਂ ਅਤੇ ਲਾਭ:",
        'benefits_prefix': "{title} ਦੇ ਮੁੱਖ ਲਾਭ: {benefits}",
    },
}


# --- Section: Keyword Synonyms & Stop Words for Scheme Card Matching ---
STOP_WORDS = {
    'what', 'is', 'are', 'the', 'for', 'how', 'to', 'apply', 'in', 'of', 'and',
    'about', 'tell', 'me', 'scheme', 'schemes', 'yojana', 'kya', 'hai', 'ke',
    'liye', 'ka', 'ki', 'ko', 'kaise', 'chahiye', 'documents', 'document',
    'eligibility', 'eligible', 'benefits', 'benefit', 'official', 'website', 'link',
    'isme', 'is', 'me', 'hme', 'hume', 'mujhe', 'milega', 'milta', 'milti',
    'kitna', 'kitne', 'btao', 'batao', 'iska', 'iski', 'iske', 'usme', 'labh', 'fayda',
    'please', 'plz', 'can', 'you', 'give', 'show', 'list', 'all', 'koi', 'ek', 'se',
    'par', 'pe', 'kar', 'kare', 'karen', 'hoti', 'hota', 'hote', 'wala', 'wali',
    'pm', 'pradhan', 'mantri', 'mukhyamantri',
}

SYNONYMS = {
    # Agriculture & Farmers
    'kisan': 'farmer',
    'kisani': 'farmer',
    'kheti': 'farmer',
    'krishi': 'agriculture',
    'fasal': 'pmfby',
    'crop': 'pmfby',
    'sinchai': 'agriculture',
    'tractor': 'agriculture',
    'beej': 'agriculture',
    'khad': 'agriculture',
    # Women & Child
    'mahila': 'woman',
    'women': 'woman',
    'ladies': 'woman',
    'housewife': 'woman',
    'widow': 'woman',
    'vidhwa': 'woman',
    'ladki': 'woman',
    'beti': 'woman',
    'behna': 'ladli',
    'behen': 'ladli',
    'laxmi': 'ladli',
    'shadi': 'woman',
    'pregnancy': 'woman',
    'matritva': 'woman',
    # Students & Education / Skills
    'padhai': 'student',
    'padhna': 'student',
    'students': 'student',
    'college': 'student',
    'school': 'student',
    'vidyarthi': 'student',
    'yuva': 'student',
    'scholarship': 'scholarship',
    'chhatravritti': 'scholarship',
    'wazir': 'scholarship',
    'skill': 'kaushal',
    'training': 'kaushal',
    'naukri': 'kaushal',
    'job': 'kaushal',
    'rozgar': 'entrepreneur',
    'berozgar': 'kaushal',
    # Business, Loans & Street Vendors
    'loan': 'mudra',
    'karz': 'mudra',
    'rin': 'mudra',
    'business': 'entrepreneur',
    'vyapar': 'entrepreneur',
    'vyapari': 'entrepreneur',
    'dukandar': 'entrepreneur',
    'shopkeeper': 'entrepreneur',
    'vendor': 'entrepreneur',
    'thela': 'svanidhi',
    'rehri': 'svanidhi',
    'startup': 'entrepreneur',
    'msme': 'entrepreneur',
    'udyam': 'entrepreneur',
    # Health & Insurance
    'hospital': 'ayushman',
    'ilaj': 'health',
    'bimari': 'health',
    'dawai': 'janaushadhi',
    'dawa': 'janaushadhi',
    'medicine': 'janaushadhi',
    'medical': 'health',
    'swasthya': 'health',
    'bima': 'insurance',
    'card': 'ayushman',
    # Senior Citizens & Pension
    'senior': 'senior citizen',
    'budha': 'senior citizen',
    'buzurg': 'senior citizen',
    'vridha': 'senior citizen',
    'old': 'senior citizen',
    'pension': 'senior citizen',
    'pention': 'senior citizen',
    # Housing, Energy & Welfare
    'ghar': 'awas',
    'makan': 'awas',
    'house': 'awas',
    'home': 'awas',
    'solar': 'surya',
    'bijli': 'surya',
    'electricity': 'surya',
    'rooftop': 'surya',
    # Transport, Defence, Passport & Governance
    'driver': 'transport',
    'gadi': 'transport',
    'bike': 'e-drive',
    'scooter': 'e-drive',
    'ev': 'e-drive',
    'electric': 'e-drive',
    'licence': 'parivahan',
    'license': 'parivahan',
    'dl': 'parivahan',
    'videsh': 'passport',
    'travel': 'passport',
    'visa': 'passport',
    'army': 'defence',
    'fauji': 'defence',
    'sainik': 'defence',
    'veteran': 'defence',
    'ex-serviceman': 'defence',
    'agniveer': 'defence',
    'certificate': 'edistrict',
    'jati': 'edistrict',
    'caste': 'edistrict',
    'niwas': 'edistrict',
    'domicile': 'edistrict',
    'aay': 'edistrict',
    'samagra': 'edistrict',
    # Hindi script keywords
    'पीएम-किसान': 'pm-kisan',
    'किसान': 'farmer',
    'लाड़ली': 'ladli',
    'आयुष्मान': 'ayushman',
    'छात्रवृत्ति': 'scholarship',
    'व्यापारी': 'entrepreneur',
    'दुकानदार': 'entrepreneur',
    'महिला': 'woman',
    'छात्र': 'student',
    'वरिष्ठ': 'senior citizen',
    'पेंशन': 'senior citizen',
    'आवास': 'awas',
    'सोलर': 'surya',
    'पात्रता': 'eligibility',
    'दस्तावेज़': 'documents',
    'लाभ': 'benefits',
}

PROFESSION_GROUP_HINTS = {
    'farmer': 'Farmer',
    'agriculture': 'Farmer',
    'pmfby': 'Farmer',
    'student': 'Student',
    'scholarship': 'Student',
    'kaushal': 'Student',
    'woman': 'Woman',
    'ladli': 'Woman',
    'entrepreneur': 'Entrepreneur',
    'mudra': 'Entrepreneur',
    'svanidhi': 'Entrepreneur',
    'senior': 'Senior Citizen',
}

# --- Section: Citizen FAQ Knowledge Base (Practical Portal & Gov Process Doubts) ---
CITIZEN_FAQS = [
    (
        ['ekyc', 'e-kyc', 'kyc', 'otp', 'biometric'],
        "e-KYC (Electronic Know Your Customer) verifies your identity using your Aadhaar number and registered mobile OTP (or fingerprint at a CSC centre). Make sure your mobile number is linked with Aadhaar before applying on PM-KISAN, Ladli Behna, or NSP."
    ),
    (
        ['dbt', 'npci', 'seeding', 'bank link', 'account link', 'kist', 'installment', 'paisa nahi aaya'],
        "For Direct Benefit Transfer (DBT), your bank account must be Aadhaar-seeded (NPCI mapped). Visit your bank branch with Aadhaar & passbook to enable NPCI DBT seeding, and check payment status on pfms.nic.in or the official scheme portal."
    ),
    (
        ['samagra', 'samagra id', 'mp portal'],
        "Samagra ID (8-digit Family ID / 9-digit Member ID) is mandatory for Madhya Pradesh state schemes like Ladli Behna Yojana and MP e-District certificates. You can check or register it on samagra.gov.in."
    ),
    (
        ['digilocker', 'digital document'],
        "DigiLocker (digilocker.gov.in) lets you store verified digital copies of Aadhaar, PAN, Driving Licence, Marks Sheets, and Caste/Income certificates, which are accepted across all Central & State portals."
    ),
    (
        ['csc', 'kiosk', 'mp online', 'mponline', 'offline', 'center'],
        "If you cannot apply online yourself, visit your nearest Common Service Centre (CSC), Jan Seva Kendra, or MPOnline kiosk with your Aadhaar Card, Bank Passbook, and Income/Domicile certificates."
    ),
]


# --- Section: Website Knowledge Base & Live Scheme Context Builder ---
def build_portal_knowledge_context():
    """
    Build a comprehensive knowledge-base prompt containing Policy Connect's
    website structure, features, categories, and all live database schemes.
    """
    site = SiteSettings.get_solo()
    categories = Category.objects.all().order_by('id')
    schemes = Scheme.objects.select_related('category').filter(is_published=True).order_by('category_id', 'id')

    cat_lines = [
        f"- {c.name} (slug: {c.slug}, indexed schemes: {c.total_count})"
        for c in categories
    ]

    scheme_blocks = []
    for s in schemes:
        steps = s.apply_procedure.replace('\n', ' | ')
        update_info = f" | Latest Update: {s.update_note}" if s.is_new_update and s.update_note else ""
        scheme_blocks.append(
            f"[ID:{s.id}] {s.title}\n"
            f"  Category: {s.category.name} | Ministry: {s.ministry} | Level: {s.get_level_display()}\n"
            f"  Target Group: {s.get_target_group_display()} | Max Annual Income: Rs. {s.max_income:,}\n"
            f"  Benefits: {s.benefits}\n"
            f"  Eligibility: {s.eligibility}\n"
            f"  Required Documents: {s.documents}\n"
            f"  How to Apply: {steps}\n"
            f"  Official Portal: {s.official_url}{update_info}"
        )

    return (
        f"WEBSITE OVERVIEW ({site.site_name} — {site.site_tagline}):\n"
        f"{site.about_paragraph_1}\n"
        f"{site.about_paragraph_2}\n"
        f"{site.about_paragraph_3}\n\n"
        "PORTAL FEATURES & USER GUIDE:\n"
        "- Home Page (/): Hero banner slider, Top National Policies carousel, Popular Schemes carousel, 9 Ministry Sectors, Scheme Explorer with filters (Search, Target Group, Govt Level, Max Annual Income, Latest Updates only), Live Policy Alerts modal, and Email Alert Subscription.\n"
        "- Sector Pages (/category/<slug>/): Displays all verified schemes in a sector with in-sector search and direct official .gov.in portal links.\n"
        "- Scheme Detail Page (/scheme/<id>/): Shows full Benefits, Eligibility Criteria, Annual Income Ceiling, Required Documents, Step-by-Step Application Procedure, Bookmark/Save Policy button, and Official Portal link.\n"
        "- Citizen Account & Dashboard (/login/, /register/, /user-dashboard/): Citizens can sign in via Mobile, Username, or Email + Password/PIN. In User Dashboard they can update their profile (citizen group, state, district, annual income), view personalized recommended schemes, manage saved/bookmarked policies with personal notes, and check notification history.\n"
        "- Multi-Language & Accessibility: Supports 10 Indian languages (English, Hindi, Marathi, Tamil, Telugu, Bengali, Gujarati, Kannada, Malayalam, Punjabi) via the top-right Language selector, plus font size (A-/A/A+) and High Contrast controls.\n"
        "- Support Contact: Email policyconnect.support@gmail.com | Location: Bhopal, Madhya Pradesh, India.\n\n"
        "MINISTRY SECTORS (9 CATEGORIES):\n"
        + "\n".join(cat_lines)
        + "\n\nVERIFIED GOVERNMENT SCHEMES IN DATABASE:\n"
        + "\n\n".join(scheme_blocks)
    )


# --- Section: Relevant Scheme Matcher (for UI Quick Links) ---
def find_relevant_schemes(query, lang, limit=3):
    """Find up to `limit` matching Scheme objects for displaying clickable portal cards."""
    low = query.lower()
    low = low.replace('pm kisan', 'pm-kisan').replace('ladli behna', 'ladli').replace('ayushman bharat', 'ayushman')
    tokens = []
    for raw in re.findall(r'[\w\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F-]+', low):
        word = SYNONYMS.get(raw, raw)
        if len(word) >= 2 and word not in STOP_WORDS:
            tokens.append(word)

    if not tokens:
        return []

    qs = Scheme.objects.select_related('category').filter(is_published=True)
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
            mapped_group = PROFESSION_GROUP_HINTS.get(t)
            if t in s.title.lower() or t in loc_s.title.lower():
                score += 4
            elif mapped_group and s.target_group == mapped_group:
                score += 4
            elif t in s.target_group.lower() or t in s.category.name.lower():
                score += 3
            elif t in haystack:
                score += 1
        if score > 0:
            scored.append((score, s))

    scored.sort(key=lambda x: (-x[0], not x[1].is_new_update, x[1].id))
    return [item[1] for item in scored[:limit]]


# --- Section: LLM System Prompt, Usage Logging & Multi-Provider Clients ---
def _log_ai_usage(provider, model_name, status, latency_ms, query_preview, error_message=''):
    """Persist an AIUsageLog entry safely without interrupting user responses."""
    try:
        AIUsageLog.objects.create(
            provider=provider,
            model_name=model_name[:80],
            status=status,
            latency_ms=max(0, int(latency_ms)),
            error_message=(error_message or '')[:300],
            query_preview=(query_preview or '')[:200],
        )
    except Exception:
        pass


def _build_system_prompt(lang, mode, rag_chunks):
    """Build a RAG-grounded, mode-adaptive, safety-hardened system prompt for Gemini/OpenAI."""
    lang_name = LANG_NAME_MAP.get(lang, 'English')
    if mode == 'simple':
        style_rule = (
            "RESPONSE STYLE — SIMPLE MODE:\n"
            "- Use very easy everyday language (simple Hindi, Hinglish, or regional language as requested).\n"
            "- Keep sentences short and clear. Avoid legal/bureaucratic jargon.\n"
            "- Explain difficult terms with simple everyday examples and numbered steps."
        )
    elif mode == 'technical':
        style_rule = (
            "RESPONSE STYLE — TECHNICAL / POLICY-DEPTH MODE:\n"
            "- Provide structured, policy-accurate, and comprehensive technical details.\n"
            "- Include statutory/eligibility criteria, income ceilings, documentation, exclusions, and official references."
        )
    else:
        style_rule = (
            "RESPONSE STYLE — DETAILED MODE:\n"
            "- Provide thorough, well-structured explanations covering eligibility, benefits, required documents, and step-by-step application procedures.\n"
            "- Include official .gov.in portal links and verification context."
        )

    rag_block = ""
    if rag_chunks:
        parts = []
        for idx, ch in enumerate(rag_chunks, start=1):
            url_note = f" | Official URL: {ch['official_url']}" if ch.get('official_url') else ""
            date_note = f" | Verified: {ch['verified_date']}" if ch.get('verified_date') else ""
            parts.append(f"[Source {idx}: {ch['title']} ({ch['source_doc']}){url_note}{date_note}]\n{ch['text']}")
        rag_block = "RETRIEVED VERIFIED KNOWLEDGE BASE CONTEXT (RAG):\n" + "\n\n".join(parts) + "\n\n"

    knowledge_context = build_portal_knowledge_context()

    return (
        "You are 'HelpAI' (Policy Connect Sahayak), an intelligent, multilingual Indian Government Scheme & Citizen Assistance AI on Policy Connect.\n"
        "You can answer:\n"
        "1. Government scheme questions (Central & State MP: benefits, eligibility, documents, application steps, official URLs).\n"
        "2. General knowledge, education, agriculture, healthcare, technology, and website navigation questions.\n"
        "3. Everyday greetings and multi-turn follow-up conversations.\n\n"
        f"{style_rule}\n\n"
        "STRICT SAFETY & ACCURACY RULES:\n"
        f"- Reply in {lang_name}.\n"
        "- Never invent government schemes, fake eligibility rules, or fake .gov.in URLs.\n"
        "- Never guarantee official eligibility; frame eligibility checks as informational guidance.\n"
        "- Never ask the user for passwords, OTPs, bank PINs, or Aadhaar numbers.\n"
        "- If verified data for a specific scheme detail is unavailable, honestly say so and refer to official portals (myscheme.gov.in).\n"
        "- If the user asks broadly (e.g., 'I need financial assistance'), ask a polite clarifying question about their category/need (agriculture, education, business, health, housing).\n\n"
        + rag_block
        + knowledge_context
    )


def ask_gemini_api(user_message, lang='en', history=None, mode='simple', rag_chunks=None):
    """Call Google Gemini generateContent API with RAG context and conversation history."""
    cfg = _get_llm_config()
    api_key = cfg['gemini_key']
    model = cfg['gemini_model']
    if not api_key:
        return None, None

    t0 = time.monotonic()
    system_prompt = _build_system_prompt(lang, mode, rag_chunks or [])

    contents = []
    if isinstance(history, list):
        for item in history[-8:]:
            role = item.get('role')
            content = (item.get('content') or '').strip()
            if role in ('user', 'assistant') and content:
                contents.append({
                    'role': 'model' if role == 'assistant' else 'user',
                    'parts': [{'text': content}],
                })
    contents.append({'role': 'user', 'parts': [{'text': user_message}]})

    payload = json.dumps({
        'system_instruction': {'parts': [{'text': system_prompt}]},
        'contents': contents,
        'generationConfig': {'temperature': 0.4, 'maxOutputTokens': 600},
    }).encode('utf-8')

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    req = urllib.request.Request(url, data=payload, headers={'Content-Type': 'application/json'}, method='POST')

    try:
        with urllib.request.urlopen(req, timeout=18) as resp:
            body = json.loads(resp.read().decode('utf-8'))
            candidates = body.get('candidates') or []
            if candidates:
                parts = (candidates[0].get('content') or {}).get('parts') or []
                text = "".join(p.get('text', '') for p in parts).strip()
                if text:
                    _log_ai_usage('gemini', model, 'success', (time.monotonic() - t0) * 1000, user_message)
                    return text, 'gemini'
    except urllib.error.HTTPError as e:
        status = 'rate_limited' if e.code == 429 else ('invalid_key' if e.code in (401, 403) else 'error')
        _log_ai_usage('gemini', model, status, (time.monotonic() - t0) * 1000, user_message, str(e))
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as e:
        _log_ai_usage('gemini', model, 'error', (time.monotonic() - t0) * 1000, user_message, str(e))

    return None, None


def ask_chatgpt_api(user_message, lang='en', history=None, mode='simple', rag_chunks=None):
    """Call OpenAI Chat Completions API with RAG context and conversation history."""
    api_key, model = _get_openai_config()
    if not api_key:
        return None, None

    t0 = time.monotonic()
    system_prompt = _build_system_prompt(lang, mode, rag_chunks or [])

    messages = [{'role': 'system', 'content': system_prompt}]
    if isinstance(history, list):
        for item in history[-8:]:
            role = item.get('role')
            content = (item.get('content') or '').strip()
            if role in ('user', 'assistant') and content:
                messages.append({'role': role, 'content': content})
    messages.append({'role': 'user', 'content': user_message})

    payload = json.dumps({
        'model': model,
        'messages': messages,
        'temperature': 0.4,
        'max_tokens': 550,
    }).encode('utf-8')

    req = urllib.request.Request(
        'https://api.openai.com/v1/chat/completions',
        data=payload,
        headers={
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {api_key}',
        },
        method='POST',
    )

    try:
        with urllib.request.urlopen(req, timeout=18) as resp:
            body = json.loads(resp.read().decode('utf-8'))
            choices = body.get('choices') or []
            if choices:
                content = (choices[0].get('message') or {}).get('content', '').strip()
                if content:
                    _log_ai_usage('openai', model, 'success', (time.monotonic() - t0) * 1000, user_message)
                    return content, 'openai'
    except urllib.error.HTTPError as e:
        status = 'rate_limited' if e.code == 429 else ('invalid_key' if e.code in (401, 403) else 'error')
        _log_ai_usage('openai', model, status, (time.monotonic() - t0) * 1000, user_message, str(e))
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as e:
        _log_ai_usage('openai', model, 'error', (time.monotonic() - t0) * 1000, user_message, str(e))

    return None, None


def ask_configured_llm(user_message, lang='en', history=None, mode='simple', rag_chunks=None):
    """Route to Gemini or OpenAI according to AI_PROVIDER setting, with automatic failover."""
    cfg = _get_llm_config()
    provider = cfg['provider']
    order = ['openai', 'gemini'] if provider == 'openai' else ['gemini', 'openai']

    for p in order:
        if p == 'gemini' and cfg['gemini_key']:
            reply, src = ask_gemini_api(user_message, lang=lang, history=history, mode=mode, rag_chunks=rag_chunks)
            if reply:
                return reply, src
        elif p == 'openai' and cfg['openai_key']:
            reply, src = ask_chatgpt_api(user_message, lang=lang, history=history, mode=mode, rag_chunks=rag_chunks)
            if reply:
                return reply, src
    return None, None


# --- Section: Local Fallback Assistant (When OpenAI API Key Is Not Set) ---
def _extract_income_inr(text):
    """Parse an annual income amount from queries like '2 lakh', '1.5 lac', or '300000'."""
    m = re.search(r'(\d+(?:\.\d+)?)\s*(lakh|lac|lakhs|lacs)\b', text)
    if m:
        return int(float(m.group(1)) * 100000)
    m2 = re.search(r'\b(\d{5,7})\b', text.replace(',', ''))
    if m2:
        return int(m2.group(1))
    return None


def fallback_assistant_reply(user_message, matched_schemes, lang='en', mode='simple', rag_chunks=None):
    """Provide a deterministic RAG-grounded reply if external LLM APIs are unavailable.
    Returns (reply_text, is_unanswered_bool).
    """
    ui_lang = lang if lang in BASIC_QA_STRINGS else ('hi' if lang in ('hinglish', 'bundeli') else 'en')
    bot_str = get_chatbot_strings(ui_lang)
    qa = BASIC_QA_STRINGS.get(ui_lang, BASIC_QA_STRINGS['en'])
    low = user_message.lower().strip()

    greetings = {'hi', 'hello', 'hey', 'namaste', 'hii', 'help', 'नमस्ते', 'नमस्कार', 'வணக்கம்', 'నమస్తే', 'নমস্কার', 'નમસ્તે', 'ನಮಸ್ತೆ', 'നമസ്തേ', 'ਨਮਸਤੇ'}
    if low in greetings or low.startswith('hi ') or low.startswith('hello '):
        return bot_str['greeting'], False

    # Broad financial assistance / guidance prompt -> ask clarifying category question
    if any(k in low for k in ['financial assistance', 'need money', 'paise chahiye', 'madad chahiye', 'arthik sahayata']) and not matched_schemes:
        if lang in ('hi', 'hinglish', 'bundeli'):
            return "Bilkul! Aapko kis kaam ke liye madad chahiye — kheti (agriculture), padhai (education), business/dukaan, swasthya (health), ya ghar (housing)? Batayein taki main sahi sarkari yojana bata sakun.", False
        return "Certainly! Are you looking for financial assistance for agriculture, education, business, healthcare, or housing? Tell me your category and I will suggest matching verified schemes.", False

    if any(k in low for k in ['free', 'paisa lagta', 'charge', 'official', 'fake', 'real', 'सही', 'मुफ्त', 'निःशुल्क']) and not matched_schemes:
        return qa['free_official'], False

    if any(k in low for k in ['how to use', 'website', 'portal', 'kaise use', 'kya hai ye', 'about policy connect', 'वेबसाइट', 'पोर्टल']) and not matched_schemes:
        return qa['website'], False

    if any(k in low for k in ['login', 'sign in', 'register', 'account', 'dashboard', 'save', 'bookmark', 'लॉगिन', 'खाता']):
        return qa['login'], False

    if any(k in low for k in ['language', 'hindi', 'bhasha', 'marathi', 'tamil', 'telugu', 'bengali', 'gujarati', 'kannada', 'malayalam', 'punjabi', 'भाषा']):
        return qa['language'], False

    if any(k in low for k in ['contact', 'support', 'email', 'helpline', 'संपर्क', 'ईमेल']):
        return qa['contact'], False

    # Check practical citizen FAQs (e-KYC, DBT/NPCI, Samagra ID, DigiLocker, CSC/MPOnline)
    for faq_keys, faq_answer in CITIZEN_FAQS:
        if any(k in low for k in faq_keys):
            return faq_answer, False

    # Live updates / alerts query
    if any(k in low for k in ['latest update', 'new update', 'nayi yojana', 'latest scheme', 'alert', 'news', 'ताज़ा', 'अपडेट']):
        updates = Scheme.objects.filter(is_published=True, is_new_update=True).order_by('-updated_at')[:5]
        if updates:
            lines = [f"• {localize_scheme(s, ui_lang).title}: {localize_scheme(s, ui_lang).update_note or localize_scheme(s, ui_lang).benefits}" for s in updates]
            return "Latest Policy Updates:\n" + "\n".join(lines), False

    # Sector / Category count & directory query
    if any(k in low for k in ['kitni scheme', 'how many scheme', 'all sector', 'all categor', 'kitne sector', 'list all', 'sabhi yojana']):
        cats = Category.objects.all().order_by('id')
        total_db = Scheme.objects.filter(is_published=True).count()
        cat_names = ", ".join(c.name for c in cats)
        return f"Policy Connect currently indexes {total_db} verified schemes across {cats.count()} sectors: {cat_names}. Ask about any sector or your profession (Farmer, Student, Woman, Business, Senior Citizen)!", False

    # Income-based eligibility search (e.g., "income 2 lakh", "meri aay 1.5 lakh")
    parsed_income = _extract_income_inr(low)
    if parsed_income is not None and any(k in low for k in ['income', 'aay', 'salary', 'kamai', 'lakh', 'lac', 'rupay', 'rs']):
        elig = Scheme.objects.filter(is_published=True, max_income__gte=parsed_income).order_by('-is_new_update', 'id')[:5]
        if elig:
            lines = [f"• {localize_scheme(s, ui_lang).title} ({localize_scheme(s, ui_lang).level_display}) — Max Income: Rs. {s.max_income:,}/yr" for s in elig]
            return f"Schemes eligible for annual income Rs. {parsed_income:,} (informational guidance — verify on official portal):\n" + "\n".join(lines), False

    # State (MP) vs Central level query when no specific scheme matched
    if not matched_schemes:
        if any(k in low for k in ['mp ', 'madhya pradesh', 'state scheme', 'rajya', 'मध्य प्रदेश']):
            mp_schemes = Scheme.objects.filter(is_published=True).exclude(level='Central')[:5]
            if mp_schemes:
                lines = [f"• {localize_scheme(s, ui_lang).title}: {localize_scheme(s, ui_lang).benefits}" for s in mp_schemes]
                return "Madhya Pradesh (State) Government Schemes:\n" + "\n".join(lines), False
        if any(k in low for k in ['central', 'kendra', 'bharat sarkar', 'india scheme']):
            c_schemes = Scheme.objects.filter(is_published=True, level='Central')[:5]
            if c_schemes:
                lines = [f"• {localize_scheme(s, ui_lang).title}: {localize_scheme(s, ui_lang).benefits}" for s in c_schemes]
                return "Central Government Schemes:\n" + "\n".join(lines), False
        if any(k in low for k in ['pesh', 'profession', 'kaam', 'job', 'naukri', 'nahi janta', 'nahi pata', 'suggest', 'recommend', 'kon si', 'kaun si', 'kya labh', 'mere liye', 'पेशा', 'योजना']):
            return qa['ask_profession'], False

        # Check RAG chunks (uploaded PDFs, SchemeKnowledge like Sukanya/Ujjwala, or Admin FAQs)
        if rag_chunks:
            top_rag = rag_chunks[0]
            if top_rag.get('score', 0) >= 0.05:
                snippet = top_rag['text'][:420].strip()
                url_part = f"\nOfficial Portal: {top_rag['official_url']}" if top_rag.get('official_url') else ""
                return f"[{top_rag['title']}]\n{snippet}...{url_part}", False

        popular = Scheme.objects.filter(is_published=True, is_new_update=True)[:3]
        if popular:
            names = ", ".join(localize_scheme(s, ui_lang).title for s in popular)
            return f"{bot_str['not_found']}\n\nPopular schemes you can ask about: {names}.", True
        return bot_str['not_found'], True

    # If user is asking broadly about schemes for their profession/group, summarize all matched schemes with benefits
    profession_query = any(
        PROFESSION_GROUP_HINTS.get(SYNONYMS.get(w, w))
        for w in re.findall(r'[\w\u0900-\u097F]+', low)
    )
    if profession_query and len(matched_schemes) > 1 and not any(
        k in low for k in ['doc', 'paper', 'kagaz', 'apply', 'procedure', 'step', 'eligib', 'criteria']
    ):
        lines = []
        for s in matched_schemes:
            ls = localize_scheme(s, ui_lang)
            lines.append(f"• {ls.title} ({ls.level_display}): {ls.benefits}")
        return qa['prof_header'] + "\n" + "\n".join(lines), False

    top = localize_scheme(matched_schemes[0], ui_lang)
    if mode in ('detailed', 'technical') or any(k in low for k in ['full detail', 'sab kuch', 'all detail', 'complete info', 'poori jankari']):
        steps = top.apply_procedure.replace('\n', ' | ')
        return (
            f"{top.title} ({top.level_display})\n"
            f"• Benefits: {top.benefits}\n"
            f"• Eligibility (Informational): {top.eligibility} (Max Income: Rs. {top.max_income:,}/yr)\n"
            f"• Documents: {top.documents}\n"
            f"• How to Apply: {steps}\n"
            f"• Official Portal: {top.official_url}"
        ), False
    if any(k in low for k in ['official', 'website', 'link', 'url', 'portal']) and not any(
        k in low for k in ['doc', 'eligib', 'apply', 'benefit', 'labh']
    ):
        return f"Official website for {top.title}: {top.official_url}", False
    if any(k in low for k in ['doc', 'paper', 'kagaz', 'certificate', 'दस्तावेज़', 'कागदपत्रे', 'ஆவணங்கள்', 'పత్రాలు', 'নথি', 'દસ્તાવેજો', 'ದಾಖಲೆಗಳು', 'രേഖകൾ', 'ਦਸਤਾਵੇਜ਼']):
        return bot_str['docs_reply'].format(title=top.title, documents=top.documents), False
    if any(k in low for k in ['eligib', 'criteria', 'income', 'age', 'who', 'patra', 'kaun', 'पात्रता', 'योग्य', 'தகுதி', 'అర్హత', 'যোগ্যতা', 'પાત્રતા', 'ಅರ್ಹತೆ', 'യോഗ്യത', 'ਯੋਗਤਾ']):
        return bot_str['elig_reply'].format(title=top.title, eligibility=top.eligibility, income=top.max_income), False
    if any(k in low for k in ['apply', 'procedure', 'step', 'kaise', 'register', 'form', 'आवेदन', 'अर्ज', 'விண்ணப்ப', 'దరఖాస్తు', 'আবেদন', 'અરજી', 'ಅರ್ಜಿ', 'അപേക്ഷ', 'ਅਰਜ਼ੀ']):
        steps = top.apply_procedure.replace('\n', ' | ')
        return bot_str['apply_reply'].format(title=top.title, steps=steps), False
    if any(k in low for k in ['labh', 'fayda', 'benefit', 'milega', 'milta', 'paisa', 'rupay', 'लाभ', 'फायदा', 'फायदे', 'நன்மைகள்', 'ప్రయోజనాలు', 'সুবিধা', 'લાભ', 'ಪ್ರಯೋಜನ', 'ആനുകൂല്യങ്ങൾ']):
        return qa['benefits_prefix'].format(title=top.title, benefits=top.benefits), False
    return bot_str['default_reply'].format(
        title=top.title, level=top.level_display, benefits=top.benefits, eligibility=top.eligibility
    ), False


# --- Section: Public Entry Point for Chatbot View ---
def get_assistant_response(user_message, lang='en', history=None, response_mode='auto', chat_lang='auto'):
    """
    Main entry point called by `api_chatbot`.
    Uses RAG retrieval + configured LLM (Gemini / OpenAI) with adaptive modes,
    language auto-detection, and automatic RAG-grounded local fallback.
    """
    t0 = time.monotonic()
    msg = (user_message or '').strip()
    detected_lang = detect_language(msg, fallback_lang=lang) if chat_lang in ('auto', '', None) else chat_lang
    ui_lang = detected_lang if detected_lang in LANG_NAME_MAP else lang
    bot_str = get_chatbot_strings(ui_lang if ui_lang in BASIC_QA_STRINGS else lang)

    if not msg:
        return {
            'reply': bot_str['empty'],
            'schemes': [],
            'sources': [],
            'detected_lang': ui_lang,
            'mode': 'simple',
            'source': 'local',
            'is_unanswered': False,
        }

    effective_mode = resolve_response_mode(msg, requested_mode=response_mode)
    matched = find_relevant_schemes(msg, lang, limit=3)

    # Resolve follow-up questions ("isme kya labh milega", "iska documents?") from recent chat history
    if not matched and isinstance(history, list):
        for item in reversed(history):
            prev_text = (item.get('content') or '').strip()
            if prev_text:
                matched = find_relevant_schemes(prev_text, lang, limit=3)
                if matched:
                    break

    rag_chunks = retrieve_context(msg, top_k=4)
    ai_reply, llm_source = ask_configured_llm(
        msg, lang=ui_lang, history=history, mode=effective_mode, rag_chunks=rag_chunks
    )

    is_unanswered = False
    if ai_reply:
        reply = ai_reply
        source = llm_source
    else:
        reply, is_unanswered = fallback_assistant_reply(
            msg, matched, lang=ui_lang, mode=effective_mode, rag_chunks=rag_chunks
        )
        source = 'rag-fallback'
        _log_ai_usage(
            'local',
            'tfidf-rag',
            'fallback',
            (time.monotonic() - t0) * 1000,
            msg,
            'No external LLM key configured or API unavailable' if not is_unanswered else 'Unanswered query in fallback',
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

    sources = [
        {
            'title': ch['title'],
            'official_url': ch.get('official_url', ''),
            'source_doc': ch.get('source_doc', ''),
            'verified_date': ch.get('verified_date', ''),
        }
        for ch in rag_chunks[:3]
        if ch.get('score', 0) >= 0.1
    ]

    return {
        'reply': reply,
        'schemes': scheme_cards,
        'sources': sources,
        'detected_lang': ui_lang,
        'mode': effective_mode,
        'source': source,
        'is_unanswered': is_unanswered,
    }
