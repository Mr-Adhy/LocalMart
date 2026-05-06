"""
LocalMart — Database Module
Connection pooling, schema initialization, and query helpers.
"""
import mysql.connector
from mysql.connector import pooling, Error
from flask import g, current_app
import os

_pool = None


def _get_pool():
    """Create or return the connection pool singleton."""
    global _pool
    if _pool is None:
        config = current_app.config
        _pool = pooling.MySQLConnectionPool(
            pool_name="localmart_pool",
            pool_size=10,
            pool_reset_session=True,
            host=config['MYSQL_HOST'],
            port=config['MYSQL_PORT'],
            user=config['MYSQL_USER'],
            password=config['MYSQL_PASSWORD'],
            database=config['MYSQL_DATABASE'],
            charset='utf8mb4',
            collation='utf8mb4_unicode_ci',
            autocommit=True,
        )
    return _pool


def get_db():
    """Get a database connection for the current request."""
    if 'db' not in g:
        g.db = _get_pool().get_connection()
    return g.db


def close_db(e=None):
    """Close the database connection at end of request."""
    db = g.pop('db', None)
    if db is not None and db.is_connected():
        db.close()


def query(sql, params=None, fetchone=False, fetchall=True):
    """Execute a SELECT query and return results as list of dicts."""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(sql, params or ())
        if fetchone:
            return cursor.fetchone()
        if fetchall:
            return cursor.fetchall()
        return None
    finally:
        cursor.close()


def execute(sql, params=None):
    """Execute an INSERT/UPDATE/DELETE and return (lastrowid, rowcount)."""
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(sql, params or ())
        conn.commit()
        return cursor.lastrowid, cursor.rowcount
    finally:
        cursor.close()


def execute_many(sql, data):
    """Execute a batch INSERT."""
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.executemany(sql, data)
        conn.commit()
        return cursor.lastrowid, cursor.rowcount
    finally:
        cursor.close()


