"""
seed_data.py — Multi-Product Shop Microservices Sample Data Seeder
Run: python seed_data.py
Requires all services to be running (docker-compose up).
"""

import requests
import json
import sys

BASE = "http://localhost"
PORTS = {
    "staff":    8001,
    "manager":  8002,
    "customer": 8003,
    "catalog":  8004,
    "product":  8005,
    "cart":     8006,
    "order":    8007,
    "ship":     8008,
    "pay":      8009,
    "review":   8010,
    "recommend":8011,
}

def url(service, path=""):
    return f"{BASE}:{PORTS[service]}/{path}"

def post(service, path, data):
    try:
        r = requests.post(url(service, path), json=data, timeout=5)
        if r.status_code in (200, 201):
            print(f"  ✅ {service}/{path} → {r.status_code}")
            return r.json()
        else:
            print(f"  ⚠️  {service}/{path} → {r.status_code}: {r.text[:120]}")
            return None
    except Exception as e:
        print(f"  ❌ {service}/{path} FAILED: {e}")
        return None

# ─────────────────────────────────────────────
print("\n📌 Seeding Staff...")
staff_data = [
    {"name": "Nguyễn Văn An", "email": "an.nguyen@shop.vn", "role": "warehouse"},
    {"name": "Trần Thị Bích", "email": "bich.tran@shop.vn", "role": "warehouse"},
    {"name": "Lê Minh Châu", "email": "chau.le@shop.vn", "role": "customer_support"},
]
for s in staff_data:
    post("staff", "staffs/", s)

# ─────────────────────────────────────────────
print("\n📌 Seeding Managers...")
manager_data = [
    {"name": "Phạm Quốc Dũng", "email": "dung.pham@shop.vn", "department": "Operations"},
    {"name": "Hoàng Thị Lan", "email": "lan.hoang@shop.vn", "department": "Marketing"},
]
for m in manager_data:
    post("manager", "managers/", m)

# ─────────────────────────────────────────────
print("\n📌 Seeding Customers...")
customer_data = [
    {"name": "Minh Tuấn",   "email": "tuan.minh@gmail.com",   "phone": "0901234567", "address": "12 Lý Thường Kiệt, Hà Nội"},
    {"name": "Thu Hương",   "email": "huong.thu@gmail.com",   "phone": "0912345678", "address": "45 Nguyễn Huệ, Tp.HCM"},
    {"name": "Văn Đức",     "email": "duc.van@gmail.com",     "phone": "0923456789", "address": "89 Trần Phú, Đà Nẵng"},
    {"name": "Ngọc Mai",    "email": "mai.ngoc@gmail.com",    "phone": "0934567890", "address": "33 Phan Đình Phùng, Cần Thơ"},
    {"name": "Quang Khải",  "email": "khai.quang@gmail.com",  "phone": "0945678901", "address": "7 Đinh Tiên Hoàng, Huế"},
]
for c in customer_data:
    post("customer", "customers/", c)

# ─────────────────────────────────────────────
print("\n📌 Seeding Catalog (Categories + Tags)...")
categories = [
    {"name": "Điện Tử",              "description": "Điện thoại, laptop, tai nghe, phụ kiện công nghệ"},
    {"name": "Thời Trang",           "description": "Quần áo, giày dép, túi xách, phụ kiện thời trang"},
    {"name": "Gia Dụng",             "description": "Đồ gia dụng, nhà bếp, nội thất, thiết bị thông minh"},
    {"name": "Sách",                 "description": "Sách văn học, kỹ năng, kinh tế, lập trình"},
    {"name": "Thực Phẩm & Đồ Uống", "description": "Trà, cà phê, đồ ăn vặt, thực phẩm chức năng"},
    {"name": "Mỹ Phẩm & Chăm Sóc",  "description": "Skincare, makeup, nước hoa, chăm sóc cá nhân"},
]
cat_ids = []
for c in categories:
    r = post("catalog", "categories/", c)
    if r: cat_ids.append(r.get("id", len(cat_ids)+1))

tag_data = [
    {"name": "bestseller"}, {"name": "new-arrival"}, {"name": "sale"},
    {"name": "premium"}, {"name": "trending"}, {"name": "eco-friendly"},
]
for t in tag_data:
    post("catalog", "tags/", t)

