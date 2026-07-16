import sqlite3
import random
from datetime import datetime, timedelta

def create_database():
    conn = sqlite3.connect('shopsphere.db')
    cursor = conn.cursor()

    # Drop tables if they exist to start fresh
    cursor.execute("DROP TABLE IF EXISTS order_items;")
    cursor.execute("DROP TABLE IF EXISTS orders;")
    cursor.execute("DROP TABLE IF EXISTS web_sessions;")
    cursor.execute("DROP TABLE IF EXISTS products;")
    cursor.execute("DROP TABLE IF EXISTS users;")

    # 1. Create Users Table
    cursor.execute("""
    CREATE TABLE users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        signup_date TEXT NOT NULL,
        country TEXT NOT NULL,
        acquisition_channel TEXT NOT NULL
    );
    """)

    # 2. Create Products Table
    cursor.execute("""
    CREATE TABLE products (
        product_id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_name TEXT NOT NULL,
        category TEXT NOT NULL,
        price REAL NOT NULL,
        cost REAL NOT NULL,
        stock_quantity INTEGER NOT NULL
    );
    """)

    # 3. Create Orders Table
    cursor.execute("""
    CREATE TABLE orders (
        order_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        order_date TEXT NOT NULL,
        status TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    );
    """)

    # 4. Create Order Items Table
    cursor.execute("""
    CREATE TABLE order_items (
        order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        unit_price REAL NOT NULL,
        discount REAL NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(order_id),
        FOREIGN KEY (product_id) REFERENCES products(product_id)
    );
    """)

    # 5. Create Web Sessions Table
    cursor.execute("""
    CREATE TABLE web_sessions (
        session_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        session_date TEXT NOT NULL,
        device TEXT NOT NULL,
        pages_viewed INTEGER NOT NULL,
        added_to_cart INTEGER NOT NULL, -- 0 or 1
        purchased INTEGER NOT NULL, -- 0 or 1
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    );
    """)

    conn.commit()
    conn.close()
    print("Database tables created successfully!")

