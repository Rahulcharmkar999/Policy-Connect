/**
 * Policy Connect — Main Frontend Application Script
 * -------------------------------------------------
 * Handles i18n loading, accessibility controls (font size & high contrast),
 * hero/popular/category carousels, Scheme Explorer API filtering, global search,
 * HelpAI chatbot (text + Web Speech voice I/O), email alerts, and Chart.js analytics.
 */

// --- Section: Global State & Internationalization (i18n) ---
let activeCategorySlug = 'all';
let activeCategoryName = 'All Government Schemes & Policies';
let activeCategoryCount = 5808;
let PC_I18N = {};

/** Parse localized UI strings injected by base.html (#pc-i18n-data). */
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

/** Return translated string for `key`, or `fallback` if missing. */
function tStr(key, fallback) {
    return (PC_I18N && PC_I18N[key]) ? PC_I18N[key] : fallback;
}

/** Persist selected language via /api/set-language/ and reload to apply server-rendered translations. */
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
/** Scroll the popular schemes horizontal carousel left (-1) or right (+1). */
function scrollPopular(direction) {
    const el = document.getElementById('popularCarousel');
    if (!el) return;
    el.scrollBy({ left: direction * 250, behavior: 'smooth' });
}

/** Generate pagination dots for the popular schemes carousel. */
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

/** Smooth-scroll the popular carousel to the position matching dot index `idx`. */
function jumpPopularDot(idx, dotCount) {
    const el = document.getElementById('popularCarousel');
    if (!el) return;
    const maxScroll = el.scrollWidth - el.clientWidth;
    const target = dotCount > 1 ? (maxScroll * idx) / (dotCount - 1) : 0;
    el.scrollTo({ left: target, behavior: 'smooth' });
}

/** Sync active pagination dot while scrolling the popular schemes carousel. */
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

/** Initialize hero banner autoplay and pause-on-hover listeners. */
function initHeroSlider() {
    const slider = document.getElementById('heroSlider');
    if (!slider) return;
    startHeroAutoplay();
    slider.addEventListener('mouseenter', () => clearInterval(heroSliderTimer));
    slider.addEventListener('mouseleave', startHeroAutoplay);
}

/** Start or reset the 5-second hero banner autoplay interval. */
function startHeroAutoplay() {
    clearInterval(heroSliderTimer);
    heroSliderTimer = setInterval(() => moveHeroSlide(1), 5000);
}

/** Activate hero slide at `index` (wrapping around) and update indicator dots. */
function goHeroSlide(index) {
    const slides = document.querySelectorAll('#heroSlider .hero-slide');
    const dots = document.querySelectorAll('#heroSliderDots .slider-dot');
    if (!slides.length) return;
    currentHeroSlide = (index + slides.length) % slides.length;
    slides.forEach((s, i) => s.classList.toggle('active', i === currentHeroSlide));
    dots.forEach((d, i) => d.classList.toggle('active', i === currentHeroSlide));
}

/** Advance or rewind the hero slider by `step` slides. */
function moveHeroSlide(step) {
    goHeroSlide(currentHeroSlide + step);
}

// --- Section: Category Carousel Controls ---
/** Scroll the sector/category carousel left (-1) or right (+1). */
function scrollCategories(direction) {
    const el = document.getElementById('categoryCarousel');
    if (!el) return;
    el.scrollBy({ left: direction * 270, behavior: 'smooth' });
}

/** Build pagination dots for the sector/category carousel. */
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

/** Smooth-scroll the category carousel to dot index `idx`. */
function jumpCategoryDot(idx, dotCount) {
    const el = document.getElementById('categoryCarousel');
    if (!el) return;
    const maxScroll = el.scrollWidth - el.clientWidth;
    const target = dotCount > 1 ? (maxScroll * idx) / (dotCount - 1) : 0;
    el.scrollTo({ left: target, behavior: 'smooth' });
}

/** Sync active pagination dot while scrolling the category carousel. */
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
/** Update root `--font-scale` CSS variable and save preference in localStorage. */
function setFontScale(scale) {
    document.documentElement.style.setProperty('--font-scale', scale);
    localStorage.setItem('pc_font_scale', scale);
}

/** Toggle high-contrast accessibility mode on `<body>` and persist in localStorage. */
function toggleHighContrast() {
    const isEnabled = document.body.classList.toggle('high-contrast');
    localStorage.setItem('pc_high_contrast', isEnabled ? '1' : '0');
}

