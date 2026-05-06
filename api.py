"""
LocalMart — REST API Blueprint
JSON endpoints for geo-search, inventory, and real-time data.
"""
import math
from flask import Blueprint, request, jsonify, session
from db import query, execute
from auth import login_required, role_required

api_bp = Blueprint('api', __name__, url_prefix='/api')


def haversine(lat1, lng1, lat2, lng2):
    """Calculate distance in km between two coordinates."""
    R = 6371  # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlng / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# ── Vendors ─────────────────────────────────────────────────

@api_bp.route('/vendors/nearby')
def vendors_nearby():
    """Get vendors near a location, optionally filtered by category."""
    try:
        lat = float(request.args.get('lat', 0))
        lng = float(request.args.get('lng', 0))
    except (ValueError, TypeError):
        return jsonify({'error': 'Valid lat/lng required'}), 400

    radius = float(request.args.get('radius', 10))  # km
    category = request.args.get('category', '')
    search_q = request.args.get('q', '').strip()

    sql = """
        SELECT vp.id, vp.store_name, vp.description, vp.address,
               vp.latitude, vp.longitude, vp.service_radius_km,
               vp.is_open, vp.rating, vp.total_orders, vp.image_url,
               vp.opening_time, vp.closing_time,
               c.name as category_name, c.icon as category_icon, c.slug as category_slug
        FROM vendor_profiles vp
        LEFT JOIN categories c ON vp.category_id = c.id
        WHERE vp.status = 'approved'
          AND vp.latitude IS NOT NULL
          AND vp.longitude IS NOT NULL
    """
    params = []

    if category:
        sql += " AND c.slug = %s"
        params.append(category)

    if search_q:
        sql += " AND (vp.store_name LIKE %s OR vp.description LIKE %s)"
        like = f'%{search_q}%'
        params.extend([like, like])

    vendors = query(sql, params)

    # Calculate distances and filter
    results = []
    for v in vendors:
        if v['latitude'] and v['longitude']:
            dist = haversine(lat, lng, float(v['latitude']), float(v['longitude']))
            if dist <= radius:
                v['distance_km'] = round(dist, 1)
                # Convert time objects to strings
                v['opening_time'] = str(v['opening_time']) if v['opening_time'] else '09:00:00'
                v['closing_time'] = str(v['closing_time']) if v['closing_time'] else '21:00:00'
                results.append(v)

    # Sort by distance
    results.sort(key=lambda x: x['distance_km'])

    return jsonify({'vendors': results, 'count': len(results)})


@api_bp.route('/vendors/<int:vendor_id>')
def vendor_detail(vendor_id):
    """Get vendor details."""
    vendor = query("""
        SELECT vp.*, c.name as category_name, c.icon as category_icon, c.slug as category_slug,
               u.email, u.full_name
        FROM vendor_profiles vp
        LEFT JOIN categories c ON vp.category_id = c.id
        JOIN users u ON vp.user_id = u.id
        WHERE vp.id = %s AND vp.status = 'approved'
    """, (vendor_id,), fetchone=True)

    if not vendor:
        return jsonify({'error': 'Vendor not found'}), 404

    vendor['opening_time'] = str(vendor['opening_time']) if vendor['opening_time'] else '09:00:00'
    vendor['closing_time'] = str(vendor['closing_time']) if vendor['closing_time'] else '21:00:00'
    vendor['created_at'] = str(vendor['created_at']) if vendor['created_at'] else None
    vendor['updated_at'] = str(vendor['updated_at']) if vendor['updated_at'] else None

    return jsonify({'vendor': vendor})


@api_bp.route('/vendors/<int:vendor_id>/products')
def vendor_products(vendor_id):
    """Get products with inventory for a vendor."""
    products = query("""
        SELECT p.id, p.name, p.description, p.price, p.unit, p.image_url, p.is_active,
               i.stock_quantity, i.status as stock_status, i.low_stock_threshold,
               i.last_updated as stock_updated
        FROM products p
        LEFT JOIN inventory i ON p.id = i.product_id
        WHERE p.vendor_id = %s AND p.is_active = TRUE
        ORDER BY p.name
    """, (vendor_id,))

    for p in products:
        p['price'] = float(p['price']) if p['price'] else 0
        p['stock_updated'] = str(p['stock_updated']) if p.get('stock_updated') else None

    return jsonify({'products': products, 'count': len(products)})


# ── Search ──────────────────────────────────────────────────

