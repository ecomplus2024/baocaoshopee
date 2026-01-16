import pandas as pd
from datetime import datetime
from sqlmodel import Session as DbSession
from models import Order, AdsRecord, BalanceRecord

def parse_date(date_str):
    if pd.isna(date_str):
        return None
    try:
        return pd.to_datetime(date_str)
    except:
        return None

def get_val(row, candidates, default=None):
    if isinstance(candidates, str):
        candidates = [candidates]
    for col in candidates:
        if col in row.index and not pd.isna(row[col]):
            return row[col]
    return default

def safe_float(val, default=0.0):
    if pd.isna(val) or val == '' or val is None:
        return default
    try:
        return float(val)
    except:
        pass
        
    if isinstance(val, str):
        val = str(val).strip()
        if val in ['-', '']: return default
        val = val.replace('₫', '').replace('%', '')
        
        if '.' in val and ',' in val:
            val = val.replace('.', '').replace(',', '.')
        elif ',' in val:
            pass
            
        try:
            return float(val)
        except:
            try:
                return float(val.replace(',', '.'))
            except:
                return default
    return default

def safe_int(val, default=0):
    if pd.isna(val):
        return default
    try:
        return int(safe_float(val, default))
    except:
        return default

def process_order_file(file_content: bytes, filename: str, session_id: int, db: DbSession):
    if filename.endswith('.xlsx'):
        df = pd.read_excel(file_content)
    elif filename.endswith('.csv'):
        df = pd.read_csv(file_content)
    else:
        raise ValueError("Unsupported file format for Order file")

    df.columns = df.columns.astype(str).str.strip()
    
    items = []
    for _, row in df.iterrows():
        order_id = str(get_val(row, ['Mã đơn hàng', 'Order ID']))
        if not order_id or order_id == 'None' or order_id == 'nan':
            continue

        # Revenue = Deal Price * Quantity (as per user request)
        # Note: 'Giá ưu đãi' might use decomposed unicode. varying accents.
        deal_price_val = safe_float(get_val(row, ['Giá ưu đãi', 'Giá ưu đãi', 'Deal Price']), 0)
        quantity_val = safe_int(get_val(row, ['Số lượng', 'Quantity']), 1)
        
        item = Order(
            session_id=session_id,
            order_id=order_id,
            order_status=get_val(row, ['Trạng Thái Đơn Hàng', 'Trạng thái', 'Status']),
            cancel_reason=get_val(row, ['Lý do hủy', 'Cancel reason']),
            tracking_number=get_val(row, ['Mã vận đơn', 'Tracking Number']),
            shipping_option=get_val(row, ['Đơn vị vận chuyển', 'Shipping Option']),
            shipment_method=get_val(row, ['Phương thức vận chuyển', 'Shipment Method']),
            estimated_ship_out_date=parse_date(get_val(row, ['Ngày dự kiến hàng cần sẵn sàng cho ĐVVC', 'Estimated Ship Out Date'])),
            ship_time=parse_date(get_val(row, ['Thời gian giao hàng cho ĐVVC', 'Ship Time'])),
            order_creation_date=parse_date(get_val(row, ['Ngày đặt hàng', 'Thời gian đặt hàng', 'Order Creation Date'])),
            payment_time=parse_date(get_val(row, ['Thời gian thanh toán', 'Payment Time'])),
            product_name=get_val(row, ['Tên sản phẩm', 'Product Name']),
            sku_reference_no=get_val(row, ['SKU phân loại', 'Parent SKU']),
            variation_name=get_val(row, ['Tên phân loại hàng', 'Variation Name']),
            
            returned_quantity=safe_int(get_val(row, ['Số lượng hàng trả lại', 'Returned Quantity']), 0),
            total_amount=deal_price_val * quantity_val,
            
            original_price=safe_float(get_val(row, ['Giá gốc', 'Original Price']), 0),
            deal_price=deal_price_val,
            quantity=quantity_val,
            
            # New Mappings
            fixed_fee=safe_float(get_val(row, ['Phí cố định', 'Fixed Fee']), 0),
            service_fee=safe_float(get_val(row, ['Phí Dịch Vụ', 'Service Fee']), 0),
            payment_fee=safe_float(get_val(row, ['Phí thanh toán', 'Transaction Fee']), 0),
            
            # Additional Fee Components
            shop_combo_discount=safe_float(get_val(row, ['Giảm giá từ Combo của Shop', 'Shop Combo Discount']), 0),
            shop_voucher=safe_float(get_val(row, ['Mã giảm giá của Shop', 'Shop Voucher']), 0),
            
            total_payment=safe_float(get_val(row, ['Tổng số tiền người mua thanh toán', 'Total Payment']), 0)
        )
        items.append(item)
    
    for item in items:
        db.add(item)
    db.commit()
    return len(items)

