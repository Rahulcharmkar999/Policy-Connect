// --- Section: Global State & Internationalization (i18n) ---
let activeCategorySlug = 'all';
let activeCategoryName = 'All Government Schemes & Policies';
let activeCategoryCount = 5808;
let PC_I18N = {};

function loadI18nData() {
    const el = document.getElementById('pc-i18n-data');
    if (el) {
        try {
            PC_I18N = JSON.parse(el.textContent);
        } catch (e) {
            PC_I18N = {};
        }
    }
}

function tStr(key, fallback) {
    return (PC_I18N && PC_I18N[key]) ? PC_I18N[key] : fallback;
}

async function setAppLanguage(lang) {
    try {
        localStorage.setItem('pc_lang', lang);
        await fetch('/api/set-language/', {
            method: 'POST',
            credentials: 'same-origin',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ lang })
        });
    } catch (e) {
        console.error('Language switch error:', e);
    }
    window.location.reload();
}

// --- Section: Page Initialization (Accessibility, Carousels & Charts) ---
document.addEventListener('DOMContentLoaded', () => {
    loadI18nData();
    const savedScale = localStorage.getItem('pc_font_scale');
    if (savedScale) {
        document.documentElement.style.setProperty('--font-scale', savedScale);
    }
    if (localStorage.getItem('pc_high_contrast') === '1') {
        document.body.classList.add('high-contrast');
    }

    if (document.getElementById('schemeList')) {
        fetchSchemes();
    }
    initHeroSlider();
    initPopularDots();
    initCategoryDots();
    renderAnalyticsChart();
});

// --- Section: Popular Schemes Carousel Controls ---
function scrollPopular(direction) {
    const el = document.getElementById('popularCarousel');
    if (!el) return;
    el.scrollBy({ left: direction * 250, behavior: 'smooth' });
}

function initPopularDots() {
    const el = document.getElementById('popularCarousel');
    const dotsWrap = document.getElementById('popularDots');
    if (!el || !dotsWrap) return;
    const total = el.querySelectorAll('.popular-card').length;
    const dotCount = Math.max(3, Math.ceil(total / 2));
    dotsWrap.innerHTML = Array.from({ length: dotCount }, (_, i) =>
        `<button type="button" class="pop-dot ${i === 0 ? 'active' : ''}" onclick="jumpPopularDot(${i}, ${dotCount})" aria-label="Popular slide ${i + 1}"></button>`
    ).join('');
}

function jumpPopularDot(idx, dotCount) {
    const el = document.getElementById('popularCarousel');
    if (!el) return;
    const maxScroll = el.scrollWidth - el.clientWidth;
    const target = dotCount > 1 ? (maxScroll * idx) / (dotCount - 1) : 0;
    el.scrollTo({ left: target, behavior: 'smooth' });
}

function updatePopularDots() {
    const el = document.getElementById('popularCarousel');
    const dots = document.querySelectorAll('#popularDots .pop-dot');
    if (!el || !dots.length) return;
    const maxScroll = el.scrollWidth - el.clientWidth;
    if (maxScroll <= 0) return;
    const ratio = el.scrollLeft / maxScroll;
    const activeIdx = Math.round(ratio * (dots.length - 1));
    dots.forEach((d, i) => d.classList.toggle('active', i === activeIdx));
}

// --- Section: Hero Banner Slider Controls ---
let currentHeroSlide = 0;
let heroSliderTimer = null;

function initHeroSlider() {
    const slider = document.getElementById('heroSlider');
    if (!slider) return;
    startHeroAutoplay();
    slider.addEventListener('mouseenter', () => clearInterval(heroSliderTimer));
    slider.addEventListener('mouseleave', startHeroAutoplay);
}

function startHeroAutoplay() {
    clearInterval(heroSliderTimer);
    heroSliderTimer = setInterval(() => moveHeroSlide(1), 5000);
}

function goHeroSlide(index) {
    const slides = document.querySelectorAll('#heroSlider .hero-slide');
    const dots = document.querySelectorAll('#heroSliderDots .slider-dot');
    if (!slides.length) return;
    currentHeroSlide = (index + slides.length) % slides.length;
    slides.forEach((s, i) => s.classList.toggle('active', i === currentHeroSlide));
    dots.forEach((d, i) => d.classList.toggle('active', i === currentHeroSlide));
}

