"""
LocalMart — Main Application
Flask app factory with blueprint registration.
"""
from flask import Flask, session, g
from config import Config
from db import close_db, init_db
import os


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Ensure upload directory exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # ── Register teardown ──
    app.teardown_appcontext(close_db)

    # ── Register blueprints ──
    from auth import auth_bp
    from customer import customer_bp
    from vendor import vendor_bp
    from admin import admin_bp
    from api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(vendor_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    # ── Context processor — inject user into all templates ──
    @app.context_processor
    def inject_globals():
        return {
            'session': session,
            'user_role': session.get('user_role'),
            'user_name': session.get('user_name'),
            'user_id': session.get('user_id'),
        }

    # ── Error handlers ──
    @app.errorhandler(404)
    def not_found(e):
        return """<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">
        <meta name="viewport" content="width=device-width,initial-scale=1">
        <title>404 — LocalMart</title>
        <link rel="stylesheet" href="/static/css/style.css"></head>
        <body><div class="hero" style="min-height:80vh;justify-content:center;text-align:center">
        <h1 style="font-size:5rem;margin-bottom:0">🚧</h1>
        <h2 style="font-size:2rem;margin:16px 0">Page Not Found</h2>
        <p style="color:var(--text-muted)">The page you're looking for doesn't exist.</p>
        <a href="/" class="btn btn-primary" style="margin-top:24px">← Go Home</a>
        </div></body></html>""", 404

    @app.errorhandler(500)
    def server_error(e):
        return """<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">
        <meta name="viewport" content="width=device-width,initial-scale=1">
        <title>500 — LocalMart</title>
        <link rel="stylesheet" href="/static/css/style.css"></head>
        <body><div class="hero" style="min-height:80vh;justify-content:center;text-align:center">
        <h1 style="font-size:5rem;margin-bottom:0">⚠️</h1>
        <h2 style="font-size:2rem;margin:16px 0">Server Error</h2>
        <p style="color:var(--text-muted)">Something went wrong. Please try again.</p>
        <a href="/" class="btn btn-primary" style="margin-top:24px">← Go Home</a>
        </div></body></html>""", 500

    # ── Initialize DB on first request ──
    @app.cli.command('init-db')
    def init_db_command():
        init_db()
        print("Database initialized.")

    @app.cli.command('seed')
    def seed_command():
        from seed import seed
        seed()
        print("Database seeded.")

    # Auto-init DB
    with app.app_context():
        try:
            init_db()
            # Auto-seed if empty
            from seed import seed
            seed()
        except Exception as e:
            print(f"[App] DB init warning: {e}")
            print("[App] Make sure MySQL is running and accessible.")

    return app


app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
