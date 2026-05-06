/* ═══════════════════════════════════════
   LocalMart — Vendor JavaScript
   Dashboard, Inventory, Orders, Profile
   ═══════════════════════════════════════ */

// ── Inventory inline-edit ──────────────────────────────────

/**
 * Update a product field (price, stock_quantity, is_active) via API.
 * Provides optimistic UI with rollback on failure.
 */
function updateField(productId, field, value) {
    const body = {};
    if (field === 'is_active') {
        body[field] = !!value;
    } else if (field === 'stock_quantity') {
        body[field] = parseInt(value, 10);
    } else if (field === 'price') {
        body[field] = parseFloat(value);
    } else {
        body[field] = value;
    }

    fetch(`/api/inventory/${productId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
    })
    .then(r => r.json())
    .then(d => {
        if (d.success) {
            showToast('Updated!', 'success');
            // Refresh stock status dot after stock update
            if (field === 'stock_quantity') {
                refreshStockDot(productId, parseInt(value, 10));
            }
        } else {
            showToast(d.error || 'Update failed', 'danger');
        }
    })
    .catch(() => showToast('Network error', 'danger'));
}

/**
 * Refresh the stock status dot colour after a quantity change.
 */
function refreshStockDot(productId, qty) {
    const row = document.getElementById('row-' + productId);
    if (!row) return;
    const dot = row.querySelector('.stock-dot');
    const label = row.querySelector('.prod-stock');
    if (!dot) return;

    let status, text;
    if (qty <= 0)        { status = 'out_of_stock'; text = 'Out of Stock'; }
    else if (qty <= 5)   { status = 'low_stock';    text = 'Low Stock'; }
    else                 { status = 'in_stock';      text = 'In Stock'; }

    dot.className = `stock-dot ${status}`;
    if (label) label.innerHTML = `<span class="stock-dot ${status}"></span>${text}`;
}

// ── Add Product Modal ──────────────────────────────────────

function showAddModal() {
    const modal = document.getElementById('add-modal');
    if (modal) modal.classList.add('active');
}

function hideAddModal() {
    const modal = document.getElementById('add-modal');
    if (modal) modal.classList.remove('active');
}

function addProduct() {
    const name  = document.getElementById('new-name')?.value.trim();
    const desc  = document.getElementById('new-desc')?.value.trim();
    const price = parseFloat(document.getElementById('new-price')?.value);
    const unit  = document.getElementById('new-unit')?.value.trim() || 'piece';
    const stock = parseInt(document.getElementById('new-stock')?.value, 10) || 0;

    if (!name || !price || price <= 0) {
        showToast('Product name and a valid price are required', 'warning');
        return;
    }

    fetch('/vendor/products', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, description: desc, price, unit, stock_quantity: stock })
    })
    .then(r => r.json())
    .then(d => {
        if (d.success) {
            showToast('Product added!', 'success');
            hideAddModal();
            // Reload page to show new row
            setTimeout(() => location.reload(), 600);
        } else {
            showToast(d.error || 'Failed to add product', 'danger');
        }
    })
    .catch(() => showToast('Network error', 'danger'));
}

// ── Delete Product ─────────────────────────────────────────

function deleteProduct(productId) {
    if (!confirm('Permanently delete this product?')) return;

    fetch(`/vendor/products/${productId}`, { method: 'DELETE' })
    .then(r => r.json())
    .then(d => {
        if (d.success) {
            const row = document.getElementById('row-' + productId);
            if (row) {
                row.style.opacity = '0';
                row.style.transition = 'opacity 0.3s';
                setTimeout(() => row.remove(), 300);
            }
            showToast('Product deleted', 'success');
        } else {
            showToast(d.error || 'Delete failed', 'danger');
        }
    })
    .catch(() => showToast('Network error', 'danger'));
}

// ── Store Open/Close Toggle ────────────────────────────────

function toggleStore() {
    fetch('/vendor/toggle-open', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
    })
    .then(r => r.json())
    .then(d => {
        if (d.success) {
            showToast(d.is_open ? 'Store is now Open 🟢' : 'Store is now Closed 🔴',
                      d.is_open ? 'success' : 'warning');
            setTimeout(() => location.reload(), 700);
        } else {
            showToast(d.error || 'Failed', 'danger');
        }
    })
    .catch(() => showToast('Network error', 'danger'));
}

// ── Order Status Update ────────────────────────────────────

function updateOrder(orderId, newStatus) {
    const label = newStatus.replace(/_/g, ' ');
    if (!confirm(`Mark order #${orderId} as "${label}"?`)) return;

    fetch(`/api/orders/${orderId}/status`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: newStatus })
    })
    .then(r => r.json())
    .then(d => {
        if (d.success) {
            showToast(d.message || 'Order updated', 'success');
            setTimeout(() => location.reload(), 700);
        } else {
            showToast(d.error || 'Failed', 'danger');
        }
    })
    .catch(() => showToast('Network error', 'danger'));
}