/** Toggle a navbar/language dropdown menu by ID, closing any other open menus. */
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
/** Filter visible scheme cards on the category detail page by keyword. */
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

/** Clear the category search input and restore all cards. */
function clearCategorySearch() {
    const input = document.getElementById('categorySearchInput');
    if (input) {
        input.value = '';
        filterCategorySchemes();
        input.focus();
    }
}

/** Clear category filter and smooth-scroll to the scheme list. */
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
/** Copy hero search query into the Scheme Explorer, fetch results, and scroll down. */
function heroSearch() {
    const heroInput = document.getElementById('heroSearchInput');
    const searchInput = document.getElementById('searchInput');
    if (heroInput && searchInput) {
        searchInput.value = heroInput.value.trim();
        fetchSchemes();
        document.getElementById('explorer').scrollIntoView({ behavior: 'smooth' });
    }
}

/** Trigger a quick tag search in the Scheme Explorer. */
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

/** Reset all Scheme Explorer filters and category selection back to defaults. */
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

/** Extract a clean hostname (without `www.`) from an official URL. */
function getDomainName(url) {
    try {
        return new URL(url).hostname.replace(/^www\./, '');
    } catch {
        return 'gov.in';
    }
}

/** Fetch filtered schemes from `/api/schemes/` and render scheme cards. */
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
/** Close a modal overlay by element ID. */
function closeModal(id) {
    document.getElementById(id).classList.remove('open');
}

/** Open the global search modal, focus its input, and run an initial query. */
function openGlobalSearch() {
    const modal = document.getElementById('globalSearchModal');
    const input = document.getElementById('globalSearchInput');
    if (!modal) return;
    modal.classList.add('open');
    if (input) setTimeout(() => input.focus(), 60);
    runGlobalSearch();
}

/** Query `/api/schemes/` for the global search modal and render matching results. */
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

// --- Section: Policy Connect Sahayak (HelpAI) Chatbot Widget & Voice Conversation ---
let chatHistory = [];
let helpaiSessionId = localStorage.getItem('pc_helpai_session') || '';
let helpaiHistoryLoaded = false;
let voiceAutoSpeak = true;
let continuousVoiceMode = false;
let voiceRecognition = null;
let isListeningVoice = false;
let isSpeakingVoice = false;

const SPEECH_LOCALE_MAP = {
    en: 'en-IN',
    hi: 'hi-IN',
    hinglish: 'hi-IN',
    bundeli: 'hi-IN',
    mr: 'mr-IN',
    ta: 'ta-IN',
    te: 'te-IN',
    bn: 'bn-IN',
    gu: 'gu-IN',
    kn: 'kn-IN',
    ml: 'ml-IN',
    pa: 'pa-IN'
};

/** Resolve active BCP-47 speech locale from chat language selector or page language. */
function getSpeechLocale(overrideLang) {
    const sel = document.getElementById('chatbotLangSelect');
    const chosen = overrideLang || (sel && sel.value !== 'auto' ? sel.value : '') || document.documentElement.lang || 'en';
    const code = chosen.toLowerCase();
    return SPEECH_LOCALE_MAP[code] || SPEECH_LOCALE_MAP[code.slice(0, 2)] || 'en-IN';
}

/** Cancel any ongoing browser SpeechSynthesis playback. */
function stopSpeaking() {
    if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
    }
    isSpeakingVoice = false;
}

/** Pause or resume current SpeechSynthesis playback. */
function pauseOrResumeSpeech(btn) {
    if (!('speechSynthesis' in window)) return;
    if (window.speechSynthesis.paused) {
        window.speechSynthesis.resume();
        if (btn) btn.innerHTML = '<i class="fa-solid fa-pause"></i>';
    } else if (window.speechSynthesis.speaking) {
        window.speechSynthesis.pause();
        if (btn) btn.innerHTML = '<i class="fa-solid fa-play"></i>';
    }
}