# ─────────────────────────────────────────────
print("\n📌 Seeding Products...")
products = [
    # Điện Tử (cat 1)
    {"name": "iPhone 15 Pro Max 256GB",       "brand": "Apple",     "sku": "APPL-IP15PM-256",  "price": 29990000, "stock": 50,  "category_id": 1, "description": "Chip A17 Pro, camera 48MP, màn hình Super Retina XDR 6.7 inch, titanium design.", "weight": 221},
    {"name": "Samsung Galaxy S24 Ultra",      "brand": "Samsung",   "sku": "SAM-GS24U-256",   "price": 25990000, "stock": 40,  "category_id": 1, "description": "Snapdragon 8 Gen 3, S Pen tích hợp, camera 200MP, AI Galaxy features.", "weight": 233},
    {"name": "MacBook Air M3 15 inch",        "brand": "Apple",     "sku": "APPL-MBA-M3-15",  "price": 27490000, "stock": 25,  "category_id": 1, "description": "Chip Apple M3, 8GB RAM, 256GB SSD, màn hình Liquid Retina, pin 18 giờ.", "weight": 1510},
    {"name": "Tai nghe Sony WH-1000XM5",      "brand": "Sony",      "sku": "SONY-WH1000XM5",  "price": 7490000,  "stock": 60,  "category_id": 1, "description": "Chống ồn chủ động hàng đầu, 30 giờ pin, driver 30mm, LDAC Hi-Res Audio.", "weight": 250},
    {"name": "Bàn phím cơ Keychron K8 Pro",   "brand": "Keychron",  "sku": "KEY-K8PRO-RGB",   "price": 2190000,  "stock": 80,  "category_id": 1, "description": "Layout TKL, hot-swappable, Bluetooth 5.1/USB-C, RGB backlight, PBT keycaps.", "weight": 1050},

    # Thời Trang (cat 2)
    {"name": "Áo Polo Nam Classic Fit",       "brand": "Polo Ralph Lauren", "sku": "PRL-POLO-M-NV",  "price": 350000,   "stock": 200, "category_id": 2, "description": "Áo polo cotton 100%, cổ bẻ, logo thêu. Phong cách lịch lãm, thoáng mát.", "weight": 280},
    {"name": "Giày Nike Air Max 90",          "brand": "Nike",      "sku": "NIKE-AM90-WHT-42", "price": 3200000,  "stock": 70,  "category_id": 2, "description": "Đệm Air Max visible, upper da và mesh, đế waffle, phong cách retro iconic.", "weight": 340},
    {"name": "Balo Laptop Tomtoc Premium",    "brand": "Tomtoc",    "sku": "TOMT-BALO-15-BK", "price": 890000,   "stock": 100, "category_id": 2, "description": "Vừa laptop 15.6 inch, chống nước, nhiều ngăn tiện dụng, đệm lưng thoáng khí.", "weight": 850},

    # Gia Dụng (cat 3)
    {"name": "Nồi chiên không dầu Philips HD9200", "brand": "Philips", "sku": "PHIL-AF-HD9200", "price": 2890000,  "stock": 45,  "category_id": 3, "description": "Dung tích 4.1L, công nghệ Rapid Air, 7 chương trình nấu, không BPA.", "weight": 4500},
    {"name": "Robot hút bụi Xiaomi Vacuum X20+", "brand": "Xiaomi",   "sku": "XMI-VAC-X20PLUS", "price": 5490000,  "stock": 30,  "category_id": 3, "description": "Lực hút 6000Pa, tự đổ rác, lau nhà thông minh, LiDAR navigation.", "weight": 3800},

    # Sách (cat 4)
    {"name": "Đắc Nhân Tâm (Bìa cứng)",      "brand": "First News", "sku": "BOOK-DNT-HC",     "price": 88000,    "stock": 300, "category_id": 4, "description": "Cuốn sách về nghệ thuật giao tiếp và ảnh hưởng người khác, bán chạy nhất mọi thời đại. Tác giả: Dale Carnegie.", "weight": 350},
    {"name": "Clean Code — Mã Sạch",          "brand": "NXB Trẻ",   "sku": "BOOK-CLEANCODE",  "price": 245000,   "stock": 45,  "category_id": 4, "description": "Hướng dẫn viết code sạch, dễ bảo trì — kinh thánh của lập trình viên. Tác giả: Robert C. Martin.", "weight": 450},

    # Thực Phẩm & Đồ Uống (cat 5)
    {"name": "Combo Trà Oolong Đài Loan Cao Cấp", "brand": "TenRen", "sku": "TENR-OOLONG-CB",  "price": 189000,   "stock": 150, "category_id": 5, "description": "Set 3 gói trà Oolong nguyên lá, hương thơm tự nhiên, đóng gói chân không.", "weight": 300},

    # Mỹ Phẩm & Chăm Sóc (cat 6)
    {"name": "Nước hoa Chanel N°5 EDP 100ml", "brand": "Chanel",    "sku": "CHAN-N5-EDP100",  "price": 3500000,  "stock": 20,  "category_id": 6, "description": "Hương hoa cổ điển biểu tượng, nốt hương: May Rose, Jasmine, Sandalwood.", "weight": 250},
    {"name": "Set Skincare Laneige Water Bank", "brand": "Laneige",  "sku": "LANE-WB-SET",     "price": 1250000,  "stock": 55,  "category_id": 6, "description": "Bộ dưỡng ẩm 4 bước: toner, serum, kem dưỡng, mặt nạ ngủ. Công nghệ Blue Hyaluronic Acid.", "weight": 520},
]
product_ids = []
for p in products:
    r = post("product", "products/", p)
    if r: product_ids.append(r.get("id", len(product_ids)+1))

