"""
LocalMart — Admin Blueprint
Administrative control panel.
"""
from flask import Blueprint, render_template, session
from db import query
from auth import login_required, role_required, get_current_user

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


@admin_bp.route('/dashboard')
@login_required
@role_required('admin')
def dashboard():
    """Admin dashboard with platform metrics."""
    user = get_current_user()
    return render_template('admin/dashboard.html', user=user)


@admin_bp.route('/vendors')
@login_required
@role_required('admin')
def vendors():
    """Vendor management page."""
    user = get_current_user()
    return render_template('admin/vendors.html', user=user)


@admin_bp.route('/orders')
@login_required
@role_required('admin')
def orders():
    """All platform orders."""
    user = get_current_user()
    all_orders = query("""
        SELECT o.*, vp.store_name, u.full_name as customer_name
        FROM orders o
        JOIN vendor_profiles vp ON o.vendor_id = vp.id
        JOIN users u ON o.customer_id = u.id
        ORDER BY o.created_at DESC
        LIMIT 100
    """)
    for o in all_orders:
        o['total_amount'] = float(o['total_amount'])
        o['created_at'] = str(o['created_at'])

    return render_template('admin/orders.html', orders=all_orders, user=user)


@admin_bp.route('/categories')
@login_required
@role_required('admin')
def categories():
    """Category management page."""
    user = get_current_user()
    cats = query("SELECT * FROM categories ORDER BY sort_order")
    return render_template('admin/categories.html', categories=cats, user=user)
