/* ═══════════════════════════════════════
   LocalMart — Shared JavaScript Utilities
   ═══════════════════════════════════════ */

// ── Toast Notifications ──
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;
    const colors = {
        success: 'rgba(34,197,94,0.15); border:1px solid rgba(34,197,94,0.3); color:#22c55e',
        danger: 'rgba(239,68,68,0.15); border:1px solid rgba(239,68,68,0.3); color:#ef4444',
        warning: 'rgba(245,158,11,0.15); border:1px solid rgba(245,158,11,0.3); color:#f59e0b',
        info: 'rgba(6,182,212,0.15); border:1px solid rgba(6,182,212,0.3); color:#06b6d4'
    };
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.style.cssText = `background:${colors[type] || colors.info}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => { toast.style.opacity = '0'; setTimeout(() => toast.remove(), 300); }, 3500);
}

// ── Fetch Helper ──
async function api(url, options = {}) {
    try {
        const res = await fetch(url, {
            headers: { 'Content-Type': 'application/json', ...options.headers },
            ...options
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'Request failed');
        return data;
    } catch (err) {
        showToast(err.message, 'danger');
        throw err;
    }
}

// ── Format Currency ──
function formatCurrency(amount) {
    return '₹' + parseFloat(amount).toFixed(2);
}

// ── Time Ago ──
function timeAgo(dateStr) {
    const diff = Date.now() - new Date(dateStr).getTime();
    const mins = Math.floor(diff / 60000);
    if (mins < 1) return 'Just now';
    if (mins < 60) return mins + 'm ago';
    const hrs = Math.floor(mins / 60);
    if (hrs < 24) return hrs + 'h ago';
    return Math.floor(hrs / 24) + 'd ago';
}

// ── Status Badge HTML ──
function statusBadge(status) {
    const map = { pending: 'warning', confirmed: 'info', in_progress: 'primary', completed: 'success', cancelled: 'danger', approved: 'success', suspended: 'danger', rejected: 'danger' };
    const label = status.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
    return `<span class="badge badge-${map[status] || 'muted'}">${label}</span>`;
}