# ─────────────────────────────────────────────
print("\n📌 Seeding Carts (add items to customer carts)...")
# Uses the CartViewSet.add_item action: POST /carts/{customer_id}/items/
# This auto-creates the Cart and fetches product price from product-service.
cart_seed = [
    {"customer_id": 1, "product_id": 1,  "quantity": 1},   # iPhone
    {"customer_id": 1, "product_id": 4,  "quantity": 1},   # Sony headphones
    {"customer_id": 1, "product_id": 11, "quantity": 2},   # Đắc Nhân Tâm
    {"customer_id": 2, "product_id": 7,  "quantity": 1},   # Nike shoes
    {"customer_id": 2, "product_id": 14, "quantity": 1},   # Chanel perfume
    {"customer_id": 3, "product_id": 5,  "quantity": 2},   # Keychron keyboard
]
for item in cart_seed:
    cid = item["customer_id"]
    post("cart", f"carts/{cid}/items/", {"product_id": item["product_id"], "quantity": item["quantity"]})

# ─────────────────────────────────────────────
print("\n📌 Seeding Orders...")
# Uses the seed action: POST /orders/seed/ — includes items inline, sets status directly.
orders = [
    {"customer_id": 1, "status": "confirmed", "total_amount": 37480000, "payment_method": "credit_card", "shipping_address": "12 Lý Thường Kiệt, Hà Nội", "items": [
        {"product_id": 1,  "quantity": 1, "unit_price": 29990000},  # iPhone
        {"product_id": 4,  "quantity": 1, "unit_price": 7490000},   # Sony headphones
    ]},
    {"customer_id": 2, "status": "pending",   "total_amount": 6400000, "payment_method": "bank_transfer", "shipping_address": "45 Nguyễn Huệ, Tp.HCM", "items": [
        {"product_id": 7,  "quantity": 2, "unit_price": 3200000},   # Nike shoes x2
    ]},
    {"customer_id": 3, "status": "cancelled", "total_amount": 2190000, "payment_method": "cod", "shipping_address": "89 Trần Phú, Đà Nẵng", "items": [
        {"product_id": 5,  "quantity": 1, "unit_price": 2190000},   # Keychron
    ]},
    {"customer_id": 1, "status": "confirmed", "total_amount": 3588000, "payment_method": "e_wallet", "shipping_address": "12 Lý Thường Kiệt, Hà Nội", "items": [
        {"product_id": 11, "quantity": 1, "unit_price": 88000},     # Đắc Nhân Tâm
        {"product_id": 14, "quantity": 1, "unit_price": 3500000},   # Chanel N°5
    ]},
    {"customer_id": 4, "status": "confirmed", "total_amount": 8380000, "payment_method": "credit_card", "shipping_address": "33 Phan Đình Phùng, Cần Thơ", "items": [
        {"product_id": 9,  "quantity": 1, "unit_price": 2890000},   # Philips air fryer
        {"product_id": 10, "quantity": 1, "unit_price": 5490000},   # Xiaomi robot vacuum
    ]},
]
order_ids = []
for o in orders:
    r = post("order", "orders/seed/", o)
    if r:
        order_ids.append(r.get("id", len(order_ids)+1))

# ─────────────────────────────────────────────
print("\n📌 Seeding Payments...")
import uuid
payments = [
    {"order_id": 1, "customer_id": 1, "amount": 37480000, "method": "credit_card",  "status": "success",  "transaction_id": str(uuid.uuid4())[:16]},
    {"order_id": 2, "customer_id": 2, "amount": 6400000,  "method": "bank_transfer","status": "pending",  "transaction_id": ""},
    {"order_id": 4, "customer_id": 1, "amount": 3588000,  "method": "e_wallet",     "status": "success",  "transaction_id": str(uuid.uuid4())[:16]},
    {"order_id": 5, "customer_id": 4, "amount": 8380000,  "method": "credit_card",  "status": "success",  "transaction_id": str(uuid.uuid4())[:16]},
]
for p in payments:
    post("pay", "payments/", p)

# ─────────────────────────────────────────────
print("\n📌 Seeding Shipments...")
import random, string
def tracking():
    return "VN" + "".join(random.choices(string.digits, k=10))

