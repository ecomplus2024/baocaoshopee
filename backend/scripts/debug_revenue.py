import pandas as pd
import sys
import os

# Add backend to path to import tools if needed, but for now just raw pandas
sys.path.append('d:/2026/baocaoshopee/backend')

from importer import safe_float, safe_int

file_path = "d:/2026/baocaoshopee/data/Order.all.20260113_20260114.xlsx"

try:
    with open("revenue_log.txt", "w", encoding="utf-8") as f:
        df = pd.read_excel(file_path)
        f.write(f"Columns found: {list(df.columns)}\n")
        
        # Check for 'Giá ưu đãi'
        target_col = 'Giá ưu đãi' 
        
        found_col = None
        for col in df.columns:
            if 'Giá ưu đãi' in col or 'Deal Price' in col:
                found_col = col
                f.write(f"MATCH FOUND: '{col}'\n")
                
        if found_col:
            f.write(f"\nSample data for '{found_col}':\n")
            f.write(str(df[found_col].head()) + "\n")
            
            f.write(f"\nTesting safe_float on first 5 values:\n")
            for val in df[found_col].head():
                parsed = safe_float(val, 0)
                f.write(f"Original: {val} ({type(val)}) -> Parsed: {parsed}\n")
                
        else:
            f.write("\nERROR: Column 'Giá ưu đãi' not found in dataframe.\n")
            
        # Check Quantity
        qty_col = None
        for col in df.columns:
            if 'Số lượng' in col or 'Quantity' in col:
                qty_col = col
                break
                
        if qty_col:
            f.write(f"\nSample data for '{qty_col}':\n")
            f.write(str(df[qty_col].head()) + "\n")
    
except Exception as e:
    print(f"Error: {e}")
