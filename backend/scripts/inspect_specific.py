import pandas as pd
import os

files = [
    r"d:/2026/baocaoshopee/data/Dữ+liệu+Dịch+vụ+Hiển+thị+Shopee-13_01_2026-14_01_2026.csv",
    r"d:/2026/baocaoshopee/data/my_balance_transaction_report.shopee.20260112_20260113.xlsx"
]

for file_path in files:
    print(f"\n--- Analyzing: {os.path.basename(file_path)} ---")
    try:
        if file_path.endswith('.xlsx'):
            df = pd.read_excel(file_path)
        elif file_path.endswith('.csv'):
             # Try utf-8 first, then different encodings used by Excel/Shopee
            try:
                df = pd.read_csv(file_path, encoding='utf-8')
            except:
                try:
                    df = pd.read_csv(file_path, encoding='utf-16', sep='\t')
                except:
                     df = pd.read_csv(file_path, encoding='cp1252')

        print("Columns:", list(df.columns))
        if not df.empty:
             print("First row:", df.iloc[0].to_dict())
    except Exception as e:
        print(f"Error: {e}")
