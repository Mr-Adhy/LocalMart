/* ═══════════════════════════════════════
   LocalMart — Customer JavaScript
   Geolocation, vendor search, product loading
   ═══════════════════════════════════════ */

window._userLat = null;
window._userLng = null;
let _pollTimer = null;

// ── Geolocation ──
function requestLocation(autoLoad = true) {
    const statusEl = document.getElementById('location-status');
    if (!navigator.geolocation) {
        if (statusEl) statusEl.textContent = '⚠️ Geolocation not supported. Showing all vendors.';
        if (autoLoad) loadNearbyVendors(12.9716, 77.5946); // Default: Bangalore
        return;
    }
    if (statusEl) statusEl.textContent = '📍 Detecting your location...';

    navigator.geolocation.getCurrentPosition(
        pos => {
            window._userLat = pos.coords.latitude;
            window._userLng = pos.coords.longitude;
            if (statusEl) statusEl.textContent = `📍 Location found (${pos.coords.latitude.toFixed(4)}, ${pos.coords.longitude.toFixed(4)})`;
            if (autoLoad) loadNearbyVendors(pos.coords.latitude, pos.coords.longitude);
        },
        () => {
            if (statusEl) statusEl.textContent = '📍 Using default location (Bangalore). Allow location for better results.';
            window._userLat = 12.9716;
            window._userLng = 77.5946;
            if (autoLoad) loadNearbyVendors(12.9716, 77.5946);
        },
        { timeout: 8000, maximumAge: 300000 }
    );
}

// ── Load Nearby Vendors ──
function loadNearbyVendors(lat, lng, category = '') {
    const listEl = document.getElementById('vendor-list');
    const loadEl = document.getElementById('vendors-loading');
    const emptyEl = document.getElementById('vendors-empty');
    const countEl = document.getElementById('vendor-count');

    let url = `/api/vendors/nearby?lat=${lat}&lng=${lng}&radius=50`;
    if (category) url += `&category=${category}`;

    fetch(url)
        .then(r => r.json())
        .then(data => {
            if (loadEl) loadEl.style.display = 'none';
            if (!data.vendors.length) {
                if (listEl) listEl.style.display = 'none';
                if (emptyEl) emptyEl.style.display = 'block';
                if (countEl) countEl.textContent = '0 found';
                return;
            }
            if (emptyEl) emptyEl.style.display = 'none';
            if (countEl) countEl.textContent = data.count + ' found';
            if (listEl) {
                listEl.style.display = 'grid';
                listEl.innerHTML = data.vendors.map(v => vendorCardHTML(v)).join('');
            }
        })
        .catch(() => {
            if (loadEl) loadEl.style.display = 'none';
            if (emptyEl) { emptyEl.style.display = 'block'; emptyEl.querySelector('p').textContent = 'Error loading vendors'; }
        });
}

// ── Search Vendors ──
function searchVendors(q, category) {
    const lat = window._userLat || 12.9716;
    const lng = window._userLng || 77.5946;
    const listEl = document.getElementById('vendor-list');
    const loadEl = document.getElementById('search-loading');
    const emptyEl = document.getElementById('search-empty');
    const countEl = document.getElementById('result-count');
    const prodEl = document.getElementById('product-results');

    if (loadEl) loadEl.style.display = 'block';

    let url = `/api/vendors/nearby?lat=${lat}&lng=${lng}&radius=50`;
    if (q) url += `&q=${encodeURIComponent(q)}`;
    if (category) url += `&category=${category}`;

    fetch(url)
        .then(r => r.json())
        .then(data => {
            if (loadEl) loadEl.style.display = 'none';
            if (countEl) countEl.textContent = data.count + ' vendors found';
            if (listEl) listEl.innerHTML = data.vendors.map(v => vendorCardHTML(v)).join('');
            if (!data.vendors.length && emptyEl) emptyEl.style.display = 'block';
            else if (emptyEl) emptyEl.style.display = 'none';
        });

    // Also search products
    if (q && prodEl) {
        fetch(`/api/search?q=${encodeURIComponent(q)}`)
            .then(r => r.json())
            .then(data => {
                if (data.products.length) {
                    prodEl.innerHTML = `<h2 style="font-size:1.2rem;margin-bottom:16px">🛍️ Products matching "${q}"</h2>
                    <div class="card" style="padding:0">${data.products.map(p => `
                        <div class="product-item" onclick="window.location='/vendor/${p.vendor_id}'" style="cursor:pointer">
                            <div class="prod-info"><div class="prod-name">${p.name}</div><div class="prod-desc">${p.store_name}</div></div>
                            <div class="prod-price">₹${parseFloat(p.price).toFixed(2)}</div>
                            <div class="prod-stock"><span class="stock-dot ${p.stock_status || 'out_of_stock'}"></span>${(p.stock_status || 'out_of_stock').replace(/_/g,' ')}</div>
                        </div>`).join('')}</div>`;
                }
            });
    }
}