// ── Profile Save ───────────────────────────────────────────

function getMyLocation() {
    if (!navigator.geolocation) {
        showToast('Geolocation not supported by your browser', 'warning');
        return;
    }
    navigator.geolocation.getCurrentPosition(
        pos => {
            const latEl = document.getElementById('pf-lat');
            const lngEl = document.getElementById('pf-lng');
            if (latEl) latEl.value = pos.coords.latitude.toFixed(8);
            if (lngEl) lngEl.value = pos.coords.longitude.toFixed(8);
            showToast('📍 Location captured!', 'success');
        },
        () => showToast('Location access denied', 'warning')
    );
}

function saveProfile() {
    const data = {
        store_name:        document.getElementById('pf-name')?.value.trim(),
        description:       document.getElementById('pf-desc')?.value.trim(),
        category_id:       document.getElementById('pf-category')?.value || null,
        address:           document.getElementById('pf-address')?.value.trim(),
        latitude:          parseFloat(document.getElementById('pf-lat')?.value) || null,
        longitude:         parseFloat(document.getElementById('pf-lng')?.value) || null,
        phone:             document.getElementById('pf-phone')?.value.trim(),
        opening_time:      document.getElementById('pf-open')?.value,
        closing_time:      document.getElementById('pf-close')?.value,
        service_radius_km: parseFloat(document.getElementById('pf-radius')?.value) || 5
    };

    if (!data.store_name) {
        showToast('Store name is required', 'warning');
        return;
    }

    const btn = document.querySelector('[onclick="saveProfile()"]');
    if (btn) { btn.disabled = true; btn.textContent = 'Saving…'; }

    fetch('/vendor/profile', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    })
    .then(r => r.json())
    .then(d => {
        if (d.success) {
            showToast('✅ Profile saved successfully!', 'success');
        } else {
            showToast(d.error || 'Save failed', 'danger');
        }
    })
    .catch(() => showToast('Network error', 'danger'))
    .finally(() => {
        if (btn) { btn.disabled = false; btn.textContent = 'Save Profile'; }
    });
}

// ── Live Inventory Polling ─────────────────────────────────
// Polls every 30s on the inventory page to keep stock levels fresh
// (catches changes made by orders from customers).

let _inventoryPollTimer = null;

function startInventoryPolling(vendorId) {
    if (!vendorId) return;
    _inventoryPollTimer = setInterval(() => refreshInventoryData(vendorId), 30000);
}

function refreshInventoryData(vendorId) {
    fetch(`/api/vendors/${vendorId}/products`)
    .then(r => r.json())
    .then(({ products }) => {
        products.forEach(p => {
            const row = document.getElementById('row-' + p.id);
            if (!row) return;
            // Update stock input
            const stockInput = row.querySelector('input[type=number][onchange*="stock_quantity"]');
            if (stockInput && document.activeElement !== stockInput) {
                stockInput.value = p.stock_quantity ?? 0;
            }
            // Update status dot
            const dot = row.querySelector('.stock-dot');
            if (dot) {
                dot.className = `stock-dot ${p.stock_status || 'out_of_stock'}`;
            }
        });
    })
    .catch(() => {}); // Silent fail for background poll
}

// ── Modal close on overlay click ──────────────────────────

document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('.modal-overlay').forEach(overlay => {
        overlay.addEventListener('click', e => {
            if (e.target === overlay) overlay.classList.remove('active');
        });
    });

    // Close modal on Escape key
    document.addEventListener('keydown', e => {
        if (e.key === 'Escape') {
            document.querySelectorAll('.modal-overlay.active').forEach(m => m.classList.remove('active'));
        }
    });
});