function moveHeroSlide(step) {
    goHeroSlide(currentHeroSlide + step);
}

// --- Section: Category Carousel Controls ---
function scrollCategories(direction) {
    const el = document.getElementById('categoryCarousel');
    if (!el) return;
    el.scrollBy({ left: direction * 270, behavior: 'smooth' });
}

function initCategoryDots() {
    const el = document.getElementById('categoryCarousel');
    const dotsWrap = document.getElementById('categoryDots');
    if (!el || !dotsWrap) return;
    const total = el.querySelectorAll('.category-card').length;
    const dotCount = Math.max(3, Math.ceil(total / 2));
    dotsWrap.innerHTML = Array.from({ length: dotCount }, (_, i) =>
        `<button type="button" class="cat-dot ${i === 0 ? 'active' : ''}" onclick="jumpCategoryDot(${i}, ${dotCount})" aria-label="Slide ${i + 1}"></button>`
    ).join('');
}

function jumpCategoryDot(idx, dotCount) {
    const el = document.getElementById('categoryCarousel');
    if (!el) return;
    const maxScroll = el.scrollWidth - el.clientWidth;
    const target = dotCount > 1 ? (maxScroll * idx) / (dotCount - 1) : 0;
    el.scrollTo({ left: target, behavior: 'smooth' });
}

function updateCategoryDots() {
    const el = document.getElementById('categoryCarousel');
    const dots = document.querySelectorAll('#categoryDots .cat-dot');
    if (!el || !dots.length) return;
    const maxScroll = el.scrollWidth - el.clientWidth;
    if (maxScroll <= 0) return;
    const ratio = el.scrollLeft / maxScroll;
    const activeIdx = Math.round(ratio * (dots.length - 1));
    dots.forEach((d, i) => d.classList.toggle('active', i === activeIdx));
}

// --- Section: Accessibility & Navigation Dropdowns ---
function setFontScale(scale) {
    document.documentElement.style.setProperty('--font-scale', scale);
    localStorage.setItem('pc_font_scale', scale);
}

function toggleHighContrast() {
    const isEnabled = document.body.classList.toggle('high-contrast');
    localStorage.setItem('pc_high_contrast', isEnabled ? '1' : '0');
}

function toggleSchemeDropdown(id, event) {
    if (event) event.stopPropagation();
    document.querySelectorAll('.dropdown-menu').forEach(menu => {
        if (menu.id !== id) menu.classList.remove('open');
    });
    const target = document.getElementById(id);
    if (target) target.classList.toggle('open');
}

document.addEventListener('click', () => {
    document.querySelectorAll('.dropdown-menu.open').forEach(menu => {
        menu.classList.remove('open');
    });
});

// --- Section: Category Page Search & Filtering ---
function filterCategorySchemes() {
    const input = document.getElementById('categorySearchInput');
    const clearBtn = document.getElementById('categoryClearBtn');
    const noMatch = document.getElementById('categoryNoMatch');
    const cards = document.querySelectorAll('#categorySchemeList .scheme-card');
    if (!input) return;

    const q = input.value.trim().toLowerCase();
    if (clearBtn) clearBtn.style.display = q ? 'inline-flex' : 'none';

    let visibleCount = 0;
    cards.forEach(card => {
        const text = card.textContent.toLowerCase();
        const match = !q || text.includes(q);
        card.style.display = match ? 'flex' : 'none';
        if (match) visibleCount++;
    });

    if (noMatch) {
        noMatch.style.display = visibleCount === 0 && cards.length > 0 ? 'block' : 'none';
    }
}

function clearCategorySearch() {
    const input = document.getElementById('categorySearchInput');
    if (input) {
        input.value = '';
        filterCategorySchemes();
        input.focus();
    }
}

