"""
Policy Connect — Dedicated AI Assistant (ChatGPT / OpenAI API)
--------------------------------------------------------------
Trained/grounded on the entire Policy Connect website, portal features,
categories, and live database of Central & State (MP) Government schemes.
"""

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from django.conf import settings
from .models import Category, Scheme, SiteSettings
from .i18n import (
    SUPPORTED_LANGUAGES,
    get_chatbot_strings,
    localize_scheme,
)


def _get_openai_config():
    """Read OPENAI_API_KEY and OPENAI_MODEL from env, settings, or local .env file."""
    api_key = os.environ.get('OPENAI_API_KEY') or getattr(settings, 'OPENAI_API_KEY', '')
    model = os.environ.get('OPENAI_MODEL') or getattr(settings, 'OPENAI_MODEL', 'gpt-4o-mini')

    if not api_key:
        for env_path in (Path(settings.BASE_DIR) / '.env', Path(settings.BASE_DIR).parent / '.env'):
            if env_path.is_file():
                try:
                    for line in env_path.read_text(encoding='utf-8').splitlines():
                        line = line.strip()
                        if not line or line.startswith('#') or '=' not in line:
                            continue
                        k, v = line.split('=', 1)
                        k = k.strip()
                        v = v.strip().strip('"').strip("'")
                        if k == 'OPENAI_API_KEY' and v:
                            api_key = v
                        elif k == 'OPENAI_MODEL' and v:
                            model = v
                except OSError:
                    pass
                if api_key:
                    break
    return api_key, model


# --- Section: Language Name Mapping ---
LANG_NAME_MAP = {item['code']: item['name'] for item in SUPPORTED_LANGUAGES}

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
}

SYNONYMS = {
    'kisan': 'farmer',
    'kisani': 'farmer',
    'kheti': 'farmer',
    'krishi': 'agriculture',
    'mahila': 'woman',
    'women': 'woman',
    'ladies': 'woman',
    'housewife': 'woman',
    'widow': 'woman',
    'ladki': 'woman',
    'beti': 'woman',
    'behna': 'ladli',
    'padhai': 'student',
    'students': 'student',
    'college': 'student',
    'school': 'student',
    'vidyarthi': 'student',
    'yuva': 'student',
    'loan': 'mudra',
    'business': 'entrepreneur',
    'vyapar': 'entrepreneur',
    'vyapari': 'entrepreneur',
    'dukandar': 'entrepreneur',
    'shopkeeper': 'entrepreneur',
    'vendor': 'entrepreneur',
    'thela': 'svanidhi',
    'rozgar': 'entrepreneur',
    'startup': 'entrepreneur',
    'hospital': 'ayushman',
    'ilaj': 'health',
    'dawai': 'janaushadhi',
    'medicine': 'janaushadhi',
    'medical': 'health',
    'bima': 'insurance',
    'senior': 'senior citizen',
    'budha': 'senior citizen',
    'vridha': 'senior citizen',
    'old': 'senior citizen',
    'ghar': 'awas',
    'makan': 'awas',
    'house': 'awas',
    'driver': 'transport',
    'gadi': 'transport',
    'bike': 'e-drive',
    'ev': 'e-drive',
    'licence': 'parivahan',
    'videsh': 'passport',
    'certificate': 'edistrict',
    'jati': 'edistrict',
    'niwas': 'edistrict',
    'पीएम-किसान': 'pm-kisan',
    'किसान': 'farmer',
    'लाड़ली': 'ladli',
    'आयुष्मान': 'ayushman',
    'छात्रवृत्ति': 'scholarship',
    'व्यापारी': 'entrepreneur',
    'दुकानदार': 'entrepreneur',
    'महिला': 'woman',
    'छात्र': 'student',
    'पात्रता': 'eligibility',
    'दस्तावेज़': 'documents',
    'लाभ': 'benefits',
}

PROFESSION_GROUP_HINTS = {
    'farmer': 'Farmer',
    'agriculture': 'Farmer',
    'student': 'Student',
    'scholarship': 'Student',
    'woman': 'Woman',
    'ladli': 'Woman',
    'entrepreneur': 'Entrepreneur',
    'mudra': 'Entrepreneur',
    'svanidhi': 'Entrepreneur',
    'senior': 'Senior Citizen',
}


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


