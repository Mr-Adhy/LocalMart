/* ═══════════════════════════════════════
   LocalMart — Admin JavaScript
   Dashboard stats, vendor management
   ═══════════════════════════════════════ */

function loadAdminStats() {
    fetch('/api/admin/stats')
        .then(r => r.json())
        .then(stats => {
            const grid = document.getElementById('stats-grid');
            const loading = document.getElementById('stats-loading');
            if (loading) loading.style.display = 'none';
            if (grid) {
                grid.style.display = 'grid';
                grid.innerHTML = `
                    <div class="card stat-card"><div class="stat-icon">🏪</div><div class="stat-value">${stats.approved_vendors}</div><div class="stat-label">Active Vendors</div></div>
                    <div class="card stat-card"><div class="stat-icon">⏳</div><div class="stat-value" style="-webkit-text-fill-color:var(--warning)">${stats.pending_vendors}</div><div class="stat-label">Pending</div></div>
                    <div class="card stat-card"><div class="stat-icon">👥</div><div class="stat-value">${stats.total_customers}</div><div class="stat-label">Customers</div></div>
                    <div class="card stat-card"><div class="stat-icon">📦</div><div class="stat-value">${stats.total_orders}</div><div class="stat-label">Total Orders</div></div>
                    <div class="card stat-card"><div class="stat-icon">📋</div><div class="stat-value" style="-webkit-text-fill-color:var(--info)">${stats.orders_today}</div><div class="stat-label">Today</div></div>
                    <div class="card stat-card"><div class="stat-icon">💰</div><div class="stat-value" style="-webkit-text-fill-color:var(--success)">₹${stats.total_revenue.toFixed(0)}</div><div class="stat-label">Revenue</div></div>
                `;
            }
            // Recent orders
            const ordersCard = document.getElementById('recent-orders-card');
            const ordersBody = document.getElementById('recent-orders-body');
            if (stats.recent_orders && stats.recent_orders.length && ordersCard && ordersBody) {
                ordersCard.style.display = 'block';
                ordersBody.innerHTML = stats.recent_orders.map(o => {
                    const map = {pending:'warning',confirmed:'info',in_progress:'primary',completed:'success',cancelled:'danger'};
                    return `<tr>
                        <td><strong>#${o.id}</strong></td>
                        <td>${o.customer_name}</td>
                        <td>${o.store_name}</td>
                        <td style="font-weight:600">₹${o.total_amount.toFixed(2)}</td>
                        <td><span class="badge badge-${map[o.status]||'muted'}">${o.status.replace(/_/g,' ')}</span></td>
                        <td style="font-size:.85rem;color:var(--text-muted)">${o.created_at.substring(0,16)}</td>
                    </tr>`;
                }).join('');
            }
        });
}

function loadVendors() {
    const status = document.getElementById('status-filter')?.value || '';
    const loading = document.getElementById('vendors-loading');
    const card = document.getElementById('vendors-card');
    const body = document.getElementById('vendors-body');

    if (loading) loading.style.display = 'block';
    if (card) card.style.display = 'none';

    fetch(`/api/admin/vendors?status=${status}`)
        .then(r => r.json())
        .then(data => {
            if (loading) loading.style.display = 'none';
            if (card) card.style.display = 'block';
            if (body) {
                body.innerHTML = data.vendors.map(v => {
                    const map = {pending:'warning',approved:'success',suspended:'danger',rejected:'danger'};
                    let actions = '';
                    if (v.status === 'pending') actions = `<button class="btn btn-success btn-sm" onclick="setVendorStatus(${v.id},'approved')">Approve</button> <button class="btn btn-danger btn-sm" onclick="setVendorStatus(${v.id},'rejected')">Reject</button>`;
                    else if (v.status === 'approved') actions = `<button class="btn btn-warning btn-sm" onclick="setVendorStatus(${v.id},'suspended')">Suspend</button>`;
                    else if (v.status === 'suspended') actions = `<button class="btn btn-success btn-sm" onclick="setVendorStatus(${v.id},'approved')">Reactivate</button>`;
                    return `<tr>
                        <td><strong>${v.store_name}</strong></td>
                        <td>${v.category_name || '-'}</td>
                        <td style="font-size:.85rem">${v.email}</td>
                        <td>⭐ ${v.rating || '0.0'}</td>
                        <td>${v.total_orders || 0}</td>
                        <td><span class="badge badge-${map[v.status]||'muted'}">${v.status}</span></td>
                        <td>${actions}</td>
                    </tr>`;
                }).join('');
            }
        });
}

function setVendorStatus(id, status) {
    if (!confirm(`Set vendor status to "${status}"?`)) return;
    fetch(`/api/admin/vendors/${id}/status`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status })
    })
    .then(r => r.json())
    .then(d => {
        if (d.success) { showToast(d.message, 'success'); loadVendors(); }
        else showToast(d.error, 'danger');
    });
}
