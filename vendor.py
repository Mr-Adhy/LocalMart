"""
LocalMart — Vendor Blueprint
Vendor store management dashboard.
"""
from flask import Blueprint, render_template, request, session, jsonify
from db import query, execute
from auth import login_required, role_required, get_current_user

vendor_bp = Blueprint('vendor', __name__, url_prefix='/vendor')


def get_vendor_profile():
    """Get the current vendor's profile."""
    return query("SELECT * FROM vendor_profiles WHERE user_id = %s",
                (session['user_id'],), fetchone=True)


@vendor_bp.route('/dashboard')
@login_required
@role_required('vendor')
def dashboard():
    """Vendor dashboard with stats."""
    vendor = get_vendor_profile()
    user = get_current_user()

    if not vendor:
        return render_template('vendor/setup.html', user=user)

    # Stats
    stats = {}
    stats['total_orders'] = query(
        "SELECT COUNT(*) as c FROM orders WHERE vendor_id = %s", (vendor['id'],), fetchone=True)['c']
    stats['orders_today'] = query(
        "SELECT COUNT(*) as c FROM orders WHERE vendor_id = %s AND DATE(created_at) = CURDATE()",
        (vendor['id'],), fetchone=True)['c']
    stats['revenue'] = float(query(
        "SELECT COALESCE(SUM(total_amount), 0) as s FROM orders WHERE vendor_id = %s AND status != 'cancelled'",
        (vendor['id'],), fetchone=True)['s'])
    stats['active_products'] = query(
        "SELECT COUNT(*) as c FROM products WHERE vendor_id = %s AND is_active = TRUE",
        (vendor['id'],), fetchone=True)['c']
    stats['low_stock'] = query("""
        SELECT COUNT(*) as c FROM inventory i
        JOIN products p ON i.product_id = p.id
        WHERE p.vendor_id = %s AND i.status = 'low_stock'
    """, (vendor['id'],), fetchone=True)['c']
    stats['pending_orders'] = query(
        "SELECT COUNT(*) as c FROM orders WHERE vendor_id = %s AND status IN ('pending','confirmed')",
        (vendor['id'],), fetchone=True)['c']

    # Recent orders
    recent_orders = query("""
        SELECT o.id, o.total_amount, o.status, o.created_at, u.full_name as customer_name
        FROM orders o
        JOIN users u ON o.customer_id = u.id
        WHERE o.vendor_id = %s
        ORDER BY o.created_at DESC LIMIT 5
    """, (vendor['id'],))
    for o in recent_orders:
        o['total_amount'] = float(o['total_amount'])
        o['created_at'] = str(o['created_at'])

    return render_template('vendor/dashboard.html', vendor=vendor, stats=stats,
                         recent_orders=recent_orders, user=user)


@vendor_bp.route('/inventory')
@login_required
@role_required('vendor')
def inventory():
    """Inventory management page."""
    vendor = get_vendor_profile()
    user = get_current_user()
    if not vendor:
        return render_template('vendor/setup.html', user=user)

    products = query("""
        SELECT p.*, i.stock_quantity, i.status as stock_status, i.low_stock_threshold
        FROM products p
        LEFT JOIN inventory i ON p.id = i.product_id
        WHERE p.vendor_id = %s
        ORDER BY p.name
    """, (vendor['id'],))
    for p in products:
        p['price'] = float(p['price'])

    return render_template('vendor/inventory.html', vendor=vendor, products=products, user=user)


@vendor_bp.route('/products', methods=['POST'])
@login_required
@role_required('vendor')
def add_product():
    """Add a new product."""
    vendor = get_vendor_profile()
    if not vendor:
        return jsonify({'error': 'No vendor profile'}), 400

    data = request.get_json()
    name = data.get('name', '').strip()
    description = data.get('description', '').strip()
    price = float(data.get('price', 0))
    unit = data.get('unit', 'piece').strip()
    stock = int(data.get('stock_quantity', 0))

    if not name or price <= 0:
        return jsonify({'error': 'Name and valid price required'}), 400

    product_id, _ = execute(
        "INSERT INTO products (vendor_id, name, description, price, unit) VALUES (%s,%s,%s,%s,%s)",
        (vendor['id'], name, description, price, unit)
    )

    status = 'in_stock' if stock > 5 else ('low_stock' if stock > 0 else 'out_of_stock')
    execute(
        "INSERT INTO inventory (product_id, stock_quantity, status) VALUES (%s,%s,%s)",
        (product_id, stock, status)
    )

    return jsonify({'success': True, 'product_id': product_id}), 201


@vendor_bp.route('/products/<int:product_id>', methods=['DELETE'])
@login_required
@role_required('vendor')
def delete_product(product_id):
    """Delete a product."""
    vendor = get_vendor_profile()
    product = query("SELECT id FROM products WHERE id = %s AND vendor_id = %s",
                   (product_id, vendor['id']), fetchone=True)
    if not product:
        return jsonify({'error': 'Product not found'}), 404

    execute("DELETE FROM products WHERE id = %s", (product_id,))
    return jsonify({'success': True})


@vendor_bp.route('/orders')
@login_required
@role_required('vendor')
def orders():
    """Vendor order management."""
    vendor = get_vendor_profile()
    user = get_current_user()
    if not vendor:
        return render_template('vendor/setup.html', user=user)

    vendor_orders = query("""
        SELECT o.*, u.full_name as customer_name, u.phone as customer_phone
        FROM orders o
        JOIN users u ON o.customer_id = u.id
        WHERE o.vendor_id = %s
        ORDER BY o.created_at DESC
    """, (vendor['id'],))
    for o in vendor_orders:
        o['total_amount'] = float(o['total_amount'])
        o['created_at'] = str(o['created_at'])

    return render_template('vendor/orders.html', vendor=vendor, orders=vendor_orders, user=user)


@vendor_bp.route('/profile', methods=['GET'])
@login_required
@role_required('vendor')
def profile():
    """Store profile editor."""
    vendor = get_vendor_profile()
    user = get_current_user()
    categories = query("SELECT * FROM categories WHERE is_active = TRUE ORDER BY sort_order")
    return render_template('vendor/profile.html', vendor=vendor, categories=categories, user=user)


@vendor_bp.route('/profile', methods=['PUT'])
@login_required
@role_required('vendor')
def update_profile():
    """Update store profile."""
    vendor = get_vendor_profile()
    if not vendor:
        return jsonify({'error': 'No vendor profile'}), 400

    data = request.get_json()
    fields = []
    params = []

    updatable = ['store_name', 'description', 'address', 'latitude', 'longitude',
                 'service_radius_km', 'phone', 'opening_time', 'closing_time',
                 'is_open', 'category_id']

    for key in updatable:
        if key in data:
            fields.append(f"{key} = %s")
            params.append(data[key])

    if not fields:
        return jsonify({'error': 'No fields to update'}), 400

    params.append(vendor['id'])
    execute(f"UPDATE vendor_profiles SET {', '.join(fields)} WHERE id = %s", params)

    return jsonify({'success': True, 'message': 'Profile updated'})


@vendor_bp.route('/toggle-open', methods=['POST'])
@login_required
@role_required('vendor')
def toggle_open():
    """Toggle store open/closed status."""
    vendor = get_vendor_profile()
    if not vendor:
        return jsonify({'error': 'No vendor profile'}), 400

    new_status = not vendor['is_open']
    execute("UPDATE vendor_profiles SET is_open = %s WHERE id = %s", (new_status, vendor['id']))
    return jsonify({'success': True, 'is_open': new_status})
