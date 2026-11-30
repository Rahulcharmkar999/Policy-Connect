"""
HelpAI Retrieval-Augmented Generation (RAG) Engine
--------------------------------------------------
Extracts text from uploaded government PDFs/documents, chunks them safely,
maintains a TF-IDF + Cosine Similarity vector index over Scheme, SchemeKnowledge,
KnowledgeDocument, and FAQ records, and retrieves verified context for HelpAI.
"""

import math
import re
from collections import Counter
from pathlib import Path

try:
    import pdfplumber
except ImportError:
    pdfplumber = None

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    _HAS_SKLEARN = True
except ImportError:
    TfidfVectorizer = None
    cosine_similarity = None
    _HAS_SKLEARN = False

from .models import FAQ, KnowledgeDocument, Scheme, SchemeKnowledge

# --- Section: Prompt-Injection Sanitization & File Validation ---
ALLOWED_DOC_EXTENSIONS = {'.pdf', '.txt', '.md'}
MAX_DOC_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB

_INJECTION_PATTERNS = [
    re.compile(r'ignore\s+(all\s+)?previous\s+instructions', re.IGNORECASE),
    re.compile(r'disregard\s+(the\s+)?system\s+prompt', re.IGNORECASE),
    re.compile(r'you\s+are\s+now\s+in\s+developer\s+mode', re.IGNORECASE),
]


def sanitize_document_text(text):
    """Strip common prompt-injection phrases and normalize whitespace from extracted text."""
    if not text:
        return ''
    cleaned = text
    for pat in _INJECTION_PATTERNS:
        cleaned = pat.sub('[REDACTED_INSTRUCTION]', cleaned)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned


def validate_uploaded_document(uploaded_file):
    """Validate file extension and size for admin-uploaded knowledge base documents."""
    ext = Path(uploaded_file.name).suffix.lower()
    if ext not in ALLOWED_DOC_EXTENSIONS:
        return False, f"Unsupported file type '{ext}'. Allowed: PDF, TXT, MD."
    if uploaded_file.size > MAX_DOC_SIZE_BYTES:
        return False, "File size exceeds the 10 MB limit."
    return True, ""


def extract_text_from_document(file_path):
    """Extract and sanitize text from a PDF, TXT, or MD file on disk."""
    path = Path(file_path)
    ext = path.suffix.lower()
    raw_text = ""

    if ext == '.pdf':
        if pdfplumber is None:
            raise RuntimeError("PDF extraction requires 'pdfplumber'. Install it in your venv with: pip install pdfplumber")
        parts = []
        with pdfplumber.open(str(path)) as pdf:
            for page in pdf.pages[:60]:  # Cap pages to keep extraction fast & safe
                page_txt = page.extract_text() or ""
                if page_txt.strip():
                    parts.append(page_txt)
        raw_text = "\n".join(parts)
    elif ext in ('.txt', '.md'):
        raw_text = path.read_text(encoding='utf-8', errors='ignore')

    return sanitize_document_text(raw_text)


def chunk_text(text, chunk_size=550, overlap=90):
    """Split text into overlapping word-boundary chunks for semantic/TF-IDF retrieval."""
    words = text.split()
    if not words:
        return []
    chunks = []
    start = 0
    while start < len(words):
        end = min(len(words), start + chunk_size)
        chunk = " ".join(words[start:end])
        if chunk:
            chunks.append(chunk)
        if end >= len(words):
            break
        start = max(0, end - overlap)
    return chunks