@api_bp.route('/search')
def search():
    """Full-text search across vendors and products."""
    q = request.args.get('q', '').strip()
    if not q:
        return jsonify({'vendors': [], 'products': []})

    like = f'%{q}%'

    vendors = query("""
        SELECT vp.id, vp.store_name, vp.description, vp.address,
               vp.latitude, vp.longitude, vp.is_open, vp.rating,
               c.name as category_name, c.icon as category_icon
        FROM vendor_profiles vp
        LEFT JOIN categories c ON vp.category_id = c.id
        WHERE vp.status = 'approved'
          AND (vp.store_name LIKE %s OR vp.description LIKE %s)
        LIMIT 20
    """, (like, like))

    products = query("""
        SELECT p.id, p.name, p.description, p.price, p.unit,
               p.vendor_id, vp.store_name,
               i.stock_quantity, i.status as stock_status
        FROM products p
        JOIN vendor_profiles vp ON p.vendor_id = vp.id
        LEFT JOIN inventory i ON p.id = i.product_id
        WHERE p.is_active = TRUE AND vp.status = 'approved'
          AND (p.name LIKE %s OR p.description LIKE %s)
        LIMIT 30
    """, (like, like))

    for p in products:
        p['price'] = float(p['price']) if p['price'] else 0

    return jsonify({'vendors': vendors, 'products': products})


# ── Categories ──────────────────────────────────────────────

@api_bp.route('/categories')
def categories():
    cats = query("SELECT * FROM categories WHERE is_active = TRUE ORDER BY sort_order")
    return jsonify({'categories': cats})


# ── Inventory ───────────────────────────────────────────────

@api_bp.route('/inventory/<int:product_id>', methods=['PUT'])
@login_required
@role_required('vendor')
def update_inventory(product_id):
    """Update stock quantity and price for a product."""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'JSON body required'}), 400

    # Verify ownership
    product = query("""
        SELECT p.id, p.vendor_id, vp.user_id
        FROM products p
        JOIN vendor_profiles vp ON p.vendor_id = vp.id
        WHERE p.id = %s
    """, (product_id,), fetchone=True)

    if not product:
        return jsonify({'error': 'Product not found'}), 404
    if product['user_id'] != session['user_id']:
        return jsonify({'error': 'Not your product'}), 403

    # Update product fields
    if 'price' in data:
        execute("UPDATE products SET price = %s WHERE id = %s", (data['price'], product_id))
    if 'name' in data:
        execute("UPDATE products SET name = %s WHERE id = %s", (data['name'], product_id))
    if 'is_active' in data:
        execute("UPDATE products SET is_active = %s WHERE id = %s", (bool(data['is_active']), product_id))

    # Update inventory
    if 'stock_quantity' in data:
        qty = int(data['stock_quantity'])
        execute("UPDATE inventory SET stock_quantity = %s WHERE product_id = %s", (qty, product_id))

    return jsonify({'success': True, 'message': 'Inventory updated'})


# ── Orders ──────────────────────────────────────────────────

