async function loginUser() {
    const username = (document.getElementById('loginUsername')?.value || '').trim();
    const password = (document.getElementById('loginPassword')?.value || '').trim();
    const msg = document.getElementById('authMsg');
    if (msg) msg.innerHTML = '';

    if (!username || !password) {
        if (msg) msg.innerHTML = '<div class="error">请输入用户名和密码</div>';
        return;
    }

    try {
        const response = await fetch('/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'same-origin',
            body: JSON.stringify({ username, password })
        });
        const data = await response.json();
        if (!response.ok || data.error) {
            if (msg) msg.innerHTML = `<div class="error">${data.error || '登录失败'}</div>`;
            return;
        }
        window.location.href = '/';
    } catch (e) {
        if (msg) msg.innerHTML = `<div class="error">登录失败：${e.message}</div>`;
    }
}

async function registerUser() {
    const username = (document.getElementById('registerUsername')?.value || '').trim();
    const password = (document.getElementById('registerPassword')?.value || '').trim();
    const msg = document.getElementById('authMsg');
    if (msg) msg.innerHTML = '';

    if (!username || !password) {
        if (msg) msg.innerHTML = '<div class="error">请输入用户名和密码</div>';
        return;
    }

    try {
        const response = await fetch('/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'same-origin',
            body: JSON.stringify({ username, password })
        });
        const data = await response.json();
        if (!response.ok || data.error) {
            if (msg) msg.innerHTML = `<div class="error">${data.error || '注册失败'}</div>`;
            return;
        }
        window.location.href = '/';
    } catch (e) {
        if (msg) msg.innerHTML = `<div class="error">注册失败：${e.message}</div>`;
    }
}

document.addEventListener('DOMContentLoaded', async () => {
    try {
        const response = await fetch('/me', { credentials: 'same-origin' });
        const data = await response.json();
        if (data.logged_in) {
            window.location.href = '/';
        }
    } catch (e) {
    }
});
