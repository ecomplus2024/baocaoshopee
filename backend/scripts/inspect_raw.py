
files = [
    r"d:/2026/baocaoshopee/data/Dữ+liệu+Dịch+vụ+Hiển+thị+Shopee-13_01_2026-14_01_2026.csv",
]

for f in files:
    print(f"--- Raw lines of {f} ---")
    try:
        with open(f, 'r', encoding='utf-8') as file:
            for i in range(10):
                print(file.readline().strip())
    except:
        print("UTF-8 failed, trying UTF-16")
        try:
            with open(f, 'r', encoding='utf-16') as file:
                for i in range(10):
                    print(file.readline().strip())
        except Exception as e:
            print(e)