def populate_database():
    conn = sqlite3.connect('shopsphere.db')
    cursor = conn.cursor()

    random.seed(42)  # For deterministic data generation

    # --- POPULATE PRODUCTS ---
    categories_products = {
        'Electronics': [
            ('Quantum Headphones', 99.99, 45.00),
            ('Aura Smartwatch', 199.99, 90.00),
            ('Vortex Bluetooth Speaker', 59.99, 25.00),
            ('Titan Charging Dock', 29.99, 12.00),
            ('Helix Wireless Mouse', 39.99, 16.00),
            ('Apex Mechanical Keyboard', 129.99, 60.00)
        ],
        'Apparel': [
            ('EcoThread Organic Tee', 24.99, 8.00),
            ('FlexFit Athletic Shorts', 34.99, 12.00),
            ('AeroWeave Running Jacket', 79.99, 30.00),
            ('Summit Waterproof Boots', 149.99, 65.00),
            ('Stratus Wool Scarf', 19.99, 7.00),
            ('Nimbus Denim Jeans', 59.99, 22.00)
        ],
        'Home & Kitchen': [
            ('BrewMaster Drip Coffee Maker', 89.99, 40.00),
            ('AeroFry Digital Air Fryer', 119.99, 50.00),
            ('TerraCotta Ceramic Cookware Set', 189.99, 85.00),
            ('Solas LED Desk Lamp', 34.99, 14.00),
            ('HydroFlask Insulated Tumbler', 29.99, 10.00),
            ('PureAir HEPA Air Purifier', 149.99, 70.00)
        ],
        'Beauty': [
            ('GlowRadiance Vitamin C Serum', 45.00, 15.00),
            ('HydraDew Moisturizing Cream', 38.00, 12.00),
            ('SilkSoft Clay Face Mask', 22.00, 6.00),
            ('Botanical Essence Shampoo', 18.50, 5.00),
            ('MineralSun SPF 50 Sunscreen', 26.00, 8.00)
        ],
        'Sports': [
            ('ZenAlign Yoga Mat', 29.99, 10.00),
            ('IronGrip Adjustable Dumbbells', 249.99, 110.00),
            ('TrailBlaze Hydration Pack', 49.99, 20.00),
            ('VeloSafe Cycling Helmet', 69.99, 28.00),
            ('SpikeHit Beach Volleyball Set', 39.99, 15.00)
        ]
    }

    products_list = []
    for category, items in categories_products.items():
        for name, price, cost in items:
            stock = random.randint(20, 200)
            cursor.execute(
                "INSERT INTO products (product_name, category, price, cost, stock_quantity) VALUES (?, ?, ?, ?, ?);",
                (name, category, price, cost, stock)
            )
            # Fetch last inserted product_id
            product_id = cursor.lastrowid
            products_list.append({
                'id': product_id,
                'name': name,
                'category': category,
                'price': price,
                'cost': cost
            })

    # --- POPULATE USERS ---
    first_names = ['Liam', 'Olivia', 'Noah', 'Emma', 'Oliver', 'Ava', 'Elijah', 'Charlotte', 'William', 'Sophia', 
                   'James', 'Amelia', 'Benjamin', 'Isabella', 'Lucas', 'Mia', 'Henry', 'Evelyn', 'Alexander', 'Harper',
                   'Mason', 'Camila', 'Michael', 'Gianna', 'Ethan', 'Abigail', 'Daniel', 'Luna', 'Jacob', 'Ella']
    last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez',
                  'Hernandez', 'Lopez', 'Gonzalez', 'Wilson', 'Anderson', 'Thomas', 'Taylor', 'Moore', 'Jackson', 'Martin',
                  'Lee', 'Perez', 'Thompson', 'White', 'Harris', 'Sanchez', 'Clark', 'Ramirez', 'Lewis', 'Robinson']
    countries = ['United States', 'United Kingdom', 'Canada', 'Germany', 'France', 'Japan']
    channels = ['Google Ads', 'Organic Search', 'Facebook Ads', 'Email Campaign', 'Referral']

    start_date = datetime(2026, 1, 1)
    end_date = datetime(2026, 6, 30)
    delta_days = (end_date - start_date).days

    users_list = []
    email_set = set()

    for i in range(1200):  # Generate 1200 users
        fname = random.choice(first_names)
        lname = random.choice(last_names)
        # Handle duplicates in emails
        email = f"{fname.lower()}.{lname.lower()}{random.randint(10, 999)}@example.com"
        while email in email_set:
            email = f"{fname.lower()}.{lname.lower()}{random.randint(10, 999)}@example.com"
        email_set.add(email)

        # Distribute signup dates over the 6 months
        signup_dt = start_date + timedelta(days=random.randint(0, delta_days))
        signup_str = signup_dt.strftime('%Y-%m-%d')
        
        # Weighted country choice
        country = random.choices(countries, weights=[0.50, 0.15, 0.12, 0.10, 0.08, 0.05], k=1)[0]
        # Weighted channel choice
        channel = random.choices(channels, weights=[0.30, 0.25, 0.20, 0.15, 0.10], k=1)[0]

        cursor.execute(
            "INSERT INTO users (first_name, last_name, email, signup_date, country, acquisition_channel) VALUES (?, ?, ?, ?, ?, ?);",
            (fname, lname, email, signup_str, country, channel)
        )
        user_id = cursor.lastrowid
        users_list.append({
            'id': user_id,
            'signup_date': signup_dt,
            'channel': channel
        })

    # --- POPULATE ORDERS & ORDER ITEMS ---
    # We will simulate order behaviors. 
    # Not all users make a purchase (e.g., 60% purchase rate, some purchase multiple times)
    order_statuses = ['Completed', 'Completed', 'Completed', 'Completed', 'Completed', 'Completed', 'Completed', 'Completed',
                      'Cancelled', 'Returned', 'Processing']
    
    # We will generate about 2500 orders
    orders_created = []
    
    for user in users_list:
        uid = user['id']
        signup_dt = user['signup_date']
        
        # Determine number of orders for this user
        num_orders = random.choices([0, 1, 2, 3, 4], weights=[0.35, 0.40, 0.15, 0.07, 0.03], k=1)[0]
        
        for ord_idx in range(num_orders):
            # Order date must be after signup date
            days_after_signup = random.randint(0, 45)  # typically buy soon, or sometimes later
            order_dt = signup_dt + timedelta(days=days_after_signup, hours=random.randint(8, 22), minutes=random.randint(0, 59))
            
            # Bound order date to our dataset boundary
            if order_dt > end_date:
                order_dt = end_date - timedelta(minutes=random.randint(10, 120))
                
            order_str = order_dt.strftime('%Y-%m-%d %H:%M:%S')
            status = random.choice(order_statuses)

            cursor.execute(
                "INSERT INTO orders (user_id, order_date, status) VALUES (?, ?, ?);",
                (uid, order_str, status)
            )
            order_id = cursor.lastrowid
            
            # Generate items for this order
            num_items = random.choices([1, 2, 3, 4], weights=[0.55, 0.30, 0.10, 0.05], k=1)[0]
            selected_products = random.sample(products_list, num_items)
            
            for prod in selected_products:
                qty = random.choices([1, 2, 3], weights=[0.85, 0.10, 0.05], k=1)[0]
                price = prod['price']
                # Discounts are 0, 5%, 10%, 15%, 20%, 30%
                discount = random.choices([0.0, 0.05, 0.10, 0.15, 0.20, 0.30], weights=[0.60, 0.10, 0.10, 0.10, 0.05, 0.05], k=1)[0]
                
                cursor.execute(
                    "INSERT INTO order_items (order_id, product_id, quantity, unit_price, discount) VALUES (?, ?, ?, ?, ?);",
                    (order_id, prod['id'], qty, price, discount)
                )
            
            orders_created.append({
                'order_id': order_id,
                'user_id': uid,
                'order_date': order_dt,
                'status': status
            })

    # --- POPULATE WEB SESSIONS ---
    # We want web sessions to represent traffic.
    # Users will have multiple sessions.
    # Sessions can be "Purchased = 1" (which matches a completed/processing order),
    # or "Added to Cart = 1, Purchased = 0", or just "Pages viewed only".
    # Devices: Desktop, Mobile, Tablet
    devices = ['Desktop', 'Mobile', 'Tablet']
    
    # Generate around 8,000 sessions
    # First, let's make sure every order has a corresponding web session on the order date
    session_count = 0
    
    # We will track user sessions to create high quality session histories
    for order in orders_created:
        uid = order['user_id']
        ord_date = order['order_date']
        status = order['status']
        
        # Corresponding session
        session_dt = ord_date.strftime('%Y-%m-%d')
        device = random.choices(devices, weights=[0.40, 0.50, 0.10], k=1)[0]
        pages = random.randint(5, 20)
        
        # If order completed or processing, session purchased = 1
        # If cancelled or returned, let's still mark purchased = 1 (since the transaction took place)
        purchased = 1
        added_to_cart = 1
        
        cursor.execute(
            "INSERT INTO web_sessions (user_id, session_date, device, pages_viewed, added_to_cart, purchased) VALUES (?, ?, ?, ?, ?, ?);",
            (uid, session_dt, device, pages, added_to_cart, purchased)
        )
        session_count += 1

    # Now create organic sessions (browsing sessions with no purchase, or add to cart but no purchase)
    for user in users_list:
        uid = user['id']
        signup_dt = user['signup_date']
        
        # Each user has between 2 and 12 sessions
        num_sessions = random.randint(2, 12)
        
        for s_idx in range(num_sessions):
            # Session date is signup_date + random days
            days_offset = random.randint(-1, 60)  # some sessions might be slightly before signup (landing session)
            s_date = signup_dt + timedelta(days=days_offset)
            
            # Clamp to range
            if s_date < start_date:
                s_date = start_date
            if s_date > end_date:
                s_date = end_date
                
            s_date_str = s_date.strftime('%Y-%m-%d')
            device = random.choices(devices, weights=[0.35, 0.50, 0.15], k=1)[0]
            
            # Funnel odds
            # 70% just view pages
            # 20% add to cart but don't buy
            # 10% buy (which could be another purchase or duplicate session purchase, which is fine)
            funnel_path = random.choices(['view_only', 'cart_only', 'purchase'], weights=[0.70, 0.22, 0.08], k=1)[0]
            
            if funnel_path == 'view_only':
                pages = random.randint(1, 5)
                added_to_cart = 0
                purchased = 0
            elif funnel_path == 'cart_only':
                pages = random.randint(3, 10)
                added_to_cart = 1
                purchased = 0
            else:
                pages = random.randint(6, 18)
                added_to_cart = 1
                purchased = 1
                
            cursor.execute(
                "INSERT INTO web_sessions (user_id, session_date, device, pages_viewed, added_to_cart, purchased) VALUES (?, ?, ?, ?, ?, ?);",
                (uid, s_date_str, device, pages, added_to_cart, purchased)
            )
            session_count += 1

    conn.commit()
    
    # Query checking row counts
    cursor.execute("SELECT COUNT(*) FROM users;")
    u_cnt = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM products;")
    p_cnt = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM orders;")
    o_cnt = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM order_items;")
    oi_cnt = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM web_sessions;")
    s_cnt = cursor.fetchone()[0]

    conn.close()
    
    print("Database populated successfully!")
    print(f"Generated:")
    print(f" - {u_cnt} Users")
    print(f" - {p_cnt} Products")
    print(f" - {o_cnt} Orders")
    print(f" - {oi_cnt} Order Items")
    print(f" - {s_cnt} Web Sessions")

if __name__ == '__main__':
    create_database()
    populate_database()
