"""
LocalMart — Seed Data
Populates the database with demo categories, vendors, products, and an admin user.
"""
from werkzeug.security import generate_password_hash
import mysql.connector
from config import Config
import random


def seed():
    conn = mysql.connector.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DATABASE,
        charset='utf8mb4',
    )
    cursor = conn.cursor(dictionary=True)

    # ── Check if already seeded ──
    cursor.execute("SELECT COUNT(*) as c FROM users")
    if cursor.fetchone()['c'] > 0:
        print("[Seed] Database already has data. Skipping.")
        cursor.close()
        conn.close()
        return

    print("[Seed] Populating database with demo data...")

    # ── Categories ──
    categories = [
        ('Groceries', 'groceries', 'Fresh groceries and daily essentials', '🛒', '#22c55e', 1),
        ('Food & Dining', 'food-dining', 'Restaurants, cafes, and food delivery', '🍕', '#ef4444', 2),
        ('Laundry', 'laundry', 'Dry cleaning and laundry services', '👔', '#3b82f6', 3),
        ('Home Repair', 'home-repair', 'Plumbing, electrical, and general repairs', '🔧', '#f59e0b', 4),
        ('Electronics', 'electronics', 'Gadgets, accessories, and repair', '📱', '#8b5cf6', 5),
        ('Health & Wellness', 'health-wellness', 'Pharmacy, fitness, and wellness', '💊', '#06b6d4', 6),
        ('Beauty & Salon', 'beauty-salon', 'Haircuts, spa, and beauty services', '💇', '#ec4899', 7),
        ('Pet Care', 'pet-care', 'Pet food, grooming, and vet services', '🐾', '#84cc16', 8),
    ]
    cursor.executemany(
        "INSERT INTO categories (name, slug, description, icon, color, sort_order) VALUES (%s,%s,%s,%s,%s,%s)",
        categories
    )
    conn.commit()

    # ── Admin user ──
    admin_hash = generate_password_hash('admin123')
    cursor.execute(
        "INSERT INTO users (email, password_hash, full_name, phone, role) VALUES (%s,%s,%s,%s,%s)",
        ('admin@localmart.com', admin_hash, 'Platform Admin', '9999999999', 'admin')
    )
    conn.commit()

    # ── Customer user ──
    cust_hash = generate_password_hash('customer123')
    cursor.execute(
        "INSERT INTO users (email, password_hash, full_name, phone, role) VALUES (%s,%s,%s,%s,%s)",
        ('customer@demo.com', cust_hash, 'Demo Customer', '8888888888', 'customer')
    )
    conn.commit()
    cursor.execute("SELECT LAST_INSERT_ID() as id")
    customer_id = cursor.fetchone()['id']

    # ── Vendors ──
    # Using coordinates around a central point (Bangalore, India as example)
    vendors_data = [
        {
            'email': 'freshmart@demo.com', 'name': 'FreshMart Groceries',
            'desc': 'Premium fresh fruits, vegetables, and daily essentials delivered from local farms.',
            'category': 'groceries', 'lat': 12.9716, 'lng': 77.5946,
            'address': '42 MG Road, Bangalore', 'rating': 4.5,
            'products': [
                ('Organic Bananas', 'Fresh organic bananas, 1 dozen', 49.00, 'dozen', 120),
                ('Basmati Rice 5kg', 'Premium aged basmati rice', 345.00, 'pack', 80),
                ('Fresh Milk 1L', 'Farm-fresh pasteurized milk', 56.00, 'litre', 200),
                ('Whole Wheat Bread', 'Freshly baked whole wheat bread', 42.00, 'loaf', 50),
                ('Eggs (12 pack)', 'Free-range country eggs', 78.00, 'pack', 150),
                ('Olive Oil 500ml', 'Extra virgin cold-pressed olive oil', 425.00, 'bottle', 35),
            ]
        },
        {
            'email': 'spicekitchen@demo.com', 'name': 'Spice Kitchen',
            'desc': 'Authentic Indian cuisine made with traditional spices and recipes.',
            'category': 'food-dining', 'lat': 12.9750, 'lng': 77.5900,
            'address': '15 Brigade Road, Bangalore', 'rating': 4.7,
            'products': [
                ('Butter Chicken', 'Creamy tomato-based chicken curry', 260.00, 'plate', 30),
                ('Paneer Tikka', 'Grilled cottage cheese with spices', 220.00, 'plate', 25),
                ('Biryani (Chicken)', 'Hyderabadi-style dum biryani', 280.00, 'plate', 40),
                ('Masala Dosa', 'Crispy dosa with potato filling', 120.00, 'plate', 50),
                ('Gulab Jamun (4pc)', 'Sweet milk dumplings in sugar syrup', 80.00, 'plate', 60),
            ]
        },
        {
            'email': 'sparkclean@demo.com', 'name': 'SparkClean Laundry',
            'desc': 'Professional dry cleaning and laundry with free pickup and delivery.',
            'category': 'laundry', 'lat': 12.9680, 'lng': 77.5980,
            'address': '78 Residency Road, Bangalore', 'rating': 4.3,
            'products': [
                ('Wash & Fold (per kg)', 'Machine wash with premium detergent', 59.00, 'kg', 999),
                ('Dry Cleaning — Suit', 'Professional dry clean for suits', 350.00, 'piece', 999),
                ('Dry Cleaning — Dress', 'Delicate fabric dry cleaning', 250.00, 'piece', 999),
                ('Iron Only (per piece)', 'Steam press ironing', 15.00, 'piece', 999),
                ('Shoe Cleaning', 'Deep clean and polish for shoes', 199.00, 'pair', 50),
            ]
        },
        {
            'email': 'fixitpro@demo.com', 'name': 'FixIt Pro Services',
            'desc': 'Expert plumbing, electrical, and carpentry services at your doorstep.',
            'category': 'home-repair', 'lat': 12.9650, 'lng': 77.6000,
            'address': '9 Koramangala, Bangalore', 'rating': 4.1,
            'products': [
                ('Plumbing — Basic', 'Tap repair, pipe fixing, leak sealing', 299.00, 'visit', 10),
                ('Electrical — Wiring', 'Switch board, wiring, MCB repair', 399.00, 'visit', 8),
                ('Carpentry — Furniture', 'Furniture assembly and repair', 499.00, 'visit', 5),
                ('Painting — Room', 'Single room interior painting', 2499.00, 'room', 3),
                ('AC Service', 'Split AC deep cleaning and gas refill', 699.00, 'unit', 6),
            ]
        },
        {
            'email': 'gadgetzone@demo.com', 'name': 'GadgetZone Electronics',
            'desc': 'Latest gadgets, accessories, and expert device repair services.',
            'category': 'electronics', 'lat': 12.9780, 'lng': 77.5850,
            'address': '33 Commercial Street, Bangalore', 'rating': 4.4,
            'products': [
                ('USB-C Cable (1m)', 'Braided fast-charging cable', 299.00, 'piece', 200),
                ('Wireless Earbuds', 'Bluetooth 5.3 TWS earbuds with ANC', 1499.00, 'piece', 45),
                ('Phone Screen Guard', 'Tempered glass screen protector', 199.00, 'piece', 300),
                ('Phone Repair — Screen', 'Screen replacement for smartphones', 1999.00, 'service', 10),
                ('Laptop Charger Universal', '65W universal laptop charger', 899.00, 'piece', 30),
            ]
        },
        {
            'email': 'wellness@demo.com', 'name': 'CareFirst Pharmacy',
            'desc': 'Certified pharmacy with wellness products and health consultations.',
            'category': 'health-wellness', 'lat': 12.9700, 'lng': 77.6050,
            'address': '56 Indiranagar, Bangalore', 'rating': 4.6,
            'products': [
                ('Paracetamol 500mg', 'Strip of 10 tablets', 25.00, 'strip', 500),
                ('Vitamin C 1000mg', 'Effervescent tablets, tube of 20', 180.00, 'tube', 120),
                ('Hand Sanitizer 200ml', 'Alcohol-based sanitizer', 89.00, 'bottle', 200),
                ('Digital Thermometer', 'Accurate digital thermometer', 249.00, 'piece', 40),
                ('First Aid Kit', 'Complete home first aid kit', 599.00, 'kit', 25),
            ]
        },
    ]

    # Get category IDs
    cursor.execute("SELECT id, slug FROM categories")
    cat_map = {row['slug']: row['id'] for row in cursor.fetchall()}

    for v in vendors_data:
        # Create vendor user
        vhash = generate_password_hash('vendor123')
        cursor.execute(
            "INSERT INTO users (email, password_hash, full_name, phone, role) VALUES (%s,%s,%s,%s,%s)",
            (v['email'], vhash, v['name'], '7777777777', 'vendor')
        )
        conn.commit()
        cursor.execute("SELECT LAST_INSERT_ID() as id")
        user_id = cursor.fetchone()['id']

        # Create vendor profile
        cursor.execute(
            """INSERT INTO vendor_profiles
               (user_id, store_name, description, category_id, address, latitude, longitude,
                service_radius_km, is_open, status, rating)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (user_id, v['name'], v['desc'], cat_map.get(v['category']),
             v['address'], v['lat'], v['lng'], 5.0, True, 'approved', v['rating'])
        )
        conn.commit()
        cursor.execute("SELECT LAST_INSERT_ID() as id")
        vendor_id = cursor.fetchone()['id']

        # Create products and inventory
        for p in v['products']:
            cursor.execute(
                """INSERT INTO products (vendor_id, name, description, price, unit)
                   VALUES (%s,%s,%s,%s,%s)""",
                (vendor_id, p[0], p[1], p[2], p[3])
            )
            conn.commit()
            cursor.execute("SELECT LAST_INSERT_ID() as id")
            product_id = cursor.fetchone()['id']

            stock = p[4]
            status = 'in_stock' if stock > 5 else ('low_stock' if stock > 0 else 'out_of_stock')
            cursor.execute(
                """INSERT INTO inventory (product_id, stock_quantity, low_stock_threshold, status)
                   VALUES (%s,%s,%s,%s)""",
                (product_id, stock, 5, status)
            )
            conn.commit()

    print("[Seed] OK - Created 8 categories, 1 admin, 1 customer, 6 vendors with products.")
    print("[Seed] Login credentials:")
    print("  Admin:    admin@localmart.com / admin123")
    print("  Customer: customer@demo.com / customer123")
    print("  Vendors:  freshmart@demo.com / vendor123")

    cursor.close()
    conn.close()


if __name__ == '__main__':
    seed()