def init_db():
    """Initialize the database schema with direct SQL statements."""
    config = current_app.config
    # First, create database if needed
    try:
        conn = mysql.connector.connect(
            host=config['MYSQL_HOST'],
            port=config['MYSQL_PORT'],
            user=config['MYSQL_USER'],
            password=config['MYSQL_PASSWORD'],
            charset='utf8mb4',
        )
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {config['MYSQL_DATABASE']} "
                       f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.close()
        conn.close()
    except Error as e:
        print(f"[DB] Warning — could not create database: {e}")
        return

    # Now connect to the DB and create tables directly
    try:
        conn = mysql.connector.connect(
            host=config['MYSQL_HOST'],
            port=config['MYSQL_PORT'],
            user=config['MYSQL_USER'],
            password=config['MYSQL_PASSWORD'],
            database=config['MYSQL_DATABASE'],
            charset='utf8mb4',
        )
        cursor = conn.cursor()

        tables = [
            """CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                email VARCHAR(255) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                full_name VARCHAR(150) NOT NULL,
                phone VARCHAR(20),
                role ENUM('customer','vendor','admin') NOT NULL DEFAULT 'customer',
                is_active BOOLEAN NOT NULL DEFAULT TRUE,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_users_role (role),
                INDEX idx_users_email (email)
            ) ENGINE=InnoDB""",

            """CREATE TABLE IF NOT EXISTS categories (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL UNIQUE,
                slug VARCHAR(100) NOT NULL UNIQUE,
                description TEXT,
                icon VARCHAR(50) DEFAULT '📦',
                color VARCHAR(7) DEFAULT '#6366f1',
                is_active BOOLEAN NOT NULL DEFAULT TRUE,
                sort_order INT NOT NULL DEFAULT 0,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB""",

            """CREATE TABLE IF NOT EXISTS vendor_profiles (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL UNIQUE,
                store_name VARCHAR(200) NOT NULL,
                description TEXT,
                category_id INT,
                address TEXT,
                latitude DECIMAL(10,8),
                longitude DECIMAL(11,8),
                service_radius_km DECIMAL(5,2) DEFAULT 5.00,
                phone VARCHAR(20),
                opening_time TIME DEFAULT '09:00:00',
                closing_time TIME DEFAULT '21:00:00',
                is_open BOOLEAN NOT NULL DEFAULT TRUE,
                status ENUM('pending','approved','suspended','rejected') NOT NULL DEFAULT 'pending',
                rating DECIMAL(2,1) DEFAULT 0.0,
                total_orders INT DEFAULT 0,
                image_url VARCHAR(500),
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL,
                INDEX idx_vendor_status (status),
                INDEX idx_vendor_location (latitude, longitude),
                INDEX idx_vendor_category (category_id)
            ) ENGINE=InnoDB""",

            """CREATE TABLE IF NOT EXISTS products (
                id INT AUTO_INCREMENT PRIMARY KEY,
                vendor_id INT NOT NULL,
                name VARCHAR(200) NOT NULL,
                description TEXT,
                price DECIMAL(10,2) NOT NULL,
                unit VARCHAR(50) DEFAULT 'piece',
                image_url VARCHAR(500),
                is_active BOOLEAN NOT NULL DEFAULT TRUE,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (vendor_id) REFERENCES vendor_profiles(id) ON DELETE CASCADE,
                INDEX idx_products_vendor (vendor_id)
            ) ENGINE=InnoDB""",

            """CREATE TABLE IF NOT EXISTS inventory (
                id INT AUTO_INCREMENT PRIMARY KEY,
                product_id INT NOT NULL UNIQUE,
                stock_quantity INT NOT NULL DEFAULT 0,
                low_stock_threshold INT NOT NULL DEFAULT 5,
                status ENUM('in_stock','low_stock','out_of_stock') NOT NULL DEFAULT 'in_stock',
                last_updated DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
                INDEX idx_inventory_status (status)
            ) ENGINE=InnoDB""",

            """CREATE TABLE IF NOT EXISTS orders (
                id INT AUTO_INCREMENT PRIMARY KEY,
                customer_id INT NOT NULL,
                vendor_id INT NOT NULL,
                status ENUM('pending','confirmed','in_progress','completed','cancelled') NOT NULL DEFAULT 'pending',
                total_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00,
                delivery_address TEXT,
                customer_lat DECIMAL(10,8),
                customer_lng DECIMAL(11,8),
                notes TEXT,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (customer_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (vendor_id) REFERENCES vendor_profiles(id) ON DELETE CASCADE,
                INDEX idx_orders_customer (customer_id),
                INDEX idx_orders_vendor (vendor_id),
                INDEX idx_orders_status (status),
                INDEX idx_orders_created (created_at)
            ) ENGINE=InnoDB""",

            """CREATE TABLE IF NOT EXISTS order_items (
                id INT AUTO_INCREMENT PRIMARY KEY,
                order_id INT NOT NULL,
                product_id INT NOT NULL,
                quantity INT NOT NULL DEFAULT 1,
                unit_price DECIMAL(10,2) NOT NULL,
                subtotal DECIMAL(10,2) NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
                INDEX idx_order_items_order (order_id)
            ) ENGINE=InnoDB""",
        ]

        for sql in tables:
            try:
                cursor.execute(sql)
            except Error as e:
                if 'already exists' not in str(e).lower():
                    print(f"[DB] Table warning: {e}")

        # Create trigger (drop first to avoid duplicates)
        try:
            cursor.execute("DROP TRIGGER IF EXISTS trg_inventory_status_update")
            cursor.execute("""
                CREATE TRIGGER trg_inventory_status_update
                BEFORE UPDATE ON inventory
                FOR EACH ROW
                BEGIN
                    IF NEW.stock_quantity <= 0 THEN
                        SET NEW.status = 'out_of_stock';
                    ELSEIF NEW.stock_quantity <= NEW.low_stock_threshold THEN
                        SET NEW.status = 'low_stock';
                    ELSE
                        SET NEW.status = 'in_stock';
                    END IF;
                END
            """)
        except Error as e:
            print(f"[DB] Trigger warning: {e}")

        conn.commit()
        cursor.close()
        conn.close()
        print("[DB] Schema initialized successfully.")
    except Error as e:
        print(f"[DB] Error initializing schema: {e}")
        raise