function showAllCategorySchemes() {
    const input = document.getElementById('categorySearchInput');
    if (input) {
        input.value = '';
        filterCategorySchemes();
    }
    const list = document.getElementById('categorySchemeList');
    if (list) {
        list.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
}

// --- Section: Scheme Explorer Search, Filters & API Rendering ---
function heroSearch() {
    const heroInput = document.getElementById('heroSearchInput');
    const searchInput = document.getElementById('searchInput');
    if (heroInput && searchInput) {
        searchInput.value = heroInput.value.trim();
        fetchSchemes();
        document.getElementById('explorer').scrollIntoView({ behavior: 'smooth' });
    }
}

function quickSearch(term) {
    const heroInput = document.getElementById('heroSearchInput');
    const searchInput = document.getElementById('searchInput');
    if (heroInput) heroInput.value = term;
    if (searchInput) {
        searchInput.value = term;
        fetchSchemes();
        document.getElementById('explorer').scrollIntoView({ behavior: 'smooth' });
    }
}

function resetAllFilters() {
    activeCategorySlug = 'all';
    activeCategoryName = 'All Government Schemes & Policies';
    activeCategoryCount = 5808;
    const heroInput = document.getElementById('heroSearchInput');
    if (heroInput) heroInput.value = '';
    document.getElementById('searchInput').value = '';
    document.getElementById('filterGroup').value = 'All';
    document.getElementById('filterLevel').value = 'All';
    document.getElementById('filterIncome').value = '';
    document.getElementById('filterUpdates').checked = false;
    document.querySelectorAll('.category-card').forEach(card => card.classList.remove('active'));
    document.getElementById('explorerTitle').textContent = activeCategoryName;
    fetchSchemes();
}

function getDomainName(url) {
    try {
        return new URL(url).hostname.replace(/^www\./, '');
    } catch {
        return 'gov.in';
    }
}

async function fetchSchemes() {
    const q = document.getElementById('searchInput').value.trim();
    const group = document.getElementById('filterGroup').value;
    const level = document.getElementById('filterLevel').value;
    const income = document.getElementById('filterIncome').value.trim();
    const updates = document.getElementById('filterUpdates').checked ? '1' : '0';

    const params = new URLSearchParams({
        category: activeCategorySlug,
        q: q,
        group: group,
        level: level,
        income: income,
        updates: updates
    });

    const statusEl = document.getElementById('explorerStatus');
    const listEl = document.getElementById('schemeList');

    let response;
    let data;
    try {
        response = await fetch(`/api/schemes/?${params.toString()}`);
        data = await response.json();
        if (!response.ok) {
            throw new Error(data.message || `Request failed (${response.status})`);
        }
    } catch (error) {
        statusEl.textContent = 'Unable to load schemes';
        listEl.innerHTML = `
            <div style="grid-column: 1/-1; background:#fff1f2; border:1px dashed #fecdd3; border-radius:10px; padding:24px; text-align:center; color:#be123c;">
                Unable to load schemes. Please try again.
            </div>`;
        console.error('Scheme request failed:', error);
        return;
    }

    const displayTotal = data.category_info ? data.category_info.total_count : activeCategoryCount;
    statusEl.innerHTML = `${tStr('total_label', 'Total')} <strong>${displayTotal}</strong> ${tStr('schemes_available_label', 'schemes available')} <span style="color:#64748b; font-size:0.9rem;">(${tStr('showing_verified', 'Showing')} ${data.count} ${tStr('showing_verified_records', 'verified records')})</span>`;

    if (data.schemes.length === 0) {
        listEl.innerHTML = `
            <div class="empty-state">
                ${tStr('no_matching_filter', 'No matching schemes found for the selected filter criteria.')} <strong>${tStr('reset_filters', 'Reset Filters')}</strong>
            </div>`;
        return;
    }

    listEl.innerHTML = data.schemes.map(s => `
        <article class="scheme-card">
            <div>
                <div class="badge-row">
                    <span class="badge ${s.is_central ? 'badge-central' : 'badge-state'}">${s.level}</span>
                    <span class="badge badge-group">${s.target_group}</span>
                    ${s.is_new_update ? `<span class="badge badge-update"><i class="fa-solid fa-bell"></i> ${tStr('new_update', 'NEW UPDATE')}</span>` : ''}
                </div>
                <h3>
                    <a href="${s.official_url}" target="_blank" rel="noopener noreferrer" class="scheme-title-link" title="${tStr('open_official_website', 'Open Official Website')}">
                        ${s.title} <i class="fa-solid fa-arrow-up-right-from-square"></i>
                    </a>
                </h3>
                <div class="scheme-ministry"><i class="fa-solid fa-building-columns"></i> ${s.ministry}</div>
                <div class="official-domain-pill">
                    <i class="fa-solid fa-lock"></i> ${getDomainName(s.official_url)}
                </div>
                ${s.is_new_update && s.update_note ? `<div class="update-banner">${s.update_note}</div>` : ''}
                <p class="scheme-desc">${s.benefits}</p>
            </div>
            <div class="card-footer">
                <span class="card-date"><i class="fa-regular fa-calendar-check"></i> ${s.updated_at}</span>
                <div class="card-actions">
                    <a class="btn btn-outline btn-sm" href="/scheme/${s.id}/">${tStr('details', 'Details')}</a>
                    <a class="btn btn-primary btn-sm" href="${s.official_url}" target="_blank" rel="noopener noreferrer">
                        ${tStr('official_website', 'Official Website')} <i class="fa-solid fa-arrow-up-right-from-square"></i>
                    </a>
                </div>
            </div>
        </article>
    `).join('');
}

// --- Section: Global Search Modal ---
function closeModal(id) {
    document.getElementById(id).classList.remove('open');
}

function openGlobalSearch() {
    const modal = document.getElementById('globalSearchModal');
    const input = document.getElementById('globalSearchInput');
    if (!modal) return;
    modal.classList.add('open');
    if (input) setTimeout(() => input.focus(), 60);
    runGlobalSearch();
}

async function runGlobalSearch() {
    const input = document.getElementById('globalSearchInput');
    const catSelect = document.getElementById('globalSearchCategory');
    const statusEl = document.getElementById('globalSearchStatus');
    const resultsEl = document.getElementById('globalSearchResults');
    if (!input || !resultsEl) return;

    const q = input.value.trim();
    const category = catSelect ? catSelect.value : 'all';
    const params = new URLSearchParams({ q, category });

    try {
        const res = await fetch(`/api/schemes/?${params.toString()}`);
        const data = await res.json();
        if (statusEl) {
            const label = data.count === 1 ? tStr('matching_found_one', 'matching scheme found') : tStr('matching_found_other', 'matching schemes found');
            statusEl.textContent = `${data.count} ${label}`;
        }
        if (!data.schemes.length) {
            resultsEl.innerHTML = `<div class="empty-state">${tStr('no_schemes_found', 'No schemes found. Try another keyword or select All Sectors.')}</div>`;
            return;
        }
        resultsEl.innerHTML = data.schemes.map(s => `
            <div class="global-search-item">
                <div class="global-item-info">
                    <div class="badge-row" style="margin-bottom:4px;">
                        <span class="badge ${s.is_central ? 'badge-central' : 'badge-state'}">${s.level}</span>
                        <span class="badge badge-group">${s.category}</span>
                    </div>
                    <h4>${s.title}</h4>
                    <p><i class="fa-solid fa-building-columns"></i> ${s.ministry}</p>
                </div>
                <div class="card-actions">
                    <a class="btn btn-outline btn-sm" href="/scheme/${s.id}/">${tStr('details', 'Details')}</a>
                    <a class="btn btn-primary btn-sm" href="${s.official_url}" target="_blank" rel="noopener noreferrer">
                        ${tStr('official_website', 'Official Website')} <i class="fa-solid fa-arrow-up-right-from-square"></i>
                    </a>
                </div>
            </div>
        `).join('');
    } catch (err) {
        if (statusEl) statusEl.textContent = tStr('unable_to_search', 'Unable to search right now.');
    }
}

document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        closeModal('globalSearchModal');
        closeModal('alertModal');
    }
});