# --- Section: Default Verified Scheme Knowledge & FAQ Seeding ---
DEFAULT_SCHEME_KNOWLEDGE = [
    {
        'scheme_name': 'Sukanya Samriddhi Yojana (SSY)',
        'description': 'A small-deposit savings scheme backed by the Government of India exclusively for the girl child under Beti Bachao Beti Padhao.',
        'objectives': 'Build a long-term corpus for a girl child’s higher education and marriage expenses with sovereign guarantee and tax benefits.',
        'eligibility': 'Parents or legal guardians of a girl child aged below 10 years (Indian resident). Maximum 2 accounts per family (3 in case of twins/triplets).',
        'benefits': 'High tax-free interest rate (notified quarterly by Govt of India, ~8.2% p.a.), EEE tax exemption under Section 80C up to Rs. 1.5 Lakh/year, partial withdrawal (50%) allowed at age 18 for education.',
        'required_documents': 'Girl Child Birth Certificate, Parent/Guardian Aadhaar Card, PAN Card, Address Proof, Passport-size Photographs.',
        'application_procedure': '1. Visit nearest Post Office or authorized Public/Private Bank branch\n2. Fill SSY Account Opening Form (Form-1)\n3. Attach KYC & Birth Certificate\n4. Deposit minimum Rs. 250 (up to Rs. 1.5 Lakh per financial year).',
        'important_dates': 'Open year-round; minimum Rs. 250 deposit required each financial year.',
        'official_website': 'https://www.nsiindia.gov.in/',
        'source_document': 'National Savings Institute (Ministry of Finance)',
    },
    {
        'scheme_name': 'Pradhan Mantri Ujjwala Yojana (PMUY 2.0)',
        'description': 'Flagship clean cooking fuel scheme providing deposit-free LPG connections to women from economically weaker households.',
        'objectives': 'Replace firewood/coal cooking with clean LPG to protect women’s and children’s health.',
        'eligibility': 'Adult woman (18+ years) belonging to a poor/BPL, SC/ST, PMAY, Antyodaya, or SECC household without an existing LPG connection.',
        'benefits': 'Deposit-free LPG connection, Rs. 1,600 financial support per connection, free first refill & stove under Ujjwala 2.0, plus targeted LPG cylinder subsidy.',
        'required_documents': 'Aadhaar Card (e-KYC), Ration Card / State BPL Document, Bank Account & IFSC, Passport Photo.',
        'application_procedure': '1. Visit pmuy.gov.in and click Apply for New Ujjwala 2.0 Connection\n2. Select Oil Marketing Company (Indane, Bharatgas, HP Gas)\n3. Fill KYC & distributor details\n4. Submit documents at nearest LPG distributor.',
        'important_dates': 'Open year-round.',
        'official_website': 'https://www.pmuy.gov.in/',
        'source_document': 'Ministry of Petroleum & Natural Gas (pmuy.gov.in)',
    },
]

DEFAULT_FAQS = [
    (
        'What is e-KYC and why is it needed?',
        'e-KYC means checking your identity online using your Aadhaar number and mobile OTP (or fingerprint at a CSC centre). Without e-KYC, scheme money cannot be sent to your bank.',
        'Electronic Know Your Customer (e-KYC) authenticates beneficiaries via UIDAI Aadhaar OTP or biometric verification. It is mandatory for PM-KISAN, Ladli Behna, and NSP scholarships to prevent duplicate or fraudulent disbursements.',
        'Process',
    ),
    (
        'What is DBT and NPCI Aadhaar seeding?',
        'DBT means government money comes straight into your bank account. For this, your bank account must be linked to Aadhaar (NPCI seeding) at your bank branch.',
        'Direct Benefit Transfer (DBT) routes subsidies directly to beneficiary accounts via the National Payments Corporation of India (NPCI) mapper. Beneficiaries must submit an Aadhaar Seeding Consent Form at their bank branch and verify status on pfms.nic.in.',
        'Banking',
    ),
    (
        'Is Policy Connect an official application website?',
        'No. Policy Connect helps you find the right government scheme easily and gives you the verified .gov.in website link where you can apply safely for free.',
        'Policy Connect is a unified Citizen Scheme Discovery Portal. It indexes verified Central and State (MP) welfare schemes, eligibility rules, and document checklists, and redirects users to official .gov.in portals for final submission.',
        'Portal',
    ),
]


