import pandas as pd
import sys

# Force utf-8 encoding for output file
sys.stdout.reconfigure(encoding='utf-8')

file_path = r"d:\2026\baocaoshopee\data\Order.all.20260113_20260114.xlsx"
output_path = r"d:\2026\baocaoshopee\backend\order_structure.txt"

try:
    with open(output_path, "w", encoding="utf-8") as f:
        df = pd.read_excel(file_path)
        f.write(f"--- FILE STRUCTURE: {file_path} ---\n")
        f.write(f"Total Rows: {len(df)}\n")
        f.write(f"Total Columns: {len(df.columns)}\n")
        f.write("\n--- COLUMN LIST ---\n")
        for col in df.columns:
            f.write(f"- {col}\n")
            
        f.write("\n--- SAMPLE DATA (Row 0) ---\n")
        if not df.empty:
            row = df.iloc[0]
            for col in df.columns:
                val = str(row[col]).replace('\n', ' ')
                f.write(f"{col}: {val}\n")
    print("Done")
except Exception as e:
    print(f"Error reading file: {e}")
