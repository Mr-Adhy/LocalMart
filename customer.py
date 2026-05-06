"""
LocalMart — Customer Blueprint
Customer-facing pages: landing, search, vendor detail, orders.
"""
from flask import Blueprint, render_template, request, session, abort
from db import query
from auth import login_required, role_required, get_current_user

customer_bp = Blueprint('customer', __name__)


@customer_bp.route('/')
def index():
    """Landing page with category grid and location prompt."""
    categories = query("SELECT * FROM categories WHERE is_active = TRUE ORDER BY sort_order")
    user = get_current_user()
    return render_template('index.html', categories=categories, user=user)


@customer_bp.route('/search')
def search():
    """Search results page."""
    q = request.args.get('q', '')
    category = request.args.get('category', '')
    user = get_current_user()
    categories = query("SELECT * FROM categories WHERE is_active = TRUE ORDER BY sort_order")
    return render_template('customer/search.html', query=q, category=category,
                         categories=categories, user=user)


@customer_bp.route('/vendor/<int:vendor_id>')
def vendor_detail(vendor_id):
    """Vendor detail page with products."""
    vendor = query("""
        SELECT vp.*, c.name as category_name, c.icon as category_icon
        FROM vendor_profiles vp
        LEFT JOIN categories c ON vp.category_id = c.id
        WHERE vp.id = %s AND vp.status = 'approved'
    """, (vendor_id,), fetchone=True)

    if not vendor:
        abort(404)

    user = get_current_user()
    return render_template('customer/vendor_detail.html', vendor=vendor, user=user)


@customer_bp.route('/orders')
@login_required
@role_required('customer')
def orders():
    """Customer order history."""
    user_orders = query("""
        SELECT o.*, vp.store_name
        FROM orders o
        JOIN vendor_profiles vp ON o.vendor_id = vp.id
        WHERE o.customer_id = %s
        ORDER BY o.created_at DESC
    """, (session['user_id'],))

    for o in user_orders:
        o['total_amount'] = float(o['total_amount'])
        o['created_at'] = str(o['created_at'])

    user = get_current_user()
    return render_template('customer/orders.html', orders=user_orders, user=user)