/** Read `text` aloud using SpeechSynthesis; pauses mic during playback and resumes in continuous mode. */
function speakText(text, detectedLang) {
    if (!('speechSynthesis' in window) || !text) return;
    stopSpeaking();
    if (isListeningVoice && voiceRecognition) {
        try { voiceRecognition.stop(); } catch {}
    }

    const clean = text.replace(/[•|*`#]/g, ', ').replace(/https?:\/\/\S+/g, '').trim();
    if (!clean) return;

    const utter = new SpeechSynthesisUtterance(clean);
    const locale = getSpeechLocale(detectedLang);
    utter.lang = locale;
    utter.rate = 0.96;

    const voices = window.speechSynthesis.getVoices();
    const exact = voices.find(v => v.lang && v.lang.toLowerCase().startsWith(locale.toLowerCase().slice(0, 2)));
    if (exact) utter.voice = exact;

    utter.onstart = () => {
        isSpeakingVoice = true;
    };
    utter.onend = () => {
        isSpeakingVoice = false;
        if (continuousVoiceMode) {
            const panel = document.getElementById('chatbotPanel');
            if (panel && panel.classList.contains('open') && !panel.classList.contains('minimized')) {
                setTimeout(() => startVoiceRecognition(), 350);
            }
        }
    };
    utter.onerror = () => {
        isSpeakingVoice = false;
    };

    window.speechSynthesis.speak(utter);
}

/** Speak or repeat the text of the clicked bot message bubble. */
function speakMessageBtn(btn) {
    const msgEl = btn.closest('.chat-msg');
    if (!msgEl) return;
    const textEl = msgEl.querySelector('.chat-msg-text') || msgEl.querySelector('div');
    if (textEl) speakText(textEl.textContent);
}

/** Toggle automatic text-to-speech playback for HelpAI replies. */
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

/** Toggle Continuous Voice Conversation mode (hands-free auto-listen after AI replies). */
function toggleContinuousVoice() {
    continuousVoiceMode = !continuousVoiceMode;
    const btn = document.getElementById('chatbotHandsFreeBtn');
    if (btn) btn.classList.toggle('active', continuousVoiceMode);
    if (continuousVoiceMode) {
        setVoiceStatus('Continuous Voice Mode ON — Speak your question.');
        if (!isListeningVoice && !isSpeakingVoice) startVoiceRecognition();
    } else {
        setVoiceStatus('');
        if (isListeningVoice && voiceRecognition) voiceRecognition.stop();
    }
}

/** Show or hide the voice status banner inside the HelpAI widget. */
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

/** Start Web Speech API recognition with graceful permission and error handling. */
function startVoiceRecognition() {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    const micBtn = document.getElementById('chatbotMicBtn');
    const input = document.getElementById('chatbotInput');

    if (!SpeechRec) {
        setVoiceStatus('Voice input requires Chrome or Edge. You can still type your question.');
        return;
    }
    if (isListeningVoice) return;

    stopSpeaking();
    voiceRecognition = new SpeechRec();
    voiceRecognition.lang = getSpeechLocale();
    voiceRecognition.interimResults = false;
    voiceRecognition.maxAlternatives = 1;

    voiceRecognition.onstart = () => {
        isListeningVoice = true;
        if (micBtn) micBtn.classList.add('listening');
        setVoiceStatus(continuousVoiceMode ? 'Listening (Continuous Mode)... Tap mic to stop' : 'Listening... Speak your question now');
    };

    voiceRecognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript.trim();
        if (transcript && input) {
            input.value = transcript;
            sendChatbotMessage();
        }
    };

    voiceRecognition.onerror = (event) => {
        if (event && event.error === 'not-allowed') {
            continuousVoiceMode = false;
            const hf = document.getElementById('chatbotHandsFreeBtn');
            if (hf) hf.classList.remove('active');
            setVoiceStatus('Microphone permission denied. Please allow mic access or type below.');
        } else {
            setVoiceStatus('Could not hear clearly. Tap mic and try again.');
        }
        setTimeout(() => setVoiceStatus(''), 3200);
    };

    voiceRecognition.onend = () => {
        isListeningVoice = false;
        if (micBtn) micBtn.classList.remove('listening');
        if (!continuousVoiceMode) {
            setTimeout(() => setVoiceStatus(''), 600);
        }
    };

    try {
        voiceRecognition.start();
    } catch (e) {
        setVoiceStatus('Unable to start microphone. Please try again.');
    }
}

/** Toggle Push-to-Talk microphone listening on/off. */
function toggleVoiceInput() {
    if (isListeningVoice && voiceRecognition) {
        continuousVoiceMode = false;
        const hf = document.getElementById('chatbotHandsFreeBtn');
        if (hf) hf.classList.remove('active');
        voiceRecognition.stop();
        setVoiceStatus('');
        return;
    }
    startVoiceRecognition();
}

/** Minimize or restore the HelpAI chatbot panel. */
function minimizeChatbot() {
    const panel = document.getElementById('chatbotPanel');
    if (!panel) return;
    panel.classList.toggle('minimized');
}

/** Open or close the HelpAI chatbot drawer, loading conversation history on first open. */
function toggleChatbot() {
    const panel = document.getElementById('chatbotPanel');
    const input = document.getElementById('chatbotInput');
    if (!panel) return;
    panel.classList.remove('minimized');
    const isOpen = panel.classList.toggle('open');
    if (isOpen) {
        if (!helpaiHistoryLoaded) loadChatbotHistory();
        if (input) setTimeout(() => input.focus(), 60);
    } else {
        stopSpeaking();
        continuousVoiceMode = false;
        const hf = document.getElementById('chatbotHandsFreeBtn');
        if (hf) hf.classList.remove('active');
        if (isListeningVoice && voiceRecognition) voiceRecognition.stop();
    }
}

/** Render a single assistant message bubble with voice controls, feedback buttons, sources, and scheme pills. */
function appendBotMessage(box, data) {
    const botDiv = document.createElement('div');
    botDiv.className = 'chat-msg bot';

    const replyText = document.createElement('div');
    replyText.className = 'chat-msg-text';
    replyText.style.whiteSpace = 'pre-line';
    replyText.textContent = data.reply;
    botDiv.appendChild(replyText);

    const ctrlRow = document.createElement('div');
    ctrlRow.className = 'chat-msg-controls';

    const speakBtn = document.createElement('button');
    speakBtn.type = 'button';
    speakBtn.className = 'chat-speak-btn';
    speakBtn.title = 'Listen / Repeat';
    speakBtn.innerHTML = '<i class="fa-solid fa-volume-high"></i> Listen';
    speakBtn.onclick = () => speakText(data.reply, data.detected_lang);
    ctrlRow.appendChild(speakBtn);

    const pauseBtn = document.createElement('button');
    pauseBtn.type = 'button';
    pauseBtn.className = 'chat-speak-btn';
    pauseBtn.title = 'Play / Pause';
    pauseBtn.innerHTML = '<i class="fa-solid fa-pause"></i>';
    pauseBtn.onclick = () => pauseOrResumeSpeech(pauseBtn);
    ctrlRow.appendChild(pauseBtn);

    const stopBtn = document.createElement('button');
    stopBtn.type = 'button';
    stopBtn.className = 'chat-speak-btn';
    stopBtn.title = 'Stop Voice';
    stopBtn.innerHTML = '<i class="fa-solid fa-stop"></i>';
    stopBtn.onclick = () => stopSpeaking();
    ctrlRow.appendChild(stopBtn);

    if (data.message_id) {
        const upBtn = document.createElement('button');
        upBtn.type = 'button';
        upBtn.className = 'chat-feedback-btn';
        upBtn.title = 'Helpful';
        upBtn.innerHTML = '<i class="fa-regular fa-thumbs-up"></i>';
        upBtn.onclick = () => sendChatFeedback(data.message_id, 'helpful', upBtn, downBtn);

        const downBtn = document.createElement('button');
        downBtn.type = 'button';
        downBtn.className = 'chat-feedback-btn';
        downBtn.title = 'Not Helpful';
        downBtn.innerHTML = '<i class="fa-regular fa-thumbs-down"></i>';
        downBtn.onclick = () => sendChatFeedback(data.message_id, 'not_helpful', upBtn, downBtn);

        ctrlRow.appendChild(upBtn);
        ctrlRow.appendChild(downBtn);
    }
    botDiv.appendChild(ctrlRow);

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

    if (data.sources && data.sources.length) {
        const srcWrap = document.createElement('div');
        srcWrap.className = 'chat-sources-row';
        srcWrap.innerHTML = '<span class="chat-sources-label"><i class="fa-solid fa-shield-check"></i> Sources:</span> ' +
            data.sources.map(src => `<span class="chat-source-tag">${src.title}</span>`).join(' ');
        botDiv.appendChild(srcWrap);
    }

    box.appendChild(botDiv);
    box.scrollTop = box.scrollHeight;
}

/** Load persisted HelpAI conversation history from `/api/chatbot/history/`. */
async function loadChatbotHistory() {
    helpaiHistoryLoaded = true;
    const box = document.getElementById('chatbotMessages');
    if (!box) return;
    try {
        const res = await fetch('/api/chatbot/history/');
        const data = await res.json();
        if (data.session_id) {
            helpaiSessionId = data.session_id;
            localStorage.setItem('pc_helpai_session', helpaiSessionId);
        }
        if (data.messages && data.messages.length) {
            chatHistory = [];
            data.messages.forEach(m => {
                chatHistory.push({ role: m.role, content: m.content });
                if (m.role === 'user') {
                    const uDiv = document.createElement('div');
                    uDiv.className = 'chat-msg user';
                    uDiv.textContent = m.content;
                    box.appendChild(uDiv);
                } else {
                    appendBotMessage(box, {
                        reply: m.content,
                        message_id: m.id,
                        detected_lang: m.detected_lang,
                        sources: m.sources || [],
                        schemes: [],
                    });
                }
            });
            box.scrollTop = box.scrollHeight;
        }
    } catch (e) {
        console.error('History load error', e);
    }
}

/** Clear conversation history in the UI and backend session. */
async function clearChatbotHistory() {
    stopSpeaking();
    chatHistory = [];
    const box = document.getElementById('chatbotMessages');
    if (box) {
        const firstWelcome = box.querySelector('.chat-msg.bot');
        box.innerHTML = '';
        if (firstWelcome) box.appendChild(firstWelcome);
    }
    try {
        await fetch('/api/chatbot/history/?clear=1', { method: 'POST' });
    } catch (e) {
        console.error('Clear chat error', e);
    }
}

/** Submit helpful / not_helpful rating to `/api/chatbot/feedback/`. */
async function sendChatFeedback(messageId, rating, upBtn, downBtn) {
    try {
        await fetch('/api/chatbot/feedback/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message_id: messageId, rating })
        });
        if (upBtn) upBtn.classList.toggle('active', rating === 'helpful');
        if (downBtn) downBtn.classList.toggle('active', rating === 'not_helpful');
    } catch (e) {
        console.error('Feedback error', e);
    }
}

/** Populate the chatbot input with a quick-chip question and send it immediately. */
function askChatbotQuick(question) {
    const input = document.getElementById('chatbotInput');
    if (!input) return;
    input.value = question;
    sendChatbotMessage();
}

/** Send user message + preferences + recent chat history to `/api/chatbot/` and render the response. */
async function sendChatbotMessage(event) {
    if (event) event.preventDefault();
    const input = document.getElementById('chatbotInput');
    const box = document.getElementById('chatbotMessages');
    if (!input || !box) return;

    const text = input.value.trim();
    if (!text) return;

    const modeSel = document.getElementById('chatbotModeSelect');
    const langSel = document.getElementById('chatbotLangSelect');
    const responseMode = modeSel ? modeSel.value : 'auto';
    const chatLang = langSel ? langSel.value : 'auto';

    const userDiv = document.createElement('div');
    userDiv.className = 'chat-msg user';
    userDiv.textContent = text;
    box.appendChild(userDiv);
    input.value = '';

    // Show AI thinking indicator
    const typingDiv = document.createElement('div');
    typingDiv.className = 'chat-msg bot chat-typing';
    typingDiv.innerHTML = '<span class="typing-dots"><span></span><span></span><span></span></span> Thinking...';
    box.appendChild(typingDiv);
    box.scrollTop = box.scrollHeight;

    try {
        const res = await fetch('/api/chatbot/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message: text,
                history: chatHistory.slice(-8),
                response_mode: responseMode,
                chat_lang: chatLang,
                session_id: helpaiSessionId
            })
        });
        const data = await res.json();
        typingDiv.remove();

        if (data.session_id) {
            helpaiSessionId = data.session_id;
            localStorage.setItem('pc_helpai_session', helpaiSessionId);
        }

        chatHistory.push({ role: 'user', content: text });
        if (data.reply) {
            chatHistory.push({ role: 'assistant', content: data.reply });
        }

        appendBotMessage(box, data);

        if (voiceAutoSpeak && data.reply) {
            speakText(data.reply, data.detected_lang);
        }
    } catch (err) {
        typingDiv.remove();
        const errDiv = document.createElement('div');
        errDiv.className = 'chat-msg bot';
        errDiv.textContent = tStr('helpai_error', 'Sorry, I am unable to respond right now. Please try again.');
        box.appendChild(errDiv);
    }
}

// --- Section: Email Alert Subscription ---
/** Submit the email alert subscription form to `/api/subscribe/`. */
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
/** Render the homepage sector distribution bar chart using Chart.js. */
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
