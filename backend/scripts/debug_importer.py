import os
from database import engine, Session
from importer import process_shopee_file
from models import Session as SessionModel

# Create a dummy session
db = Session(engine)
try:
    s = SessionModel(shop_name="Debug Shop")
    db.add(s)
    db.commit()
    session_id = s.id
    print(f"Created Debug Session: {session_id}")
    
    # Test Order File
    order_file = r"d:/2026/baocaoshopee/data/Order.all.20260113_20260114.xlsx"
    if os.path.exists(order_file):
        print("\n--- Testing Order File ---")
        try:
            with open(order_file, "rb") as f:
                content = f.read()
            count = process_shopee_file(content, "Order.xlsx", session_id, "order", db)
            print(f"SUCCESS: Imported {count} orders")
        except Exception as e:
            print(f"FAIL: Order import failed: {e}")
            import traceback
            traceback.print_exc()

    # Test Ads File
    ads_file = r"d:/2026/baocaoshopee/data/Dữ+liệu+Dịch+vụ+Hiển+thị+Shopee-13_01_2026-14_01_2026.csv"
    if os.path.exists(ads_file):
        print("\n--- Testing Ads File ---")
        try:
            with open(ads_file, "rb") as f:
                content = f.read()
            count = process_shopee_file(content, "Ads.csv", session_id, "ads", db)
            print(f"SUCCESS: Imported {count} ads records")
        except Exception as e:
            print(f"FAIL: Ads import failed: {e}")
            import traceback
            traceback.print_exc()

    # Test Balance File
    bal_file = r"d:/2026/baocaoshopee/data/my_balance_transaction_report.shopee.20260112_20260113.xlsx"
    if os.path.exists(bal_file):
        print("\n--- Testing Balance File ---")
        try:
            with open(bal_file, "rb") as f:
                content = f.read()
            count = process_shopee_file(content, "Balance.xlsx", session_id, "balance", db)
            print(f"SUCCESS: Imported {count} balance records")
        except Exception as e:
            print(f"FAIL: Balance import failed: {e}")
            import traceback
            traceback.print_exc()

except Exception as e:
    print(f"Global Error: {e}")
finally:
    db.close()
