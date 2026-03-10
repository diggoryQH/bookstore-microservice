"""
seed_data.py — BookStore Microservices Sample Data Seeder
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
    "book":     8005,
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
    {"name": "Nguyễn Văn An", "email": "an.nguyen@bookstore.vn", "role": "librarian"},
    {"name": "Trần Thị Bích", "email": "bich.tran@bookstore.vn", "role": "warehouse"},
    {"name": "Lê Minh Châu", "email": "chau.le@bookstore.vn", "role": "customer_support"},
]
for s in staff_data:
    post("staff", "staffs/", s)

# ─────────────────────────────────────────────
print("\n📌 Seeding Managers...")
manager_data = [
    {"name": "Phạm Quốc Dũng", "email": "dung.pham@bookstore.vn", "department": "Operations"},
    {"name": "Hoàng Thị Lan", "email": "lan.hoang@bookstore.vn", "department": "Marketing"},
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
    {"name": "Văn Học",            "description": "Tiểu thuyết, truyện ngắn, thơ ca Việt Nam và thế giới"},
    {"name": "Khoa Học Công Nghệ", "description": "Lập trình, AI, Data Science, công nghệ mới"},
    {"name": "Kinh Tế & Kinh Doanh","description": "Quản trị, đầu tư, marketing, khởi nghiệp"},
    {"name": "Tâm Lý & Kỹ Năng",   "description": "Phát triển bản thân, kỹ năng mềm, tâm lý học"},
    {"name": "Lịch Sử & Địa Lý",   "description": "Lịch sử Việt Nam và thế giới, địa lý, du ký"},
]
cat_ids = []
for c in categories:
    r = post("catalog", "categories/", c)
    if r: cat_ids.append(r.get("id", len(cat_ids)+1))

tag_data = [
    {"name": "bestseller"}, {"name": "classic"}, {"name": "programming"},
    {"name": "self-help"}, {"name": "new-arrival"}, {"name": "sale"},
]
for t in tag_data:
    post("catalog", "tags/", t)

# ─────────────────────────────────────────────
print("\n📌 Seeding Books...")
books = [
    # Văn Học (cat 1)
    {"title": "Dế Mèn Phiêu Lưu Ký",    "author": "Tô Hoài",         "isbn": "9786041234560", "price": 65000,  "stock": 150, "category_id": 1, "description": "Tác phẩm kinh điển của văn học thiếu nhi Việt Nam về chú dế mèn phiêu lưu.",          "published_date": "1941-01-01"},
    {"title": "Số Đỏ",                   "author": "Vũ Trọng Phụng",  "isbn": "9786041234561", "price": 78000,  "stock": 80,  "category_id": 1, "description": "Tiểu thuyết trào phúng kinh điển phê phán xã hội thực dân nửa phong kiến.",             "published_date": "1936-01-01"},
    {"title": "Nỗi Buồn Chiến Tranh",    "author": "Bảo Ninh",        "isbn": "9786041234562", "price": 95000,  "stock": 60,  "category_id": 1, "description": "Tiểu thuyết nổi tiếng về chiến tranh Việt Nam qua góc nhìn của một cựu chiến binh.", "published_date": "1987-01-01"},
    {"title": "Cà Phê Cùng Tony",         "author": "Tony Buổi Sáng",  "isbn": "9786041234563", "price": 72000,  "stock": 200, "category_id": 4, "description": "Những câu chuyện truyền cảm hứng và bài học về cuộc sống từ góc nhìn thực tế.",       "published_date": "2014-01-01"},
    # CNTT (cat 2)
    {"title": "Clean Code",               "author": "Robert C. Martin","isbn": "9786041234564", "price": 245000, "stock": 45,  "category_id": 2, "description": "Hướng dẫn viết code sạch, dễ bảo trì — kinh thánh của lập trình viên.",                "published_date": "2008-01-01"},
    {"title": "Python Cơ Bản Đến Nâng Cao","author": "Nguyễn Minh Hiếu","isbn": "9786041234565", "price": 185000,"stock": 120, "category_id": 2, "description": "Học Python từ đầu đến thành thạo với 200 bài tập thực hành.",                         "published_date": "2022-06-15"},
    {"title": "Designing Data-Intensive Applications","author": "Martin Kleppmann","isbn": "9786041234566","price": 320000,"stock": 30,"category_id": 2,"description": "Kiến trúc hệ thống xử lý dữ liệu quy mô lớn.",                                    "published_date": "2017-03-01"},
    # Kinh tế (cat 3)
    {"title": "Nhà Giàu Không Dạy Con Làm Thuê","author": "Robert Kiyosaki","isbn": "9786041234567","price": 98000, "stock": 180,"category_id": 3,"description": "Bài học về tài chính cá nhân và tư duy giàu có.",                                         "published_date": "1997-04-01"},
    {"title": "Khởi Nghiệp Tinh Gọn",    "author": "Eric Ries",        "isbn": "9786041234568", "price": 135000, "stock": 75,  "category_id": 3, "description": "Phương pháp xây dựng startup hiệu quả bằng vòng lặp Build-Measure-Learn.",              "published_date": "2011-09-13"},
    # Tâm lý (cat 4)
    {"title": "Đắc Nhân Tâm",             "author": "Dale Carnegie",    "isbn": "9786041234569", "price": 88000,  "stock": 300, "category_id": 4, "description": "Cuốn sách về nghệ thuật giao tiếp và ảnh hưởng người khác bán chạy nhất mọi thời đại.", "published_date": "1936-11-01"},
    {"title": "Người Bán Hàng Vĩ Đại Nhất Thế Giới","author": "Og Mandino","isbn": "9786041234570","price": 82000,"stock": 90,"category_id": 4,"description": "Câu chuyện và bí quyết thành công trong kinh doanh.",                                         "published_date": "1968-01-01"},
    # Lịch sử (cat 5)
    {"title": "Lịch Sử Việt Nam Bằng Tranh","author": "Nhiều Tác Giả", "isbn": "9786041234571", "price": 158000, "stock": 50,  "category_id": 5, "description": "Bộ sách tranh kể về lịch sử hào hùng dân tộc Việt Nam.",                               "published_date": "2015-01-01"},
]
book_ids = []
for b in books:
    r = post("book", "books/", b)
    if r: book_ids.append(r.get("id", len(book_ids)+1))

# ─────────────────────────────────────────────
print("\n📌 Seeding Carts (add items to customer carts)...")
# Uses the CartViewSet.add_item action: POST /carts/{customer_id}/items/
# This auto-creates the Cart and fetches book price from book-service.
cart_seed = [
    {"customer_id": 1, "book_id": 1, "quantity": 2},
    {"customer_id": 1, "book_id": 5, "quantity": 1},
    {"customer_id": 1, "book_id": 10,"quantity": 1},
    {"customer_id": 2, "book_id": 8, "quantity": 1},
    {"customer_id": 2, "book_id": 9, "quantity": 2},
    {"customer_id": 3, "book_id": 6, "quantity": 3},
]
for item in cart_seed:
    cid = item["customer_id"]
    post("cart", f"carts/{cid}/items/", {"book_id": item["book_id"], "quantity": item["quantity"]})

# ─────────────────────────────────────────────
print("\n📌 Seeding Orders...")
# Uses the seed action: POST /orders/seed/ — includes items inline, sets status directly.
orders = [
    {"customer_id": 1, "status": "confirmed", "total_amount": 375000, "payment_method": "credit_card", "shipping_address": "12 Lý Thường Kiệt, Hà Nội", "items": [
        {"book_id": 1, "quantity": 1, "unit_price": 65000},
        {"book_id": 5, "quantity": 1, "unit_price": 245000},
        {"book_id": 8, "quantity": 1, "unit_price": 98000},
    ]},
    {"customer_id": 2, "status": "pending",   "total_amount": 270000, "payment_method": "bank_transfer", "shipping_address": "45 Nguyễn Huệ, Tp.HCM", "items": [
        {"book_id": 9, "quantity": 2, "unit_price": 135000},
    ]},
    {"customer_id": 3, "status": "cancelled", "total_amount": 185000, "payment_method": "cod", "shipping_address": "89 Trần Phú, Đà Nẵng", "items": [
        {"book_id": 6, "quantity": 1, "unit_price": 185000},
    ]},
    {"customer_id": 1, "status": "confirmed", "total_amount": 488000, "payment_method": "e_wallet", "shipping_address": "12 Lý Thường Kiệt, Hà Nội", "items": [
        {"book_id": 10, "quantity": 1, "unit_price": 88000},
        {"book_id": 7,  "quantity": 1, "unit_price": 320000},
    ]},
    {"customer_id": 4, "status": "confirmed", "total_amount": 166000, "payment_method": "credit_card", "shipping_address": "33 Phan Đình Phùng, Cần Thơ", "items": [
        {"book_id": 3, "quantity": 1, "unit_price": 95000},
        {"book_id": 2, "quantity": 1, "unit_price": 78000},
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
    {"order_id": 1, "customer_id": 1, "amount": 375000, "method": "credit_card",  "status": "success",  "transaction_id": str(uuid.uuid4())[:16]},
    {"order_id": 2, "customer_id": 2, "amount": 270000, "method": "bank_transfer","status": "pending",  "transaction_id": ""},
    {"order_id": 4, "customer_id": 1, "amount": 488000, "method": "e_wallet",     "status": "success",  "transaction_id": str(uuid.uuid4())[:16]},
    {"order_id": 5, "customer_id": 4, "amount": 166000, "method": "credit_card",  "status": "success",  "transaction_id": str(uuid.uuid4())[:16]},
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
    {"customer_id": 1, "book_id": 1,  "rating": 5, "comment": "Cuốn sách tuyệt vời cho trẻ em! Con tôi rất thích."},
    {"customer_id": 1, "book_id": 5,  "rating": 5, "comment": "Kinh điển về clean code, ai code cũng nên đọc."},
    {"customer_id": 1, "book_id": 8,  "rating": 4, "comment": "Thay đổi hoàn toàn tư duy về tiền bạc của tôi."},
    {"customer_id": 2, "book_id": 9,  "rating": 5, "comment": "Lean Startup rất thực tiễn và dễ áp dụng."},
    {"customer_id": 2, "book_id": 8,  "rating": 4, "comment": "Bổ ích, nhiều ví dụ thực tế."},
    {"customer_id": 3, "book_id": 6,  "rating": 4, "comment": "Học Python nhanh, bài tập phong phú."},
    {"customer_id": 4, "book_id": 3,  "rating": 5, "comment": "Tác phẩm xúc động, viết rất hay về chiến tranh."},
    {"customer_id": 4, "book_id": 2,  "rating": 5, "comment": "Số Đỏ — châm biếm sâu cay, không thể bỏ xuống."},
    {"customer_id": 5, "book_id": 10, "rating": 5, "comment": "Đắc Nhân Tâm xứng đáng là sách gối đầu giường."},
    {"customer_id": 5, "book_id": 7,  "rating": 4, "comment": "Khó đọc nhưng rất giá trị cho dân kỹ thuật."},
]
for rv in reviews:
    post("review", "reviews/", rv)

# ─────────────────────────────────────────────
print("\n📌 Seeding AI Recommendations...")
recommendations = [
    {"customer_id": 1, "book_id": 6,  "score": 0.92, "reason": "Bạn đã mua sách lập trình, cuốn này sẽ giúp bạn học Python nhanh hơn"},
    {"customer_id": 1, "book_id": 9,  "score": 0.88, "reason": "Dựa trên lịch sử mua: bạn thích sách kỹ năng & kinh doanh"},
    {"customer_id": 1, "book_id": 11, "score": 0.85, "reason": "Khách hàng tương tự cũng yêu thích cuốn sách này"},
    {"customer_id": 2, "book_id": 1,  "score": 0.90, "reason": "Bestseller văn học được đánh giá cao với hơn 10,000 lượt mua"},
    {"customer_id": 2, "book_id": 10, "score": 0.86, "reason": "Phù hợp với sở thích kinh doanh và phát triển bản thân của bạn"},
    {"customer_id": 3, "book_id": 7,  "score": 0.94, "reason": "Bạn đang học Python — đây là bước tiếp theo về kiến trúc hệ thống"},
    {"customer_id": 3, "book_id": 5,  "score": 0.91, "reason": "Clean Code phải có trong tủ sách của mỗi lập trình viên"},
    {"customer_id": 4, "book_id": 12, "score": 0.87, "reason": "Bạn thích lịch sử — bộ sách tranh này rất sinh động"},
    {"customer_id": 5, "book_id": 4,  "score": 0.89, "reason": "Cà Phê Cùng Tony rất phù hợp với người yêu thích kỹ năng sống"},
    {"customer_id": 5, "book_id": 8,  "score": 0.83, "reason": "Sách tài chính phổ biến hàng đầu tại Việt Nam"},
]
for rec in recommendations:
    post("recommend", "recommendations/", rec)

print("\n🎉 Seeding hoàn tất! Tất cả dữ liệu đã được nạp vào các microservice.\n")