// --- Section: Policy Connect Sahayak Chatbot Widget & Voice Chat ---
let chatHistory = [];
let voiceAutoSpeak = true;
let voiceRecognition = null;
let isListeningVoice = false;

const SPEECH_LOCALE_MAP = {
    en: 'en-IN',
    hi: 'hi-IN',
    mr: 'mr-IN',
    ta: 'ta-IN',
    te: 'te-IN',
    bn: 'bn-IN',
    gu: 'gu-IN',
    kn: 'kn-IN',
    ml: 'ml-IN',
    pa: 'pa-IN'
};

function getSpeechLocale() {
    const code = (document.documentElement.lang || 'en').toLowerCase().slice(0, 2);
    return SPEECH_LOCALE_MAP[code] || 'en-IN';
}

function stopSpeaking() {
    if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
    }
}

function speakText(text) {
    if (!('speechSynthesis' in window) || !text) return;
    stopSpeaking();
    const clean = text.replace(/[•|]/g, ', ').trim();
    const utter = new SpeechSynthesisUtterance(clean);
    const locale = getSpeechLocale();
    utter.lang = locale;
    utter.rate = 0.96;

    const voices = window.speechSynthesis.getVoices();
    const exact = voices.find(v => v.lang && v.lang.toLowerCase().startsWith(locale.toLowerCase().slice(0, 2)));
    if (exact) utter.voice = exact;

    window.speechSynthesis.speak(utter);
}

