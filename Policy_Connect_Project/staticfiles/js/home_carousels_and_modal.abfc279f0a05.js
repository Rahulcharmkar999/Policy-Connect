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
