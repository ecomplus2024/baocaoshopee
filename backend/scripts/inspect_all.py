import pandas as pd
import os
import glob

data_dir = r"d:/2026/baocaoshopee/data"
files = glob.glob(os.path.join(data_dir, "*"))

for file_path in files:
    print(f"\n--- Analylzing: {os.path.basename(file_path)} ---")
    try:
        if file_path.endswith('.xlsx'):
            df = pd.read_excel(file_path)
        elif file_path.endswith('.csv'):
            try:
                df = pd.read_csv(file_path, encoding='utf-8')
            except:
                 df = pd.read_csv(file_path, encoding='utf-16') # Common for Shopee CSVs
        else:
            print("Skipping unsupported format")
            continue
            
        print("Columns:", list(df.columns))
        print("First row:", df.iloc[0].to_dict() if not df.empty else "Empty")
    except Exception as e:
        print(f"Error: {e}")