shipments = [
    {"order_id": 1, "customer_id": 1, "address": "12 Lý Thường Kiệt, Hà Nội",       "status": "delivered", "tracking_code": tracking()},
    {"order_id": 2, "customer_id": 2, "address": "45 Nguyễn Huệ, Tp.HCM",           "status": "pending",   "tracking_code": ""},
    {"order_id": 4, "customer_id": 1, "address": "12 Lý Thường Kiệt, Hà Nội",       "status": "shipping",  "tracking_code": tracking()},
    {"order_id": 5, "customer_id": 4, "address": "33 Phan Đình Phùng, Cần Thơ",     "status": "delivered", "tracking_code": tracking()},
]
for s in shipments:
    post("ship", "shipments/", s)

# ─────────────────────────────────────────────
print("\n📌 Seeding Reviews / Ratings...")
reviews = [
    {"customer_id": 1, "product_id": 1,  "rating": 5, "comment": "iPhone 15 Pro Max quá xịn! Camera chụp đẹp, chip A17 mượt mà."},
    {"customer_id": 1, "product_id": 4,  "rating": 5, "comment": "Chống ồn tuyệt vời, âm thanh Hi-Res sống động. Đáng mỗi đồng!"},
    {"customer_id": 1, "product_id": 11, "rating": 4, "comment": "Sách hay, bài học giao tiếp thực tiễn. Bìa cứng đẹp."},
    {"customer_id": 2, "product_id": 7,  "rating": 5, "comment": "Nike Air Max 90 đi cực êm, phong cách retro đẹp lắm."},
    {"customer_id": 2, "product_id": 14, "rating": 4, "comment": "Mùi hương Chanel No.5 sang trọng, lưu hương lâu."},
    {"customer_id": 3, "product_id": 5,  "rating": 4, "comment": "Bàn phím gõ sướng tay, hot-swap tiện lợi, RGB đẹp."},
    {"customer_id": 4, "product_id": 9,  "rating": 5, "comment": "Nồi chiên không dầu Philips nấu nhanh, đồ ăn giòn ngon."},
    {"customer_id": 4, "product_id": 10, "rating": 5, "comment": "Robot hút bụi Xiaomi khỏi phải quét nhà, navigation chính xác."},
    {"customer_id": 5, "product_id": 12, "rating": 5, "comment": "Clean Code là sách gối đầu giường của lập trình viên!"},
    {"customer_id": 5, "product_id": 3,  "rating": 4, "comment": "MacBook Air M3 nhẹ, pin lâu, màn hình đẹp. Rất hài lòng."},
]
for rv in reviews:
    post("review", "reviews/", rv)

# ─────────────────────────────────────────────
print("\n📌 Seeding AI Recommendations...")
recommendations = [
    {"customer_id": 1, "product_id": 5,  "score": 0.92, "reason": "Bạn thích công nghệ — bàn phím cơ Keychron sẽ hoàn thiện setup của bạn"},
    {"customer_id": 1, "product_id": 3,  "score": 0.88, "reason": "Dựa trên việc mua iPhone — MacBook Air M3 sẽ đồng bộ hoàn hảo"},
    {"customer_id": 1, "product_id": 9,  "score": 0.85, "reason": "Sản phẩm bán chạy — khách hàng tương tự yêu thích"},
    {"customer_id": 2, "product_id": 6,  "score": 0.90, "reason": "Bạn thích thời trang — áo Polo Classic rất phổ biến"},
    {"customer_id": 2, "product_id": 15, "score": 0.86, "reason": "Phù hợp với sở thích chăm sóc bản thân của bạn"},
    {"customer_id": 3, "product_id": 3,  "score": 0.94, "reason": "Bạn dùng bàn phím cơ — MacBook Air là bước tiếp theo hoàn hảo"},
    {"customer_id": 3, "product_id": 12, "score": 0.91, "reason": "Clean Code phải có trong tủ sách của mỗi lập trình viên"},
    {"customer_id": 4, "product_id": 13, "score": 0.87, "reason": "Bạn thích gia dụng — Trà Oolong rất hợp với bữa tối"},
    {"customer_id": 5, "product_id": 2,  "score": 0.89, "reason": "Galaxy S24 Ultra là lựa chọn tuyệt vời cho người yêu công nghệ"},
    {"customer_id": 5, "product_id": 8,  "score": 0.83, "reason": "Balo Tomtoc phù hợp khi bạn sở hữu MacBook"},
]
for rec in recommendations:
    post("recommend", "recommendations/", rec)

print("\n🎉 Seeding hoàn tất! Tất cả dữ liệu đã được nạp vào các microservice.\n")