function speakMessageBtn(btn) {
    const msgEl = btn.closest('.chat-msg');
    if (!msgEl) return;
    const textEl = msgEl.querySelector('div');
    if (textEl) speakText(textEl.textContent);
}

function toggleVoiceOutput() {
    voiceAutoSpeak = !voiceAutoSpeak;
    const btn = document.getElementById('chatbotVoiceToggle');
    if (btn) {
        btn.classList.toggle('active', voiceAutoSpeak);
        btn.innerHTML = voiceAutoSpeak
            ? '<i class="fa-solid fa-volume-high"></i>'
            : '<i class="fa-solid fa-volume-xmark"></i>';
    }
    if (!voiceAutoSpeak) stopSpeaking();
}

function setVoiceStatus(msg) {
    const el = document.getElementById('chatbotVoiceStatus');
    if (!el) return;
    if (msg) {
        el.textContent = msg;
        el.style.display = 'block';
    } else {
        el.style.display = 'none';
    }
}

function toggleVoiceInput() {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    const micBtn = document.getElementById('chatbotMicBtn');
    const input = document.getElementById('chatbotInput');

    if (!SpeechRec) {
        setVoiceStatus('Voice input is supported in Chrome / Edge browsers.');
        return;
    }

    if (isListeningVoice && voiceRecognition) {
        voiceRecognition.stop();
        return;
    }

    stopSpeaking();
    voiceRecognition = new SpeechRec();
    voiceRecognition.lang = getSpeechLocale();
    voiceRecognition.interimResults = false;
    voiceRecognition.maxAlternatives = 1;

    voiceRecognition.onstart = () => {
        isListeningVoice = true;
        if (micBtn) micBtn.classList.add('listening');
        setVoiceStatus('Listening... Speak your question now');
    };

    voiceRecognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript.trim();
        if (transcript && input) {
            input.value = transcript;
            sendChatbotMessage();
        }
    };

    voiceRecognition.onerror = () => {
        setVoiceStatus('Could not hear clearly. Please tap mic and try again.');
        setTimeout(() => setVoiceStatus(''), 2800);
    };

    voiceRecognition.onend = () => {
        isListeningVoice = false;
        if (micBtn) micBtn.classList.remove('listening');
        setTimeout(() => setVoiceStatus(''), 600);
    };

    voiceRecognition.start();
}

function toggleChatbot() {
    const panel = document.getElementById('chatbotPanel');
    const input = document.getElementById('chatbotInput');
    if (!panel) return;
    const isOpen = panel.classList.toggle('open');
    if (isOpen && input) {
        setTimeout(() => input.focus(), 60);
    } else {
        stopSpeaking();
        if (isListeningVoice && voiceRecognition) voiceRecognition.stop();
    }
}

function askChatbotQuick(question) {
    const input = document.getElementById('chatbotInput');
    if (!input) return;
    input.value = question;
    sendChatbotMessage();
}