def parse_order_file(file_content: bytes, filename: str) -> list[Order]:
    """Parses order file and returns a list of Order objects (stateless)."""
    if filename.endswith('.xlsx'):
        df = pd.read_excel(file_content)
    elif filename.endswith('.csv'):
        df = pd.read_csv(file_content)
    else:
        raise ValueError("Unsupported file format for Order file")

    df.columns = df.columns.astype(str).str.strip()
    
    items = []
    for _, row in df.iterrows():
        order_id = str(get_val(row, ['Mã đơn hàng', 'Order ID']))
        if not order_id or order_id == 'None' or order_id == 'nan':
            continue

        deal_price_val = safe_float(get_val(row, ['Giá ưu đãi', 'Giá ưu đãi', 'Deal Price']), 0)
        quantity_val = safe_int(get_val(row, ['Số lượng', 'Quantity']), 1)
        
        item = Order(
            session_id=0, # Dummy ID for stateless
            order_id=order_id,
            order_status=get_val(row, ['Trạng Thái Đơn Hàng', 'Trạng thái', 'Status']),
            cancel_reason=get_val(row, ['Lý do hủy', 'Cancel reason']),
            tracking_number=get_val(row, ['Mã vận đơn', 'Tracking Number']),
            shipping_option=get_val(row, ['Đơn vị vận chuyển', 'Shipping Option']),
            shipment_method=get_val(row, ['Phương thức vận chuyển', 'Shipment Method']),
            estimated_ship_out_date=parse_date(get_val(row, ['Ngày dự kiến hàng cần sẵn sàng cho ĐVVC', 'Estimated Ship Out Date'])),
            ship_time=parse_date(get_val(row, ['Thời gian giao hàng cho ĐVVC', 'Ship Time'])),
            order_creation_date=parse_date(get_val(row, ['Ngày đặt hàng', 'Thời gian đặt hàng', 'Order Creation Date'])),
            payment_time=parse_date(get_val(row, ['Thời gian thanh toán', 'Payment Time'])),
            product_name=get_val(row, ['Tên sản phẩm', 'Product Name']),
            sku_reference_no=get_val(row, ['SKU phân loại', 'Parent SKU']),
            variation_name=get_val(row, ['Tên phân loại hàng', 'Variation Name']),
            
            returned_quantity=safe_int(get_val(row, ['Số lượng hàng trả lại', 'Returned Quantity']), 0),
            total_amount=deal_price_val * quantity_val,
            
            original_price=safe_float(get_val(row, ['Giá gốc', 'Original Price']), 0),
            deal_price=deal_price_val,
            quantity=quantity_val,
            
            # New Mappings
            fixed_fee=safe_float(get_val(row, ['Phí cố định', 'Fixed Fee']), 0),
            service_fee=safe_float(get_val(row, ['Phí Dịch Vụ', 'Service Fee']), 0),
            payment_fee=safe_float(get_val(row, ['Phí thanh toán', 'Transaction Fee']), 0),
            
            # Additional Fee Components
            shop_combo_discount=safe_float(get_val(row, ['Giảm giá từ Combo của Shop', 'Shop Combo Discount']), 0),
            shop_voucher=safe_float(get_val(row, ['Mã giảm giá của Shop', 'Shop Voucher']), 0),
            
            total_payment=safe_float(get_val(row, ['Tổng số tiền người mua thanh toán', 'Total Payment']), 0)
        )
        items.append(item)
    return items

