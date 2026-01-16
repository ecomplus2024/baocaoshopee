import pandas as pd
import os

file_path = r"d:/2026/baocaoshopee/data/Order.all.20260113_20260114.xlsx"

try:
    df = pd.read_excel(file_path)
    print(list(df.columns))
except Exception as e:
    print(f"Error reading file: {e}")
