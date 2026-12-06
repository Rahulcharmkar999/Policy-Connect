/**
 * Citizen Single Sign-On (Sign In / Sign Up) tab & method toggle.
 */

function setLoginMethod(method, btn) {
    document.querySelectorAll('.sso-method-tab').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    const input = document.getElementById('ssoIdentifier');
    if (method === 'mobile') input.placeholder = 'Mobile*';
    else if (method === 'username') input.placeholder = 'Username*';
    else input.placeholder = 'Email*';
    input.focus();
}

function switchAuthMode(mode) {
    const signIn = document.getElementById('signInPanel');
    const signUp = document.getElementById('signUpPanel');
    if (mode === 'signup') {
        signIn.style.display = 'none';
        signUp.style.display = 'block';
    } else {
        signUp.style.display = 'none';
        signIn.style.display = 'block';
    }
}