def parse_ads_file(file_content: bytes, filename: str) -> list[AdsRecord]:
    """Parses ads file and returns a list of AdsRecord objects (stateless)."""
    import io
    import csv
    
    text = ""
    try:
        text = file_content.decode('utf-8-sig')
    except:
        try:
            text = file_content.decode('utf-16')
        except:
             try:
                text = file_content.decode('utf-8')
             except:
                text = file_content.decode('utf-8', 'ignore')

    lines = text.splitlines()
    if not lines: return []

    # Locate Header
    header_row_index = -1
    for i, line in enumerate(lines[:30]):
        if ('Ngày' in line or 'Date' in line) and ('Thứ tự' in line or 'Chi phí' in line or 'Lượt xem' in line):
            header_row_index = i
            break
        if 'Chi phí' in line and 'GMV' in line:
            header_row_index = i
            break
            
    if header_row_index == -1: return []

    final_lines = lines[header_row_index:]
    csv_io = io.StringIO("\n".join(final_lines))
    df = pd.read_csv(csv_io)
    
    df.columns = df.columns.astype(str).str.strip()
    
    records = []
    for _, row in df.iterrows():
        expense = safe_float(get_val(row, ['Chi phí', 'Expense', 'Cost']), 0)
        gmv = safe_float(get_val(row, ['GMV', 'Doanh thu (GMV)', 'Sales']), 0)
        
        # Check validity
        if expense == 0 and gmv == 0:
             continue

        rec = AdsRecord(
            session_id=0,
            campaign_name=get_val(row, ['Tên Dịch vụ Hiển thị', 'Tên chiến dịch', 'Campaign Name', 'Campaign']),
            clicks=safe_int(get_val(row, ['Lượt click', 'Clicks']), 0),
            impressions=safe_int(get_val(row, ['Lượt xem', 'Impressions']), 0),
            expense=expense,
            gmv=gmv,
            orders=safe_int(get_val(row, ['Đơn hàng', 'Orders', 'Lượt chuyển đổi', 'Conversions']), 0),
            items_sold=safe_int(get_val(row, ['Sản phẩm đã bán', 'Items Sold']), 0),
        )
        records.append(rec)
    return records