// ── Vendor Card HTML ──
function vendorCardHTML(v) {
    return `
    <a href="/vendor/${v.id}" class="card vendor-card" style="text-decoration:none;color:inherit">
        <div class="vendor-img">${v.category_icon || '🏪'}</div>
        <div class="vendor-info">
            <div class="vendor-name">${v.store_name}</div>
            <div style="font-size:.85rem;color:var(--text-secondary)">${v.description ? v.description.substring(0, 80) + '...' : ''}</div>
            <div class="vendor-meta">
                <span>⭐ ${v.rating || '0.0'}</span>
                <span>📦 ${v.total_orders || 0} orders</span>
                ${v.distance_km !== undefined ? `<span class="distance">📍 ${v.distance_km} km</span>` : ''}
                ${v.is_open ? '<span class="badge badge-success" style="font-size:.7rem">Open</span>' : '<span class="badge badge-danger" style="font-size:.7rem">Closed</span>'}
            </div>
        </div>
    </a>`;
}

// ── Load Products for Vendor Detail ──
function loadProducts(vendorId) {
    const listEl = document.getElementById('product-list');
    const loadEl = document.getElementById('products-loading');
    const countEl = document.getElementById('product-count');

    fetch(`/api/vendors/${vendorId}/products`)
        .then(r => r.json())
        .then(data => {
            if (loadEl) loadEl.style.display = 'none';
            if (countEl) countEl.textContent = data.count + ' items';
            if (listEl) {
                listEl.style.display = 'block';
                if (!data.products.length) {
                    listEl.innerHTML = '<div class="empty-state" style="padding:30px"><p>No products available</p></div>';
                    return;
                }
                listEl.innerHTML = data.products.map(p => `
                    <div class="product-item">
                        <div class="prod-info">
                            <div class="prod-name">${p.name}</div>
                            <div class="prod-desc">${p.description || ''} · ${p.unit}</div>
                        </div>
                        <div class="prod-price">₹${parseFloat(p.price).toFixed(2)}</div>
                        <div class="prod-stock"><span class="stock-dot ${p.stock_status || 'out_of_stock'}"></span>${p.stock_quantity || 0} left</div>
                        <div class="prod-actions" style="margin-left:12px">
                            ${p.stock_status !== 'out_of_stock' ? `
                            <button class="btn btn-secondary btn-sm btn-icon" onclick="removeFromCart(${p.id})">−</button>
                            <span class="qty-display" data-pid="${p.id}" style="min-width:24px;text-align:center;font-weight:600">0</span>
                            <button class="btn btn-primary btn-sm btn-icon" onclick="addToCart(${p.id},'${p.name.replace(/'/g,"\\'")}',${p.price})">+</button>
                            ` : '<span class="badge badge-danger">Sold Out</span>'}
                        </div>
                    </div>`).join('');
            }
        });

    // Auto-refresh every 10s
    clearInterval(_pollTimer);
    _pollTimer = setInterval(() => {
        fetch(`/api/vendors/${vendorId}/products`).then(r => r.json()).then(data => {
            data.products.forEach(p => {
                const dots = document.querySelectorAll(`.stock-dot`);
                // Just update stock counts quietly
            });
        }).catch(() => {});
    }, 10000);
}