async function sendChatbotMessage(event) {
    if (event) event.preventDefault();
    const input = document.getElementById('chatbotInput');
    const box = document.getElementById('chatbotMessages');
    if (!input || !box) return;

    const text = input.value.trim();
    if (!text) return;

    const userDiv = document.createElement('div');
    userDiv.className = 'chat-msg user';
    userDiv.textContent = text;
    box.appendChild(userDiv);
    input.value = '';
    box.scrollTop = box.scrollHeight;

    try {
        const res = await fetch('/api/chatbot/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text, history: chatHistory.slice(-6) })
        });
        const data = await res.json();

        chatHistory.push({ role: 'user', content: text });
        if (data.reply) {
            chatHistory.push({ role: 'assistant', content: data.reply });
        }

        const botDiv = document.createElement('div');
        botDiv.className = 'chat-msg bot';
        const replyText = document.createElement('div');
        replyText.style.whiteSpace = 'pre-line';
        replyText.textContent = data.reply;
        botDiv.appendChild(replyText);

        const speakBtn = document.createElement('button');
        speakBtn.type = 'button';
        speakBtn.className = 'chat-speak-btn';
        speakBtn.title = 'Listen';
        speakBtn.innerHTML = '<i class="fa-solid fa-volume-high"></i> Listen';
        speakBtn.onclick = () => speakText(data.reply);
        botDiv.appendChild(speakBtn);

        if (voiceAutoSpeak && data.reply) {
            speakText(data.reply);
        }

        if (data.schemes && data.schemes.length) {
            const linksWrap = document.createElement('div');
            linksWrap.className = 'chat-scheme-links';
            data.schemes.forEach(s => {
                const row = document.createElement('div');
                row.className = 'chat-scheme-pill';
                row.innerHTML = `
                    <a href="/scheme/${s.id}/">${s.title}</a>
                    <a href="${s.official_url}" target="_blank" rel="noopener noreferrer" title="${tStr('open_official_website', 'Open Official Website')}">
                        ${tStr('official', 'Official')} <i class="fa-solid fa-arrow-up-right-from-square"></i>
                    </a>`;
                linksWrap.appendChild(row);
            });
            botDiv.appendChild(linksWrap);
        }

        box.appendChild(botDiv);
        box.scrollTop = box.scrollHeight;
    } catch (err) {
        const errDiv = document.createElement('div');
        errDiv.className = 'chat-msg bot';
        errDiv.textContent = tStr('helpai_error', 'Sorry, I am unable to respond right now. Please try again.');
        box.appendChild(errDiv);
    }
}

// --- Section: Email Alert Subscription ---
async function submitSubscription(e) {
    e.preventDefault();
    const email = document.getElementById('subEmail').value.trim();
    const category = document.getElementById('subCategory').value;
    const msgEl = document.getElementById('subStatus');
    const btn = document.getElementById('subBtn');

    if (btn) btn.disabled = true;
    msgEl.style.color = '#64748b';
    msgEl.textContent = tStr('subscribing', 'Subscribing...');

    try {
        const res = await fetch('/api/subscribe/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, category })
        });
        const data = await res.json();
        msgEl.style.color = res.ok && data.status === 'ok' ? '#16a34a' : '#dc2626';
        msgEl.textContent = data.message || tStr('network_error', 'Unable to subscribe.');
        if (res.ok && data.status === 'ok') {
            document.getElementById('subEmail').value = '';
        }
    } catch (err) {
        msgEl.style.color = '#dc2626';
        msgEl.textContent = tStr('network_error', 'Network error. Please try again.');
    } finally {
        if (btn) btn.disabled = false;
    }
}

// --- Section: Sector Analytics Bar Chart (Chart.js) ---
function renderAnalyticsChart() {
    const ctx = document.getElementById('schemeChart');
    if (!ctx) return;
    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: [
                'Social (1734)',
                'Education (1427)',
                'Agriculture (963)',
                'Business (960)',
                'Health (335)',
                'Transport (150)',
                'Governance (112)',
                'Defence (85)',
                'Passport (42)'
            ],
            datasets: [{
                label: 'Available Schemes Count',
                data: [1734, 1427, 963, 960, 335, 150, 112, 85, 42],
                backgroundColor: ['#0B2C52', '#144D8C', '#138808', '#D97706', '#DC2626', '#7C3AED', '#0D9488', '#4F46E5', '#FF9933'],
                borderRadius: 6
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { display: false } },
            scales: { y: { beginAtZero: true } }
        }
    });
}
