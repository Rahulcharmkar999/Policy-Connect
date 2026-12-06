/**
 * Global Internationalization (i18n), Accessibility Controls & UI Dropdowns/Modals
 */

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

function closeModal(id) {
    const el = document.getElementById(id);
    if (el) el.classList.remove('open');
}

document.addEventListener('click', () => {
    document.querySelectorAll('.dropdown-menu.open').forEach(menu => {
        menu.classList.remove('open');
    });
});

document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        closeModal('globalSearchModal');
        closeModal('alertModal');
    }
});

document.addEventListener('DOMContentLoaded', () => {
    loadI18nData();
    const savedScale = localStorage.getItem('pc_font_scale');
    if (savedScale) {
        document.documentElement.style.setProperty('--font-scale', savedScale);
    }
    if (localStorage.getItem('pc_high_contrast') === '1') {
        document.body.classList.add('high-contrast');
    }
    if (typeof fetchSchemes === 'function' && document.getElementById('schemeList')) {
        fetchSchemes();
    }
    if (typeof initHeroSlider === 'function') initHeroSlider();
    if (typeof initPopularDots === 'function') initPopularDots();
    if (typeof initCategoryDots === 'function') initCategoryDots();
    if (typeof renderAnalyticsChart === 'function') renderAnalyticsChart();
});
