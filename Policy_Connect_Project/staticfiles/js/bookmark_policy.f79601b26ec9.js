/**
 * Bookmark / Save Policy Toggle Script
 * Handles CSRF cookie reading and toggling saved schemes via /api/toggle-save/.
 */

function getCsrfCookie(name) {
    const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'));
    return match ? decodeURIComponent(match[2]) : '';
}

async function toggleSavePolicy(schemeId, btn) {
    try {
        const res = await fetch(`/api/toggle-save/${schemeId}/`, {
            method: 'POST',
            headers: { 'X-CSRFToken': getCsrfCookie('csrftoken') }
        });
        const data = await res.json();
        if (res.status === 401 && data.login_required) {
            window.location.href = data.login_url || '/login/';
            return;
        }
        if (data.ok && btn) {
            if (data.saved) {
                btn.classList.add('saved-active');
                btn.innerHTML = `<i class="fa-solid fa-bookmark"></i> ${tStr('saved_policy', 'Saved')}`;
            } else {
                btn.classList.remove('saved-active');
                btn.innerHTML = `<i class="fa-regular fa-bookmark"></i> ${tStr('save_policy', 'Save Policy')}`;
            }
        }
    } catch (err) {
        console.error('Bookmark toggle failed', err);
    }
}
