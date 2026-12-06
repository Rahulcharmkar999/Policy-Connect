"""
Portal knowledge context builder, scheme card matcher, and RAG system prompt generator.
"""

import re
from ..i18n import localize_scheme
from ..models import Category, Scheme, SiteSettings
from .language_and_mode import LANG_NAME_MAP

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
    'kisan': 'farmer', 'kisani': 'farmer', 'kheti': 'farmer', 'krishi': 'agriculture',
    'fasal': 'pmfby', 'crop': 'pmfby', 'sinchai': 'agriculture', 'tractor': 'agriculture',
    'beej': 'agriculture', 'khad': 'agriculture',
    'mahila': 'woman', 'women': 'woman', 'ladies': 'woman', 'housewife': 'woman',
    'widow': 'woman', 'vidhwa': 'woman', 'ladki': 'woman', 'beti': 'woman',
    'behna': 'ladli', 'behen': 'ladli', 'laxmi': 'ladli', 'shadi': 'woman',
    'pregnancy': 'woman', 'matritva': 'woman',
    'padhai': 'student', 'padhna': 'student', 'students': 'student', 'college': 'student',
    'school': 'student', 'vidyarthi': 'student', 'yuva': 'student',
    'scholarship': 'scholarship', 'chhatravritti': 'scholarship', 'wazir': 'scholarship',
    'skill': 'kaushal', 'training': 'kaushal', 'naukri': 'kaushal', 'job': 'kaushal',
    'rozgar': 'entrepreneur', 'berozgar': 'kaushal',
    'loan': 'mudra', 'karz': 'mudra', 'rin': 'mudra', 'business': 'entrepreneur',
    'vyapar': 'entrepreneur', 'vyapari': 'entrepreneur', 'dukandar': 'entrepreneur',
    'shopkeeper': 'entrepreneur', 'vendor': 'entrepreneur', 'thela': 'svanidhi',
    'rehri': 'svanidhi', 'startup': 'entrepreneur', 'msme': 'entrepreneur', 'udyam': 'entrepreneur',
    'hospital': 'ayushman', 'ilaj': 'health', 'bimari': 'health', 'dawai': 'janaushadhi',
    'dawa': 'janaushadhi', 'medicine': 'janaushadhi', 'medical': 'health',
    'swasthya': 'health', 'bima': 'insurance', 'card': 'ayushman',
    'senior': 'senior citizen', 'budha': 'senior citizen', 'buzurg': 'senior citizen',
    'vridha': 'senior citizen', 'old': 'senior citizen', 'pension': 'senior citizen',
    'pention': 'senior citizen',
    'ghar': 'awas', 'makan': 'awas', 'house': 'awas', 'home': 'awas',
    'solar': 'surya', 'bijli': 'surya', 'electricity': 'surya', 'rooftop': 'surya',
    'driver': 'transport', 'gadi': 'transport', 'bike': 'e-drive', 'scooter': 'e-drive',
    'ev': 'e-drive', 'electric': 'e-drive', 'licence': 'parivahan', 'license': 'parivahan',
    'dl': 'parivahan', 'videsh': 'passport', 'travel': 'passport', 'visa': 'passport',
    'army': 'defence', 'fauji': 'defence', 'sainik': 'defence', 'veteran': 'defence',
    'ex-serviceman': 'defence', 'agniveer': 'defence', 'certificate': 'edistrict',
    'jati': 'edistrict', 'caste': 'edistrict', 'niwas': 'edistrict', 'domicile': 'edistrict',
    'aay': 'edistrict', 'samagra': 'edistrict',
    'पीएम-किसान': 'pm-kisan', 'किसान': 'farmer', 'लाड़ली': 'ladli', 'आयुष्मान': 'ayushman',
    'छात्रवृत्ति': 'scholarship', 'व्यापारी': 'entrepreneur', 'दुकानदार': 'entrepreneur',
    'महिला': 'woman', 'छात्र': 'student', 'वरिष्ठ': 'senior citizen', 'पेंशन': 'senior citizen',
    'आवास': 'awas', 'सोलर': 'surya', 'पात्रता': 'eligibility', 'दस्तावेज़': 'documents',
    'लाभ': 'benefits',
}

PROFESSION_GROUP_HINTS = {
    'farmer': 'Farmer', 'agriculture': 'Farmer', 'pmfby': 'Farmer',
    'student': 'Student', 'scholarship': 'Student', 'kaushal': 'Student',
    'woman': 'Woman', 'ladli': 'Woman',
    'entrepreneur': 'Entrepreneur', 'mudra': 'Entrepreneur', 'svanidhi': 'Entrepreneur',
    'senior': 'Senior Citizen',
}


def build_portal_knowledge_context():
    """Build a comprehensive knowledge-base prompt from live database schemes and portal guide."""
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
        "- Citizen Account & Dashboard (/login/, /register/, /user-dashboard/): Citizens can sign in via Mobile, Username, or Email + Password/PIN.\n"
        "- Multi-Language & Accessibility: Supports 10 Indian languages plus font size (A-/A/A+) and High Contrast controls.\n"
        "- Support Contact: Email policyconnect.support@gmail.com | Location: Bhopal, Madhya Pradesh, India.\n\n"
        "MINISTRY SECTORS (9 CATEGORIES):\n"
        + "\n".join(cat_lines)
        + "\n\nVERIFIED GOVERNMENT SCHEMES IN DATABASE:\n"
        + "\n\n".join(scheme_blocks)
    )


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


def build_system_prompt(lang, mode, rag_chunks):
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
        "- If the user asks broadly (e.g., 'I need financial assistance'), ask a polite clarifying question about their category/need.\n\n"
        + rag_block
        + build_portal_knowledge_context()
    )
