"""
init_graph.py – Standalone script to bootstrap Neo4j schema & seed sample data.

Usage:
    python manage.py shell < api/init_graph.py
"""

import os
import django
import csv
from collections import defaultdict

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

# Only set NEO4J_URI to localhost if it's not already set
if 'NEO4J_URI' not in os.environ:
    os.environ['NEO4J_URI'] = 'bolt://localhost:7687'

django.setup()

from api.graph_db import (
    get_driver, init_schema,
    ensure_user, ensure_product, record_view,
    upsert_interaction_weight
)

PRODUCT_CAT_MAP = {
    1: ("iPhone 15 Pro Max 256GB", "Điện Tử"),
    2: ("Samsung Galaxy S24 Ultra", "Điện Tử"),
    3: ("MacBook Air M3 15 inch", "Điện Tử"),
    4: ("Tai nghe Sony WH-1000XM5", "Điện Tử"),
    5: ("Bàn phím cơ Keychron K8 Pro", "Điện Tử"),
    6: ("Áo Polo Nam Classic Fit", "Thời Trang"),
    7: ("Giày Nike Air Max 90", "Thời Trang"),
    8: ("Balo Laptop Tomtoc Premium", "Thời Trang"),
    9: ("Nồi chiên không dầu Philips HD9200", "Gia Dụng"),
    10: ("Robot hút bụi Xiaomi Vacuum X20+", "Gia Dụng"),
    11: ("Đắc Nhân Tâm (Bìa cứng)", "Sách"),
    12: ("Clean Code — Mã Sạch", "Sách"),
    13: ("Combo Trà Oolong Đài Loan Cao Cấp", "Thực Phẩm & Đồ Uống"),
    14: ("Nước hoa Chanel N°5 EDP 100ml", "Mỹ Phẩm & Chăm Sóc"),
    15: ("Set Skincare Laneige Water Bank", "Mỹ Phẩm & Chăm Sóc"),
}

WEIGHTS = {
    "view": 1,
    "search": 2,
    "click": 2,
    "wishlist": 3,
    "add_to_cart": 4,
    "remove_from_cart": -1,
    "purchase": 5,
    "rate": 3
}

print("=" * 60)
print("  Neo4j Schema & Seed Data from CSV")
print("=" * 60)

init_schema()

driver = get_driver()
with driver.session() as session:
    print("Creating products in Neo4j...")
    for pid, (name, cat) in PRODUCT_CAT_MAP.items():
        session.execute_write(ensure_product, pid, name, cat)

    print("Loading CSV interactions from data_user500.csv...")
    user_weights = defaultdict(float)
    
    csv_path = "data_user500.csv"
    if not os.path.exists(csv_path):
        print(f"File {csv_path} not found! Run generate_data.py first.")
    else:
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                uid = int(row['user_id'])
                pid = int(row['product_id'])
                action = row['action']
                w = WEIGHTS.get(action, 0)
                user_weights[(uid, pid)] += w
                
        print("Ensuring 500 users exist...")
        for u in range(1, 501):
            session.execute_write(ensure_user, u, f"User {u}")
            
        print("Writing interactions/weights to Neo4j...")
        count = 0
        for (uid, pid), weight in user_weights.items():
            session.execute_write(record_view, uid, pid)
            session.execute_write(upsert_interaction_weight, uid, pid, weight)
            count += 1
            if count % 1000 == 0:
                print(f" -> Processed {count} unique interactions...")
                
        print(f"Total {count} unique interactions mapped in Graph.")

print("\n✅ Done! Neo4j is ready with CSV Data.")
