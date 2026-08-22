import csv
import random
import datetime

# 8 hành vi
ACTIONS = ["view", "click", "add_to_cart", "remove_from_cart", "purchase", "search", "wishlist", "rate"]

NUM_USERS = 500
NUM_PRODUCTS = 15

# Giả lập thời gian trong vòng 90 ngày tới hiện tại
def random_date(start, end):
    return start + datetime.timedelta(
        seconds=random.randint(0, int((end - start).total_seconds())),
    )

def generate_data(filename="data_user500.csv", num_records_per_user=(10, 50)):
    end_date = datetime.datetime.now()
    start_date = end_date - datetime.timedelta(days=90)
    
    with open(filename, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['user_id', 'product_id', 'action', 'timestamp'])
        
        count = 0
        for user_id in range(1, NUM_USERS + 1):
            num_actions = random.randint(*num_records_per_user)
            
            # Mô phỏng phễu hành vi theo tuần tự logic
            # Ví dụ: view -> click -> add_to_cart -> purchase
            # Hoặc view -> wishlist -> rate
            for _ in range(num_actions):
                product_id = random.randint(1, NUM_PRODUCTS)
                
                # Logic: để có mua hàng thì phải view/click trước
                base_time = random_date(start_date, end_date - datetime.timedelta(days=1))
                
                # Thêm 1 chuỗi hành vi
                seq = []
                r = random.random()
                if r < 0.1:
                    seq = ["search", "view"]
                elif r < 0.3:
                    seq = ["view", "click"]
                elif r < 0.5:
                    seq = ["view", "click", "wishlist"]
                elif r < 0.7:
                    seq = ["view", "click", "add_to_cart"]
                elif r < 0.8:
                    seq = ["view", "click", "add_to_cart", "remove_from_cart"]
                elif r < 0.95:
                    seq = ["view", "click", "add_to_cart", "purchase"]
                else:
                    seq = ["view", "click", "add_to_cart", "purchase", "rate"]
                
                for i, action in enumerate(seq):
                    act_time = base_time + datetime.timedelta(minutes=5*i)
                    writer.writerow([user_id, product_id, action, act_time.strftime('%Y-%m-%d %H:%M:%S')])
                    count += 1
                    
    print(f"Generated {count} records and saved to {filename}.")

if __name__ == "__main__":
    generate_data()
