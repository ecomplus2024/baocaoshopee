from importer import process_ads_file
from database import get_session
from models import Session, AdsRecord
import os

# Mock DbSession for testing without actual DB commit if needed, 
# or just use real DB to see if it inserts.
# Let's use a dummy class to capture adds

class MockDb:
    def __init__(self):
        self.records = []
    def add(self, item):
        self.records.append(item)
    def add_all(self, items):
        self.records.extend(items)
    def commit(self):
        pass

def test_import():
    file_path = "d:/2026/baocaoshopee/data/Dữ+liệu+Dịch+vụ+Hiển+thị+Shopee-13_01_2026-14_01_2026.csv"
    
    if not os.path.exists(file_path):
        print(f"File not found: {file_path}")
        return

    with open(file_path, 'rb') as f:
        content = f.read()
    
    # Redirect print to file
    import sys
    with open('debug_output.txt', 'w', encoding='utf-8') as log_file:
        sys.stdout = log_file
        
        print(f"File size: {len(content)} bytes")
        print(f"First 50 bytes: {content[:50]}")
        
        # Try decoding manually
        text = ""
        try: 
            text = content.decode('utf-16')
            print("Success decode utf-16")
        except: 
            print("Fail utf-16")
            try:
                text = content.decode('utf-8-sig') # Handle BOM
                print("Success decode utf-8-sig")
            except:
                print("Fail utf-8-sig")
                try:
                    text = content.decode('utf-8')
                    print("Success decode utf-8")
                except:
                    print("Fail utf-8")
                    
        if text:
            lines = text.splitlines()
            print(f"First 5 lines:")
            for i, l in enumerate(lines[:10]):
                print(f"{i}: {l}")
                
        # Now try process
        db = MockDb()
        count = process_ads_file(content, "debug_file.csv", 1, db)
        print(f"Imported {count} records.")

if __name__ == "__main__":
    test_import()
