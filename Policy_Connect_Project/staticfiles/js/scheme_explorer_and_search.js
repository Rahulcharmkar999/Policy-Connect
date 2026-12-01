/**
 * Scheme Explorer Filters, Category Search, Global Search Modal,
 * Email Alert Subscription, and Sector Analytics Chart
 */

let activeCategorySlug = 'all';
let activeCategoryName = 'All Government Schemes & Policies';
let activeCategoryCount = 5808;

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

function renderAnalyticsChart() {
    const ctx = document.getElementById('schemeChart');
    if (!ctx || typeof Chart === 'undefined') return;
    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: [
                'Social (1734)', 'Education (1427)', 'Agriculture (963)',
                'Business (960)', 'Health (335)', 'Transport (150)',
                'Governance (112)', 'Defence (85)', 'Passport (42)'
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