def process_ads_file(file_content: bytes, filename: str, session_id: int, db: DbSession):
    import io
    import csv
    print(f"DEBUG: process_ads_file processing {filename}")
    # Text decoding
    text = ""
    # Try utf-8-sig first (Common for CSVs with BOM)
    try:
        text = file_content.decode('utf-8-sig')
    except:
        # Fallback to utf-16 (Common for older Shopee exports)
        try:
            text = file_content.decode('utf-16')
        except:
             try:
                text = file_content.decode('utf-8')
             except:
                text = file_content.decode('utf-8', 'ignore')

    lines = text.splitlines()
    if not lines:
        print("DEBUG: Empty lines after decode")
        return 0

    print(f"DEBUG: First 5 lines: {[l[:50] for l in lines[:5]]}")

    # Locate Header
    header_row_index = -1
    for i, line in enumerate(lines[:30]):
        # "Ngày" is common in both Search and Display ads files
        # Display Ads Header: "Thứ tự,Tên Dịch vụ Hiển thị,..." contains "Ngày bắt đầu"
        # Search Ads Header: "Thứ tự,Từ khóa,..." contains "Ngày"
        if ('Ngày' in line or 'Date' in line) and ('Thứ tự' in line or 'Chi phí' in line or 'Lượt xem' in line):
            header_row_index = i
            break
        # Fallback if 'Ngày' isn't obvious but 'Chi phí' is
        if 'Chi phí' in line and 'GMV' in line:
            header_row_index = i
            break
            
    print(f"DEBUG: Found header at row {header_row_index}")
    if header_row_index == -1:
        print("DEBUG: Could not find header row in ads file")
        return 0

    # Determine Separator
    header_line = lines[header_row_index]
    sep = ','
    if '\t' in header_line:
        sep = '\t'
        
    print(f"DEBUG: Header at row {header_row_index}, separator '{sep}'")

    # Parse CSV manusaully or with csv module
    # We will use csv.DictReader by constructing a virtual file from lines
    data_lines = lines[header_row_index:]
    
    # Check if lines have content
    if len(data_lines) < 2:
        return 0
        
    try:
        reader = csv.DictReader(data_lines, delimiter=sep)
        
        count = 0
        records = []
        for row in reader:
            # Helper to get val
            def get(keys, default=None):
                for k in keys:
                    # Exact match
                    if k in row: return row[k]
                # Fallback: check stripped keys
                for k in keys:
                    for rk in row.keys():
                        if rk and rk.strip() == k: return row[rk]
                return default

            date_str = get(['Ngày bắt đầu', 'Ngày', 'Date', 'Start Date'])
            if not date_str: continue
            
            # Pre-process date string (remove time if present)
            # Display ads often have "DD/MM/YYYY HH:MM:SS"
            date_str_clean = date_str.split(' ')[0]
            try:
                record_date = parse_date(date_str_clean)
            except:
                continue
            
            # Metrics
            impressions = safe_int(get(['Lượt xem', 'Lượt hiển thị', 'Impressions']), 0)
            clicks = safe_int(get(['Lượt click', 'Số lượt click', 'Clicks']), 0)
            
            ctr_str = get(['CTR', 'Tỷ lệ Click', 'Tỷ Lệ Click'])
            ctr = safe_float(ctr_str.replace('%', '') if ctr_str else 0, 0)
            
            expense = safe_float(get(['Chi phí', 'Expense', 'Cost']), 0)
            gmv = safe_float(get(['GMV', 'Doanh thu (GMV)', 'Sales']), 0)
            orders = safe_int(get(['Lượt chuyển đổi', 'Orders', 'Conversions']), 0)
            
            # Check if record is valid (has cost or gmv or clicks)
            if expense == 0 and gmv == 0 and clicks == 0:
                continue
                
            # Campaign Name
            campaign_name = get(['Tên Dịch vụ Hiển thị', 'Tên Dịch vụ', 'Dịch vụ', 'Campaign Name', 'Campaign', 'Từ khóa', 'Keyword'])

            record = AdsRecord(
                session_id=session_id,
                campaign_name=campaign_name,
                date=record_date,
                impressions=impressions,
                clicks=clicks,
                ctr=ctr,
                expense=expense,
                gmv=gmv,
                orders=orders
            )
            records.append(record)
            count += 1

        if records:
            db.add_all(records)
            db.commit()
            
        print(f"DEBUG: Imported {count} ads records")
        return count
        
    except Exception as e:
        print(f"Error parsing ads CSV: {e}")
        import traceback
        traceback.print_exc()
        return 0

def process_balance_file(file_content: bytes, filename: str, session_id: int, db: DbSession):
    import io
    found_header = False
    for i in range(10):
        try:
            stream = io.BytesIO(file_content)
            df = pd.read_excel(stream, header=i)
            cols = [str(c).strip() for c in df.columns]
            if 'Ngày' in cols and 'Số tiền' in cols:
                found_header = True
                break
        except: pass
    
    if not found_header:
        stream = io.BytesIO(file_content)
        df = pd.read_excel(stream)
        
    df.columns = df.columns.astype(str).str.strip()
    
    items = []
    for _, row in df.iterrows():
        date_val = get_val(row, ['Ngày', 'Date'])
        if not date_val: continue
        
        items.append(BalanceRecord(
            session_id=session_id,
            date=parse_date(date_val),
            type=get_val(row, ['Mục', 'Type']),
            amount=safe_float(get_val(row, ['Số tiền', 'Amount'])),
            description=get_val(row, ['Mô tả', 'Description']),
            order_id=str(get_val(row, ['Mã đơn hàng', 'Order ID']))
        ))
        
    for item in items:
        db.add(item)
    db.commit()
    return len(items)

def process_shopee_file(file_content: bytes, filename: str, session_id: int, file_type: str, db: DbSession):
    try:
        print(f"Processing {filename.encode('utf-8', 'replace')} as {file_type}")
    except:
        pass
        
    if file_type == 'order':
        return process_order_file(file_content, filename, session_id, db)
    elif file_type == 'ads':
        return process_ads_file(file_content, filename, session_id, db)
    elif file_type == 'balance':
        return process_balance_file(file_content, filename, session_id, db)
    else:
        raise ValueError(f"Unknown file type: {file_type}")
