/**
 * Homepage Other Policies Modal & Carousel Auto-Slide Controls
 */

function openOtherPoliciesModal() {
    const modal = document.getElementById('otherPoliciesModal');
    if (modal) modal.style.display = 'flex';
}

function closeOtherPoliciesModal() {
    const modal = document.getElementById('otherPoliciesModal');
    if (modal) modal.style.display = 'none';
}

function filterOtherPolicies(kind, btn) {
    document.querySelectorAll('.op-pill').forEach(b => b.classList.remove('active'));
    if (btn) btn.classList.add('active');
    document.querySelectorAll('.op-section').forEach(sec => {
        const type = sec.getAttribute('data-policy-section');
        sec.style.display = (kind === 'all' || kind === type) ? 'block' : 'none';
    });
}

let topPoliciesPaused = false;
function pauseTopPolicies(val) {
    topPoliciesPaused = val;
}

function scrollTopPolicies(dir) {
    const track = document.getElementById('topPoliciesCarousel');
    if (!track) return;
    const step = 260;
    if (dir > 0 && track.scrollLeft + track.clientWidth >= track.scrollWidth - 10) {
        track.scrollTo({ left: 0, behavior: 'smooth' });
    } else if (dir < 0 && track.scrollLeft <= 5) {
        track.scrollTo({ left: track.scrollWidth, behavior: 'smooth' });
    } else {
        track.scrollBy({ left: dir * step, behavior: 'smooth' });
    }
}

let popularSchemesPaused = false;
function pausePopularSchemes(val) {
    popularSchemesPaused = val;
}

function autoSlidePopular() {
    const track = document.getElementById('popularCarousel');
    if (!track || popularSchemesPaused) return;
    if (track.scrollLeft + track.clientWidth >= track.scrollWidth - 10) {
        track.scrollTo({ left: 0, behavior: 'smooth' });
    } else {
        track.scrollBy({ left: 260, behavior: 'smooth' });
    }
}

setInterval(function () {
    if (!topPoliciesPaused) {
        scrollTopPolicies(1);
    }
}, 3500);

setInterval(autoSlidePopular, 3800);

// --- Real-time Ticker, Alert Modal & Bell Count Polling ---
function escapeHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

async function refreshLiveUpdates() {
  try {
    const response = await fetch('/api/live-updates/');
    if (!response.ok) return;
    const data = await response.json();
    const updates = data.updates || [];

    // 1. Update Homepage Ticker
    const track = document.querySelector('.ticker-track');
    if (track && updates.length > 0) {
      const tickerHtml = updates.map((u) => `
        <a href="${escapeHtml(u.official_url)}" target="_blank" rel="noopener noreferrer" class="ticker-item">
          <span class="ticker-tag">${escapeHtml(u.level)}</span>
          <strong>${escapeHtml(u.title)}</strong> — ${escapeHtml(u.update_note)}
          <i class="fa-solid fa-arrow-up-right-from-square"></i>
        </a>
        <span class="ticker-sep">&bull;</span>
      `).join('');
      track.innerHTML = tickerHtml + tickerHtml;
    }

    // 2. Update Alert Modal List
    const alertsList = document.querySelector('#alertModal .alerts-list');
    if (alertsList) {
      const newBadgeText = alertsList.querySelector('.badge-update')?.textContent?.trim() || 'New Update';
      const detailsText = alertsList.querySelector('.btn-outline')?.textContent?.trim() || 'Details';

      if (updates.length === 0) {
        alertsList.innerHTML = '<div class="empty-state">No active alerts right now.</div>';
      } else {
        alertsList.innerHTML = updates.map((u) => {
          const badgeClass = u.level === 'Central' ? 'badge-central' : 'badge-state';
          return `
            <div class="alert-item">
              <div class="alert-item-main">
                <div class="badge-row" style="margin-bottom:4px;">
                  <span class="badge ${badgeClass}">${escapeHtml(u.level_display)}</span>
                  <span class="badge badge-update">${escapeHtml(newBadgeText)}</span>
                </div>
                <h4>${escapeHtml(u.title)}</h4>
                <p>${escapeHtml(u.update_note)}</p>
              </div>
              <div class="card-actions">
                <a class="btn btn-outline btn-sm" href="/scheme/${u.id}/">${escapeHtml(detailsText)}</a>
                <a class="btn btn-primary btn-sm" href="${escapeHtml(u.official_url)}" target="_blank" rel="noopener noreferrer">
                  Official <i class="fa-solid fa-arrow-up-right-from-square"></i>
                </a>
              </div>
            </div>
          `;
        }).join('');
      }
    }

    // 3. Update Bell Count (Navbar + Modal Heading)
    const navBellBtn = document.querySelector('button[onclick*="alertModal"]');
    if (navBellBtn) {
      navBellBtn.innerHTML = navBellBtn.innerHTML.replace(/\(\d+\)/, `(${data.count})`);
    }
    const modalHeading = document.querySelector('#alertModal h3');
    if (modalHeading) {
      modalHeading.innerHTML = modalHeading.innerHTML.replace(/\(\d+\)/, `(${data.count})`);
    }
  } catch (err) {
    console.error('Live updates error:', err);
  }
}

document.addEventListener('DOMContentLoaded', () => {
  refreshLiveUpdates();
  setInterval(refreshLiveUpdates, 10000);
});