@api_bp.route('/orders', methods=['POST'])
@login_required
@role_required('customer')
def create_order():
    """Create a new order."""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'JSON body required'}), 400

    vendor_id = data.get('vendor_id')
    items = data.get('items', [])
    delivery_address = data.get('delivery_address', '')
    customer_lat = data.get('lat')
    customer_lng = data.get('lng')
    notes = data.get('notes', '')

    if not vendor_id or not items:
        return jsonify({'error': 'Vendor and items are required'}), 400

    # Validate vendor
    vendor = query("SELECT id FROM vendor_profiles WHERE id = %s AND status = 'approved'",
                   (vendor_id,), fetchone=True)
    if not vendor:
        return jsonify({'error': 'Vendor not found'}), 404

    # Calculate total and validate items
    total = 0
    order_items = []
    for item in items:
        product = query("""
            SELECT p.id, p.price, p.vendor_id, i.stock_quantity
            FROM products p
            LEFT JOIN inventory i ON p.id = i.product_id
            WHERE p.id = %s AND p.vendor_id = %s AND p.is_active = TRUE
        """, (item['product_id'], vendor_id), fetchone=True)

        if not product:
            return jsonify({'error': f'Product {item["product_id"]} not found'}), 404

        qty = int(item.get('quantity', 1))
        if product['stock_quantity'] is not None and qty > product['stock_quantity']:
            return jsonify({'error': f'Insufficient stock for product {product["id"]}'}), 400

        subtotal = float(product['price']) * qty
        total += subtotal
        order_items.append({
            'product_id': product['id'],
            'quantity': qty,
            'unit_price': float(product['price']),
            'subtotal': subtotal
        })

    # Create order
    order_id, _ = execute("""
        INSERT INTO orders (customer_id, vendor_id, total_amount, delivery_address,
                          customer_lat, customer_lng, notes)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (session['user_id'], vendor_id, total, delivery_address, customer_lat, customer_lng, notes))

    # Create order items and reduce stock
    for oi in order_items:
        execute("""
            INSERT INTO order_items (order_id, product_id, quantity, unit_price, subtotal)
            VALUES (%s, %s, %s, %s, %s)
        """, (order_id, oi['product_id'], oi['quantity'], oi['unit_price'], oi['subtotal']))

        # Reduce inventory
        execute("UPDATE inventory SET stock_quantity = stock_quantity - %s WHERE product_id = %s",
                (oi['quantity'], oi['product_id']))

    # Update vendor order count
    execute("UPDATE vendor_profiles SET total_orders = total_orders + 1 WHERE id = %s", (vendor_id,))

    return jsonify({'success': True, 'order_id': order_id, 'total': total}), 201


@api_bp.route('/orders/<int:order_id>/status', methods=['PUT'])
@login_required
def update_order_status(order_id):
    """Update order status (vendor or admin)."""
    data = request.get_json()
    new_status = data.get('status')

    valid_statuses = ['pending', 'confirmed', 'in_progress', 'completed', 'cancelled']
    if new_status not in valid_statuses:
        return jsonify({'error': 'Invalid status'}), 400

    # Verify permission
    order = query("SELECT * FROM orders WHERE id = %s", (order_id,), fetchone=True)
    if not order:
        return jsonify({'error': 'Order not found'}), 404

    role = session.get('user_role')
    if role == 'vendor':
        # Verify vendor owns this order
        vendor = query("SELECT id FROM vendor_profiles WHERE user_id = %s", (session['user_id'],), fetchone=True)
        if not vendor or vendor['id'] != order['vendor_id']:
            return jsonify({'error': 'Not your order'}), 403
    elif role == 'customer':
        # Customers can only cancel
        if order['customer_id'] != session['user_id'] or new_status != 'cancelled':
            return jsonify({'error': 'Cannot modify this order'}), 403
    elif role != 'admin':
        return jsonify({'error': 'Access denied'}), 403

    execute("UPDATE orders SET status = %s WHERE id = %s", (new_status, order_id))

    # If cancelled, restore stock
    if new_status == 'cancelled' and order['status'] != 'cancelled':
        items = query("SELECT product_id, quantity FROM order_items WHERE order_id = %s", (order_id,))
        for item in items:
            execute("UPDATE inventory SET stock_quantity = stock_quantity + %s WHERE product_id = %s",
                    (item['quantity'], item['product_id']))

    return jsonify({'success': True, 'message': f'Order #{order_id} updated to {new_status}'})


@api_bp.route('/orders/<int:order_id>')
@login_required
def get_order(order_id):
    """Get order details."""
    order = query("""
        SELECT o.*, vp.store_name, u.full_name as customer_name
        FROM orders o
        JOIN vendor_profiles vp ON o.vendor_id = vp.id
        JOIN users u ON o.customer_id = u.id
        WHERE o.id = %s
    """, (order_id,), fetchone=True)

    if not order:
        return jsonify({'error': 'Order not found'}), 404

    # Permission check
    role = session.get('user_role')
    if role == 'customer' and order['customer_id'] != session['user_id']:
        return jsonify({'error': 'Access denied'}), 403
    if role == 'vendor':
        vendor = query("SELECT id FROM vendor_profiles WHERE user_id = %s", (session['user_id'],), fetchone=True)
        if not vendor or vendor['id'] != order['vendor_id']:
            return jsonify({'error': 'Access denied'}), 403

    # Get items
    items = query("""
        SELECT oi.*, p.name as product_name, p.unit
        FROM order_items oi
        JOIN products p ON oi.product_id = p.id
        WHERE oi.order_id = %s
    """, (order_id,))

    for item in items:
        item['unit_price'] = float(item['unit_price'])
        item['subtotal'] = float(item['subtotal'])

    order['total_amount'] = float(order['total_amount'])
    order['created_at'] = str(order['created_at']) if order['created_at'] else None
    order['updated_at'] = str(order['updated_at']) if order['updated_at'] else None

    return jsonify({'order': order, 'items': items})


# ── Admin API ───────────────────────────────────────────────

@api_bp.route('/admin/vendors', methods=['GET'])
@login_required
@role_required('admin')
def admin_vendors():
    """Get all vendors for admin management."""
    status_filter = request.args.get('status', '')
    sql = """
        SELECT vp.*, c.name as category_name, u.email, u.is_active as user_active
        FROM vendor_profiles vp
        LEFT JOIN categories c ON vp.category_id = c.id
        JOIN users u ON vp.user_id = u.id
    """
    params = []
    if status_filter:
        sql += " WHERE vp.status = %s"
        params.append(status_filter)
    sql += " ORDER BY vp.created_at DESC"

    vendors = query(sql, params)
    for v in vendors:
        v['created_at'] = str(v['created_at']) if v['created_at'] else None
        v['updated_at'] = str(v['updated_at']) if v['updated_at'] else None
        v['opening_time'] = str(v['opening_time']) if v['opening_time'] else None
        v['closing_time'] = str(v['closing_time']) if v['closing_time'] else None

    return jsonify({'vendors': vendors})


@api_bp.route('/admin/vendors/<int:vendor_id>/status', methods=['PUT'])
@login_required
@role_required('admin')
def admin_update_vendor_status(vendor_id):
    """Approve, suspend, or reject a vendor."""
    data = request.get_json()
    new_status = data.get('status')

    if new_status not in ('approved', 'suspended', 'rejected', 'pending'):
        return jsonify({'error': 'Invalid status'}), 400

    vendor = query("SELECT user_id FROM vendor_profiles WHERE id = %s", (vendor_id,), fetchone=True)
    if not vendor:
        return jsonify({'error': 'Vendor not found'}), 404

    execute("UPDATE vendor_profiles SET status = %s WHERE id = %s", (new_status, vendor_id))

    # If suspended/rejected, deactivate user
    if new_status in ('suspended', 'rejected'):
        execute("UPDATE users SET is_active = FALSE WHERE id = %s", (vendor['user_id'],))
    else:
        execute("UPDATE users SET is_active = TRUE WHERE id = %s", (vendor['user_id'],))

    return jsonify({'success': True, 'message': f'Vendor status updated to {new_status}'})


@api_bp.route('/admin/stats')
@login_required
@role_required('admin')
def admin_stats():
    """Platform statistics for admin dashboard."""
    stats = {}
    stats['total_vendors'] = query("SELECT COUNT(*) as c FROM vendor_profiles", fetchone=True)['c']
    stats['approved_vendors'] = query("SELECT COUNT(*) as c FROM vendor_profiles WHERE status='approved'", fetchone=True)['c']
    stats['pending_vendors'] = query("SELECT COUNT(*) as c FROM vendor_profiles WHERE status='pending'", fetchone=True)['c']
    stats['total_customers'] = query("SELECT COUNT(*) as c FROM users WHERE role='customer'", fetchone=True)['c']
    stats['total_orders'] = query("SELECT COUNT(*) as c FROM orders", fetchone=True)['c']
    stats['total_revenue'] = float(query("SELECT COALESCE(SUM(total_amount),0) as s FROM orders WHERE status != 'cancelled'", fetchone=True)['s'])
    stats['orders_today'] = query("SELECT COUNT(*) as c FROM orders WHERE DATE(created_at) = CURDATE()", fetchone=True)['c']

    # Recent orders
    recent = query("""
        SELECT o.id, o.total_amount, o.status, o.created_at, vp.store_name, u.full_name as customer_name
        FROM orders o
        JOIN vendor_profiles vp ON o.vendor_id = vp.id
        JOIN users u ON o.customer_id = u.id
        ORDER BY o.created_at DESC LIMIT 10
    """)
    for r in recent:
        r['total_amount'] = float(r['total_amount'])
        r['created_at'] = str(r['created_at'])

    stats['recent_orders'] = recent
    return jsonify(stats)


@api_bp.route('/admin/categories', methods=['POST'])
@login_required
@role_required('admin')
def admin_add_category():
    """Add a new category."""
    data = request.get_json()
    name = data.get('name', '').strip()
    if not name:
        return jsonify({'error': 'Category name required'}), 400

    slug = name.lower().replace(' ', '-').replace('&', 'and')
    icon = data.get('icon', '📦')
    color = data.get('color', '#6366f1')
    description = data.get('description', '')

    try:
        cat_id, _ = execute(
            "INSERT INTO categories (name, slug, description, icon, color) VALUES (%s,%s,%s,%s,%s)",
            (name, slug, description, icon, color)
        )
        return jsonify({'success': True, 'id': cat_id}), 201
    except Exception as e:
        return jsonify({'error': 'Category may already exist'}), 400


@api_bp.route('/admin/categories/<int:cat_id>', methods=['PUT'])
@login_required
@role_required('admin')
def admin_update_category(cat_id):
    """Update a category."""
    data = request.get_json()
    fields = []
    params = []
    for key in ('name', 'description', 'icon', 'color', 'is_active'):
        if key in data:
            fields.append(f"{key} = %s")
            params.append(data[key])

    if not fields:
        return jsonify({'error': 'No fields to update'}), 400

    params.append(cat_id)
    execute(f"UPDATE categories SET {', '.join(fields)} WHERE id = %s", params)
    return jsonify({'success': True})


@api_bp.route('/admin/categories/<int:cat_id>', methods=['DELETE'])
@login_required
@role_required('admin')
def admin_delete_category(cat_id):
    """Delete a category."""
    execute("DELETE FROM categories WHERE id = %s", (cat_id,))
    return jsonify({'success': True})
