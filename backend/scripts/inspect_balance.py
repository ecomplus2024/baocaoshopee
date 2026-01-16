import pandas as pd

file_path = r"d:/2026/baocaoshopee/data/my_balance_transaction_report.shopee.20260112_20260113.xlsx"
try:
    df = pd.read_excel(file_path)
    print("Default read columns:", list(df.columns))
    
    # If generic columns like "Unnamed", try finding header row
    if "Unnamed: 0" in str(df.columns):
        print("Searching for header row...")
        for i in range(10):
            df = pd.read_excel(file_path, header=i)
            # Check for a known column key if we can guess, e.g. "Ngày" or "Date"
            cols = list(df.columns)
            print(f"Row {i} as header: {cols[:5]}...") # Print first 5 cols
except Exception as e:
    print(e)