def seed_default_knowledge_if_empty():
    """Ensure SchemeKnowledge and FAQ tables have verified baseline entries."""
    if not SchemeKnowledge.objects.exists():
        for s in Scheme.objects.filter(is_published=True):
            SchemeKnowledge.objects.get_or_create(
                scheme_name=s.title,
                defaults={
                    'scheme': s,
                    'description': f"{s.title} ({s.get_level_display()}) under {s.ministry}.",
                    'objectives': f"Welfare support for {s.get_target_group_display()} citizens.",
                    'eligibility': f"{s.eligibility} (Max Annual Income: Rs. {s.max_income:,})",
                    'benefits': s.benefits,
                    'required_documents': s.documents,
                    'application_procedure': s.apply_procedure,
                    'official_website': s.official_url,
                    'source_document': s.ministry,
                },
            )
        for item in DEFAULT_SCHEME_KNOWLEDGE:
            SchemeKnowledge.objects.get_or_create(
                scheme_name=item['scheme_name'],
                defaults=item,
            )

    if not FAQ.objects.exists():
        for idx, (q, simple, detailed, tag) in enumerate(DEFAULT_FAQS, start=1):
            FAQ.objects.create(
                question=q,
                answer_simple=simple,
                answer_detailed=detailed,
                category_tag=tag,
                language='en',
                order=idx,
            )


# --- Section: In-Memory Vector Index (TF-IDF + Cosine Similarity) ---
_RAG_CACHE = {
    'vectorizer': None,
    'matrix': None,
    'records': [],
}


def invalidate_rag_cache():
    """Clear the cached TF-IDF matrix so newly uploaded PDFs or schemes are indexed."""
    _RAG_CACHE['vectorizer'] = None
    _RAG_CACHE['matrix'] = None
    _RAG_CACHE['records'] = []