# --- Section: ChatGPT (OpenAI Chat Completions) API Client ---
def ask_chatgpt_api(user_message, lang='en', history=None):
    """
    Call OpenAI Chat Completions API with Policy Connect's trained system prompt.
    Returns reply string if successful, or None if API key is missing / request fails.
    """
    api_key, model = _get_openai_config()
    if not api_key:
        return None
    lang_name = LANG_NAME_MAP.get(lang, 'English')
    knowledge_context = build_portal_knowledge_context()

    system_prompt = (
        "You are 'Policy Connect Sahayak' (HelpAI), the official AI assistant for the Policy Connect "
        "Citizen Welfare & Government Scheme Discovery Portal.\n"
        "Your job is to clear every doubt users have about:\n"
        "1. Government schemes listed on Policy Connect (benefits, eligibility, income ceiling, documents, application steps, official .gov.in URLs).\n"
        "2. How to use the Policy Connect website (searching, filtering by sector/group/income, saving/bookmarking policies, signing in, User Dashboard, language switching, alerts).\n"
        "3. General guidance on Central & State (Madhya Pradesh) welfare schemes.\n\n"
        "STRICT RULES:\n"
        f"- Reply in {lang_name} (if the user writes in Hinglish, you may reply in clear Hinglish or {lang_name} so it's easy to understand).\n"
        "- If the user does NOT know any scheme name and only mentions their profession/occupation or need (e.g., Farmer/Kisan, Student, Woman, Shopkeeper/Entrepreneur, Senior Citizen, House, Health, Loan), automatically recommend all matching schemes from the database and explain their benefits clearly.\n"
        "- Be accurate, polite, concise, and structured (use short bullet points when listing schemes, documents, or steps).\n"
        "- Always rely on the verified Policy Connect database below for scheme details and official URLs; never invent fake .gov.in links.\n"
        "- Note clearly that Policy Connect is a discovery portal and final applications are submitted on the respective official government portals.\n\n"
        + knowledge_context
    )

    messages = [{'role': 'system', 'content': system_prompt}]
    if isinstance(history, list):
        for item in history[-6:]:
            role = item.get('role')
            content = (item.get('content') or '').strip()
            if role in ('user', 'assistant') and content:
                messages.append({'role': role, 'content': content})
    messages.append({'role': 'user', 'content': user_message})

    payload = json.dumps({
        'model': model,
        'messages': messages,
        'temperature': 0.4,
        'max_tokens': 450,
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
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = json.loads(resp.read().decode('utf-8'))
            choices = body.get('choices') or []
            if choices:
                content = (choices[0].get('message') or {}).get('content', '').strip()
                if content:
                    return content
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, KeyError):
        return None

    return None


# --- Section: Local Fallback Assistant (When OpenAI API Key Is Not Set) ---
def fallback_assistant_reply(user_message, matched_schemes, lang='en'):
    """Provide a deterministic database-backed reply if ChatGPT API is unavailable."""
    bot_str = get_chatbot_strings(lang)
    qa = BASIC_QA_STRINGS.get(lang, BASIC_QA_STRINGS['en'])
    low = user_message.lower()

    greetings = {'hi', 'hello', 'hey', 'namaste', 'hii', 'help', 'नमस्ते', 'नमस्कार', 'வணக்கம்', 'నమస్తే', 'নমস্কার', 'નમસ્તે', 'ನಮಸ್ತೆ', 'നമസ്തേ', 'ਨਮਸਤੇ'}
    if low in greetings or low.startswith('hi ') or low.startswith('hello '):
        return bot_str['greeting']

    if any(k in low for k in ['free', 'paisa lagta', 'charge', 'official', 'fake', 'real', 'सही', 'मुफ्त', 'निःशुल्क']):
        return qa['free_official']

    if any(k in low for k in ['how to use', 'website', 'portal', 'kaise use', 'kya hai ye', 'about policy connect', 'वेबसाइट', 'पोर्टल']):
        return qa['website']

    if any(k in low for k in ['login', 'sign in', 'register', 'account', 'dashboard', 'save', 'bookmark', 'लॉगिन', 'खाता']):
        return qa['login']

    if any(k in low for k in ['language', 'hindi', 'bhasha', 'marathi', 'tamil', 'telugu', 'bengali', 'gujarati', 'kannada', 'malayalam', 'punjabi', 'भाषा']):
        return qa['language']

    if any(k in low for k in ['contact', 'support', 'email', 'helpline', 'संपर्क', 'ईमेल']):
        return qa['contact']

    if not matched_schemes:
        if any(k in low for k in ['pesh', 'profession', 'kaam', 'job', 'naukri', 'nahi janta', 'nahi pata', 'suggest', 'recommend', 'kon si', 'kaun si', 'kya labh', 'mere liye', 'पेशा', 'योजना']):
            return qa['ask_profession']
        return bot_str['not_found']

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
            ls = localize_scheme(s, lang)
            lines.append(f"• {ls.title} ({ls.level_display}): {ls.benefits}")
        return qa['prof_header'] + "\n" + "\n".join(lines)

    top = localize_scheme(matched_schemes[0], lang)
    if any(k in low for k in ['doc', 'paper', 'kagaz', 'certificate', 'दस्तावेज़', 'कागदपत्रे', 'ஆவணங்கள்', 'పత్రాలు', 'নথি', 'દસ્તાવેજો', 'ದಾಖಲೆಗಳು', 'രേഖകൾ', 'ਦਸਤਾਵੇਜ਼']):
        return bot_str['docs_reply'].format(title=top.title, documents=top.documents)
    if any(k in low for k in ['eligib', 'criteria', 'income', 'age', 'who', 'patra', 'kaun', 'पात्रता', 'योग्य', 'தகுதி', 'అర్హత', 'যোগ্যতা', 'પાત્રતા', 'ಅರ್ಹತೆ', 'യോഗ്യത', 'ਯੋਗਤਾ']):
        return bot_str['elig_reply'].format(title=top.title, eligibility=top.eligibility, income=top.max_income)
    if any(k in low for k in ['apply', 'procedure', 'step', 'kaise', 'register', 'form', 'आवेदन', 'अर्ज', 'விண்ணப்ப', 'దరఖాస్తు', 'আবেদন', 'અરજી', 'ಅರ್ಜಿ', 'അപേക്ഷ', 'ਅਰਜ਼ੀ']):
        steps = top.apply_procedure.replace('\n', ' | ')
        return bot_str['apply_reply'].format(title=top.title, steps=steps)
    if any(k in low for k in ['labh', 'fayda', 'benefit', 'milega', 'milta', 'paisa', 'rupay', 'लाभ', 'फायदा', 'फायदे', 'நன்மைகள்', 'ప్రయోజనాలు', 'সুবিধা', 'લાભ', 'ಪ್ರಯೋಜನ', 'ആനുകൂല്യങ്ങൾ']):
        return qa['benefits_prefix'].format(title=top.title, benefits=top.benefits)
    return bot_str['default_reply'].format(
        title=top.title, level=top.level_display, benefits=top.benefits, eligibility=top.eligibility
    )


# --- Section: Public Entry Point for Chatbot View ---
def get_assistant_response(user_message, lang='en', history=None):
    """
    Main entry point called by `api_chatbot`.
    Uses ChatGPT API (trained on Policy Connect) first, with automatic local fallback.
    """
    bot_str = get_chatbot_strings(lang)
    msg = (user_message or '').strip()
    if not msg:
        return {'reply': bot_str['empty'], 'schemes': [], 'source': 'local'}

    matched = find_relevant_schemes(msg, lang, limit=3)

    # Resolve follow-up questions ("isme kya labh milega", "iska documents?") from recent chat history
    if not matched and isinstance(history, list):
        for item in reversed(history):
            prev_text = (item.get('content') or '').strip()
            if prev_text:
                matched = find_relevant_schemes(prev_text, lang, limit=3)
                if matched:
                    break

    ai_reply = ask_chatgpt_api(msg, lang=lang, history=history)

    if ai_reply:
        reply = ai_reply
        source = 'chatgpt'
    else:
        reply = fallback_assistant_reply(msg, matched, lang=lang)
        source = 'local-fallback'

    scheme_cards = []
    for s in matched:
        ls = localize_scheme(s, lang)
        scheme_cards.append({
            'id': s.id,
            'title': ls.title,
            'official_url': s.official_url,
            'level': ls.level_display,
        })

    return {
        'reply': reply,
        'schemes': scheme_cards,
        'source': source,
    }
