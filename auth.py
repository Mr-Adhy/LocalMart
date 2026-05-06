"""
LocalMart — Authentication Blueprint
Registration, login, logout, and role-based access decorators.
"""
from flask import Blueprint, request, session, redirect, url_for, render_template, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from db import query, execute

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


# ── Decorators ──────────────────────────────────────────────

def login_required(f):
    """Require any authenticated user."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            if request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'error': 'Authentication required'}), 401
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def role_required(*roles):
    """Require the logged-in user to have one of the specified roles."""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'user_id' not in session:
                if request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'error': 'Authentication required'}), 401
                flash('Please log in to continue.', 'warning')
                return redirect(url_for('auth.login'))
            if session.get('user_role') not in roles:
                if request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'error': 'Access denied'}), 403
                flash('You do not have permission to access this page.', 'danger')
                return redirect(url_for('customer.index'))
            return f(*args, **kwargs)
        return decorated
    return decorator


def get_current_user():
    """Return the current user dict or None."""
    if 'user_id' not in session:
        return None
    return query("SELECT id, email, full_name, phone, role, is_active FROM users WHERE id = %s",
                 (session['user_id'],), fetchone=True)


# ── Routes ──────────────────────────────────────────────────

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'GET':
        return render_template('auth/register.html')

    # Handle POST
    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '').strip()
    confirm = request.form.get('confirm_password', '').strip()
    full_name = request.form.get('full_name', '').strip()
    phone = request.form.get('phone', '').strip()
    role = request.form.get('role', 'customer').strip()

    # Validation
    errors = []
    if not email or '@' not in email:
        errors.append('Valid email is required.')
    if not password or len(password) < 6:
        errors.append('Password must be at least 6 characters.')
    if password != confirm:
        errors.append('Passwords do not match.')
    if not full_name:
        errors.append('Full name is required.')
    if role not in ('customer', 'vendor'):
        errors.append('Invalid role selected.')

    # Check duplicate email
    if not errors:
        existing = query("SELECT id FROM users WHERE email = %s", (email,), fetchone=True)
        if existing:
            errors.append('An account with this email already exists.')

    if errors:
        for e in errors:
            flash(e, 'danger')
        return render_template('auth/register.html'), 400

    # Create user
    password_hash = generate_password_hash(password)
    user_id, _ = execute(
        "INSERT INTO users (email, password_hash, full_name, phone, role) VALUES (%s,%s,%s,%s,%s)",
        (email, password_hash, full_name, phone, role)
    )

    # If vendor, create a pending profile
    if role == 'vendor':
        store_name = request.form.get('store_name', full_name + "'s Store").strip()
        category_id = request.form.get('category_id')
        execute(
            """INSERT INTO vendor_profiles (user_id, store_name, category_id, status)
               VALUES (%s, %s, %s, 'pending')""",
            (user_id, store_name, category_id if category_id else None)
        )

    # Auto-login
    session['user_id'] = user_id
    session['user_role'] = role
    session['user_name'] = full_name
    session.permanent = True

    flash('Account created successfully!', 'success')
    if role == 'vendor':
        return redirect(url_for('vendor.dashboard'))
    return redirect(url_for('customer.index'))


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('auth/login.html')

    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '').strip()

    if not email or not password:
        flash('Email and password are required.', 'danger')
        return render_template('auth/login.html'), 400

    user = query("SELECT * FROM users WHERE email = %s", (email,), fetchone=True)

    if not user or not check_password_hash(user['password_hash'], password):
        flash('Invalid email or password.', 'danger')
        return render_template('auth/login.html'), 401

    if not user['is_active']:
        flash('Your account has been suspended. Contact support.', 'danger')
        return render_template('auth/login.html'), 403

    # Set session
    session['user_id'] = user['id']
    session['user_role'] = user['role']
    session['user_name'] = user['full_name']
    session.permanent = True

    flash(f'Welcome back, {user["full_name"]}!', 'success')

    # Redirect based on role
    if user['role'] == 'admin':
        return redirect(url_for('admin.dashboard'))
    elif user['role'] == 'vendor':
        return redirect(url_for('vendor.dashboard'))
    return redirect(url_for('customer.index'))


@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))