def _build_rag_index():
    """Build TF-IDF vector index across SchemeKnowledge, Scheme, FAQ, and KnowledgeDocument chunks."""
    seed_default_knowledge_if_empty()
    records = []

    # 1. Verified SchemeKnowledge entries
    for sk in SchemeKnowledge.objects.filter(is_active=True).select_related('scheme'):
        text = (
            f"Scheme: {sk.scheme_name}. Description: {sk.description} "
            f"Objectives: {sk.objectives} Eligibility: {sk.eligibility} "
            f"Benefits: {sk.benefits} Documents: {sk.required_documents} "
            f"Apply: {sk.application_procedure} Dates: {sk.important_dates} "
            f"Official Website: {sk.official_website}"
        )
        records.append({
            'title': sk.scheme_name,
            'source_type': 'scheme_knowledge',
            'official_url': sk.official_website,
            'source_doc': sk.source_document,
            'verified_date': sk.last_verified_date.strftime('%d %b %Y') if sk.last_verified_date else '',
            'scheme_id': sk.scheme_id,
            'text': text,
        })

    # 2. Published Schemes not already in SchemeKnowledge
    existing_names = {r['title'] for r in records}
    for s in Scheme.objects.filter(is_published=True).select_related('category'):
        if s.title in existing_names:
            continue
        text = (
            f"Scheme: {s.title}. Category: {s.category.name}. Ministry: {s.ministry}. "
            f"Level: {s.get_level_display()}. Group: {s.get_target_group_display()}. "
            f"Max Income: Rs. {s.max_income:,}. Benefits: {s.benefits}. "
            f"Eligibility: {s.eligibility}. Documents: {s.documents}. "
            f"How to Apply: {s.apply_procedure}. Official URL: {s.official_url}"
        )
        records.append({
            'title': s.title,
            'source_type': 'scheme',
            'official_url': s.official_url,
            'source_doc': s.ministry,
            'verified_date': s.updated_at.strftime('%d %b %Y') if s.updated_at else '',
            'scheme_id': s.id,
            'text': text,
        })

    # 3. Admin-uploaded KnowledgeDocument PDFs/files
    for doc in KnowledgeDocument.objects.filter(is_indexed=True):
        for i, chunk in enumerate(chunk_text(doc.extracted_text), start=1):
            records.append({
                'title': f"{doc.title} (Part {i})",
                'source_type': 'pdf_document',
                'official_url': '',
                'source_doc': doc.title,
                'verified_date': doc.uploaded_at.strftime('%d %b %Y'),
                'scheme_id': None,
                'text': chunk,
            })

    # 4. FAQs
    for faq in FAQ.objects.filter(is_active=True):
        records.append({
            'title': f"FAQ: {faq.question}",
            'source_type': 'faq',
            'official_url': '',
            'source_doc': f"HelpAI FAQ ({faq.category_tag})",
            'verified_date': '',
            'scheme_id': None,
            'text': f"Question: {faq.question} Simple Answer: {faq.answer_simple} Detailed Answer: {faq.answer_detailed}",
        })

    if not records:
        return

    corpus = [r['text'] for r in records]
    _RAG_CACHE['records'] = records
    if _HAS_SKLEARN:
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), analyzer='word', lowercase=True, stop_words='english')
        matrix = vectorizer.fit_transform(corpus)
        _RAG_CACHE['vectorizer'] = vectorizer
        _RAG_CACHE['matrix'] = matrix
    else:
        # Pure-Python token frequency fallback when scikit-learn is not installed
        _en_stop = {'what', 'is', 'are', 'the', 'of', 'and', 'to', 'for', 'in', 'a', 'an', 'why', 'how', 'it', 'on', 'or', 'by', 'with'}
        _RAG_CACHE['vectorizer'] = 'pure_python'
        _RAG_CACHE['matrix'] = [
            Counter(w for w in re.findall(r'[a-z0-9\u0900-\u097F]+', txt.lower()) if w not in _en_stop and len(w) > 1)
            for txt in corpus
        ]


def retrieve_context(query, top_k=4):
    """Retrieve the top-k most relevant verified RAG chunks for `query`."""
    if not query or not query.strip():
        return []
    if _RAG_CACHE['vectorizer'] is None or _RAG_CACHE['matrix'] is None:
        _build_rag_index()
    if not _RAG_CACHE['records']:
        return []

    if _HAS_SKLEARN:
        q_vec = _RAG_CACHE['vectorizer'].transform([query])
        sims = cosine_similarity(q_vec, _RAG_CACHE['matrix']).flatten()
        ranked_indices = sims.argsort()[::-1][:top_k]
        scored = [(int(idx), float(sims[idx])) for idx in ranked_indices]
    else:
        _en_stop = {'what', 'is', 'are', 'the', 'of', 'and', 'to', 'for', 'in', 'a', 'an', 'why', 'how', 'it', 'on', 'or', 'by', 'with'}
        q_tokens = Counter(w for w in re.findall(r'[a-z0-9\u0900-\u097F]+', query.lower()) if w not in _en_stop and len(w) > 1)
        q_norm = math.sqrt(sum(v * v for v in q_tokens.values())) or 1.0
        scored_all = []
        for idx, doc_counts in enumerate(_RAG_CACHE['matrix']):
            dot = sum(q_tokens[k] * doc_counts.get(k, 0) for k in q_tokens)
            d_norm = math.sqrt(sum(v * v for v in doc_counts.values())) or 1.0
            scored_all.append((idx, dot / (q_norm * d_norm)))
        scored_all.sort(key=lambda x: x[1], reverse=True)
        scored = scored_all[:top_k]

    results = []
    for idx, score in scored:
        if score <= 0.03:
            continue
        item = dict(_RAG_CACHE['records'][idx])
        item['score'] = round(score, 3)
        results.append(item)
    return results
