from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, select, SQLModel
from typing import List, Optional
from database import create_db_and_tables, get_session
from models import Session as SessionModel, SessionCreate, SessionRead, Order, AdsRecord, BalanceRecord, ProductCost

from importer import process_shopee_file
import re
import httpx # Installed
from pydantic import BaseModel

app = FastAPI()

# CORS
origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
import os
from dotenv import load_dotenv

load_dotenv()

# Feedback Model
class FeedbackRequest(BaseModel):
    name: str
    zalo: str
    content: str

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

@app.post("/api/feedback")
async def send_feedback(feedback: FeedbackRequest):
    
    message = f"💌 *Góp ý mới từ Shopee Analytics*\n\n" \
              f"👤 **Tên:** {feedback.name}\n" \
              f"📱 **Zalo:** {feedback.zalo}\n\n" \
              f"📝 **Nội dung:**\n{feedback.content}"
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "Markdown"
    }
    
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
        except Exception as e:
            print(f"Telegram Error: {e}")
            raise HTTPException(status_code=500, detail="Failed to send feedback to Telegram")
            
    return {"status": "ok", "message": "Feedback sent successfully"}

@app.on_event("startup")
def on_startup():
    create_db_and_tables()

@app.post("/api/sessions", response_model=SessionRead)
def create_session(session_data: SessionCreate, db: Session = Depends(get_session)):
    session = SessionModel.from_orm(session_data)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session

@app.post("/api/process-transient-report")
async def process_transient_report(
    order_file: UploadFile = File(...),
    ads_file: UploadFile = File(None),
):
    print(f"DEBUG: Processing transient report. Order File: {order_file.filename}")
    
    # 1. Parse Order File
    order_content = await order_file.read()
    try:
        # Use our new stateless parser
        orders = []
        # We need to import the new function. It might not be available if previous step failed.
        # So we'll trust it's there or I will fix it.
        from importer import parse_order_file, parse_ads_file
        orders = parse_order_file(order_content, order_file.filename)
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=f"Error parsing Order file: {str(e)}")

    # 2. Parse Ads File (Optional)
    ads_records = []
    if ads_file:
        ads_content = await ads_file.read()
        try:
            ads_records = parse_ads_file(ads_content, ads_file.filename)
        except Exception as e:
            print(f"Warning: Failed to parse ads file: {e}")

    # Calculate Report InMemory
    grouped_orders = {}
    total_fixed_fee = 0
    total_service_fee = 0
    total_payment_fee = 0
    total_cogs = 0 
    product_stats = {} 

    cost_map = {} 

    for o in orders:
        if o.order_status in ['Đã hủy', 'Cancelled', 'Hủy']:
            continue
        
        v_name = o.variation_name if o.variation_name and o.variation_name.strip() else None
        unit_cost = 0 
        
        item_cost = unit_cost * (o.quantity or 1)
        total_cogs += item_cost
        item_revenue = o.total_amount 
        item_tax = item_revenue * 0.015
        
        if o.order_id not in grouped_orders:
            order_platform_fees = o.fixed_fee + o.service_fee + o.payment_fee
            order_shop_fees = o.shop_combo_discount + o.shop_voucher
            
            total_fixed_fee += o.fixed_fee
            total_service_fee += o.service_fee
            total_payment_fee += o.payment_fee
            
            initial_fees = order_platform_fees + order_shop_fees
            
            grouped_orders[o.order_id] = {
                "order_id": o.order_id,
                "tracking_number": o.tracking_number,
                "order_status": o.order_status,
                "order_creation_date": o.order_creation_date,
                "total_revenue": 0,
                "base_fees": initial_fees,
                "total_tax": 0,
                "total_cost": 0, 
                "items": []
            }
            
        grouped_orders[o.order_id]["items"].append({
            "product_name": o.product_name,
            "variation_name": o.variation_name,
            "deal_price": o.deal_price,
            "quantity": o.quantity,
            "item_total": item_revenue,
            "item_cost": item_cost,
            "item_tax": item_tax,
            "deal_price_total": (o.deal_price or 0) * (o.quantity or 1)
        })
        
        grouped_orders[o.order_id]["total_revenue"] += item_revenue
        grouped_orders[o.order_id]["total_tax"] += item_tax
        grouped_orders[o.order_id]["total_cost"] += item_cost

    for g in grouped_orders.values():
        val_fees = g["base_fees"] + g["total_tax"]
        g["total_fees"] = val_fees
        g["net_revenue"] = g["total_revenue"] - val_fees
        g["profit"] = g["net_revenue"] - g["total_cost"]
        
        order_total_rev = g["total_revenue"]
        order_base_fees = g["base_fees"]

        for item in g["items"]:
            p_name = normalize_product_name(item["product_name"])
            if p_name not in product_stats:
                product_stats[p_name] = {"revenue": 0, "fees": 0, "orders_count": 0, "quantity_sold": 0, "total_deal_price": 0, "total_cost": 0}
            
            ratio = 0
            if order_total_rev > 0:
                ratio = item["item_total"] / order_total_rev
            
            allocated_fee = order_base_fees * ratio
            total_item_fee = allocated_fee + item["item_tax"]
            
            product_stats[p_name]["revenue"] += item["item_total"]
            product_stats[p_name]["fees"] += total_item_fee
            product_stats[p_name]["quantity_sold"] += (item["quantity"] or 0)
            product_stats[p_name]["total_deal_price"] += item["deal_price_total"]
            product_stats[p_name]["total_cost"] += item["item_cost"]
            product_stats[p_name]["orders_count"] += 1
            
            item["allocated_fee"] = allocated_fee
            item["total_fee"] = total_item_fee
            item["net_profit"] = item["item_total"] - total_item_fee - item["item_cost"]

    # Ads Grouping
    ads_by_product = {}
    for a in ads_records:
        norm_name = normalize_product_name(a.campaign_name)
        if norm_name not in ads_by_product:
            ads_by_product[norm_name] = {
                "campaign_name": a.campaign_name,
                "normalized_name": norm_name,
                "expense": 0, 
                "gmv": 0, 
                "clicks": 0,
                "impressions": 0,
                "orders": 0,
                "items_sold": 0
            }
        
        ads_by_product[norm_name]["expense"] += a.expense
        ads_by_product[norm_name]["gmv"] += a.gmv
        ads_by_product[norm_name]["clicks"] += a.clicks
        ads_by_product[norm_name]["impressions"] += a.impressions
        ads_by_product[norm_name]["orders"] += a.orders
        ads_by_product[norm_name]["items_sold"] += a.items_sold

    # Merge Product Data
    final_products = []
    all_names = set(product_stats.keys()) | set(ads_by_product.keys())
    
    total_revenue = 0
    total_ads_expense = 0
    total_net_profit = 0
    
    for name in all_names:
        p_stat = product_stats.get(name, {"revenue": 0, "fees": 0, "orders_count": 0, "quantity_sold": 0, "total_deal_price": 0, "total_cost": 0})
        a_stat = ads_by_product.get(name, {"expense": 0, "gmv": 0, "clicks": 0, "impressions": 0, "orders": 0, "items_sold": 0})
        
        rev = p_stat["revenue"]
        fees = p_stat["fees"]
        cogs = p_stat["total_cost"]
        ads = a_stat["expense"]
        
        net_profit = rev - fees - cogs - ads
        profit_margin = 0
        if rev > 0:
            profit_margin = (net_profit / rev) * 100
        
        total_revenue += rev
        total_ads_expense += ads
        total_net_profit += net_profit
        
        final_products.append({
            "product_name": name, 
            "original_name": a_stat.get("campaign_name", name), 
            "revenue": rev,
            "ads_expense": ads,
            "platform_fee": fees,
            "cogs": cogs,
            "net_profit": net_profit,
            "profit_margin": profit_margin,
            "orders": p_stat["orders_count"],
            "quantity_sold": p_stat["quantity_sold"],
            "clicks": a_stat["clicks"],
            "impressions": a_stat["impressions"],
            "gmv": a_stat["gmv"]
        })

    global_stats = {
        "revenue": total_revenue,
        "net_profit": total_net_profit,
        "ads_expense": total_ads_expense,
        "platform_fee": total_fixed_fee + total_service_fee + total_payment_fee + sum(o.shop_combo_discount + o.shop_voucher for o in orders if o.order_id in grouped_orders),
        "cogs": total_cogs,
        "orders_count": len(grouped_orders),
        "roas": (total_revenue / total_ads_expense) if total_ads_expense > 0 else 0
    }
    
    ads_response = []
    for p in final_products:
        ads_response.append({
            "campaign_name": p["original_name"],
            "normalized_name": p["product_name"],
            "expense": p["ads_expense"],
            "gmv": p["gmv"],
            "clicks": p["clicks"],
            "impressions": p["impressions"],
            "orders_count": p["orders"],
            "product_revenue": p["revenue"],
            "product_fees": p["platform_fee"],
            "product_net": p["net_profit"],
            "quantity_sold": p["quantity_sold"],
            "orders_total": p["orders"]
        })

    def clean(val):
        import math
        if val is None: return 0
        if isinstance(val, (int, float)) and math.isnan(val): return 0
        return val

    cleaned_ads_response = []
    for item in ads_response:
        cleaned_ads_response.append({k: clean(v) for k, v in item.items()})

    unique_products_map = {}
    for o in orders:
        v_name = o.variation_name if o.variation_name else ""
        key = (o.product_name, v_name)
        if key not in unique_products_map:
            unique_products_map[key] = {
                "product_name": o.product_name,
                "variation_name": o.variation_name,
                "cost": 0
            }
            
    cleaned_products = sorted(list(unique_products_map.values()), key=lambda x: (x["product_name"], x.get("variation_name") or ""))

    return {
        "shop_name": "Transient Report",
        "total_revenue": clean(total_revenue),
        "total_orders": len(grouped_orders),
        "total_ads_expense": clean(total_ads_expense),
        "total_ads_gmv": clean(sum(p.get("gmv", 0) for p in final_products)),
        "total_fees": clean(global_stats["platform_fee"]),
        "net_revenue": clean(total_revenue - global_stats["platform_fee"] - total_ads_expense),
        "gross_profit": clean(total_net_profit), 
        "total_cost": clean(total_cogs),
        "details": list(grouped_orders.values()), 
        "ads_details": cleaned_ads_response, 
        "products": cleaned_products
    }

@app.post("/api/sessions/{session_id}/upload")
async def upload_file(session_id: int, file_type: str = Query(..., alias="type"), file: UploadFile = File(...), db: Session = Depends(get_session)):
    session = db.get(SessionModel, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    contents = await file.read()
    try:
        count = process_shopee_file(contents, file.filename, session_id, file_type, db)
        return {"message": "File processed successfully", "records_imported": count, "type": file_type}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=f"Error processing file: {str(e)}")

def normalize_product_name(name: str):
    if not name: return ""
    return re.sub(r'\s*[\[\(]\d+[\]\)]\s*$', '', name).strip()

class CostUpdate(SQLModel):
    product_name: str
    variation_name: Optional[str] = None
    cost: float

@app.get("/api/products")
def get_products(db: Session = Depends(get_session)):
    orders = db.exec(select(Order.product_name, Order.variation_name).distinct()).all()
    
    unique_products = []
    seen = set()
    for p_name, v_name in orders:
        if not p_name: continue
        key = (p_name, v_name)
        if key not in seen:
            seen.add(key)
            unique_products.append({"product_name": p_name, "variation_name": v_name})

    costs = db.exec(select(ProductCost)).all()
    cost_map = {(c.product_name, c.variation_name): c.cost for c in costs}

    result = []
    for p in unique_products:
        c_val = cost_map.get((p["product_name"], p["variation_name"]), 0)
        result.append({
            "product_name": p["product_name"],
            "variation_name": p["variation_name"],
            "cost": c_val
        })
    return result

@app.post("/api/products/cost")
def update_product_cost(data: CostUpdate, db: Session = Depends(get_session)):
    statement = select(ProductCost).where(
        ProductCost.product_name == data.product_name,
        ProductCost.variation_name == data.variation_name
    )
    existing = db.exec(statement).first()
    
    if existing:
        existing.cost = data.cost
        db.add(existing)
    else:
        new_cost = ProductCost(
            product_name=data.product_name, 
            variation_name=data.variation_name, 
            cost=data.cost
        )
        db.add(new_cost)
    
    db.commit()
    return {"status": "ok"}

@app.post("/api/products/costs/bulk")
def update_product_costs_bulk(data: List[CostUpdate], db: Session = Depends(get_session)):
    count = 0
    for item in data:
        statement = select(ProductCost).where(
            ProductCost.product_name == item.product_name,
            ProductCost.variation_name == item.variation_name
        )
        existing = db.exec(statement).first()
        
        if existing:
            existing.cost = item.cost
            db.add(existing)
        else:
            new_cost = ProductCost(
                product_name=item.product_name,
                variation_name=item.variation_name,
                cost=item.cost
            )
            db.add(new_cost)
        count += 1
    
    db.commit()
    return {"status": "ok", "updated": count}

@app.get("/api/sessions/{session_id}/report")
def get_report(session_id: int, db: Session = Depends(get_session)):
    session = db.get(SessionModel, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    statement = select(Order).where(Order.session_id == session_id)
    orders = db.exec(statement).all()
    
    ads_records = db.exec(select(AdsRecord).where(AdsRecord.session_id == session_id)).all()
    
    all_costs = db.exec(select(ProductCost)).all()
    cost_map = {(c.product_name, c.variation_name): c.cost for c in all_costs}

    grouped_orders = {}
    total_fixed_fee = 0
    total_service_fee = 0
    total_payment_fee = 0
    total_cogs = 0 

    product_stats = {} 

    for o in orders:
        if o.order_status in ['Đã hủy', 'Cancelled', 'Hủy']:
            continue
        
        v_name = o.variation_name if o.variation_name and o.variation_name.strip() else None
        
        def lookup_cost(p, v):
            c = cost_map.get((p, v), 0)
            if c > 0: return c
            if v is None:
                c = cost_map.get((p, ""), 0)
                if c > 0: return c
            if v is not None:
                c = cost_map.get((p, None), 0)
                if c > 0: return c
            return 0

        unit_cost = lookup_cost(o.product_name, v_name)
        
        item_cost = unit_cost * (o.quantity or 1)
        total_cogs += item_cost

        item_revenue = o.total_amount 
        item_tax = item_revenue * 0.015
        
        if o.order_id not in grouped_orders:
            order_platform_fees = o.fixed_fee + o.service_fee + o.payment_fee
            order_shop_fees = o.shop_combo_discount + o.shop_voucher
            
            total_fixed_fee += o.fixed_fee
            total_service_fee += o.service_fee
            total_payment_fee += o.payment_fee
            
            initial_fees = order_platform_fees + order_shop_fees
            
            grouped_orders[o.order_id] = {
                "order_id": o.order_id,
                "tracking_number": o.tracking_number,
                "order_status": o.order_status,
                "order_creation_date": o.order_creation_date,
                "total_revenue": 0,
                "base_fees": initial_fees,
                "total_tax": 0,
                "total_cost": 0, 
                "items": []
            }
            
        grouped_orders[o.order_id]["items"].append({
            "product_name": o.product_name,
            "variation_name": o.variation_name,
            "deal_price": o.deal_price,
            "quantity": o.quantity,
            "item_total": item_revenue,
            "item_cost": item_cost,
            "item_tax": item_tax,
            "deal_price_total": (o.deal_price or 0) * (o.quantity or 1)
        })
        
        grouped_orders[o.order_id]["total_revenue"] += item_revenue
        grouped_orders[o.order_id]["total_tax"] += item_tax
        grouped_orders[o.order_id]["total_cost"] += item_cost

    for g in grouped_orders.values():
        val_fees = g["base_fees"] + g["total_tax"]
        g["total_fees"] = val_fees
        g["net_revenue"] = g["total_revenue"] - val_fees
        g["profit"] = g["net_revenue"] - g["total_cost"]
        
        order_total_rev = g["total_revenue"]
        order_base_fees = g["base_fees"] 

        for item in g["items"]:
            p_name = normalize_product_name(item["product_name"])
            if p_name not in product_stats:
                product_stats[p_name] = {"revenue": 0, "fees": 0, "orders_count": 0, "quantity_sold": 0, "total_deal_price": 0, "total_cost": 0}
            
            ratio = 0
            if order_total_rev > 0:
                ratio = item["item_total"] / order_total_rev
            
            allocated_fee = order_base_fees * ratio
            total_item_fee = allocated_fee + item["item_tax"]
            
            product_stats[p_name]["revenue"] += item["item_total"]
            product_stats[p_name]["fees"] += total_item_fee
            product_stats[p_name]["quantity_sold"] += (item["quantity"] or 0)
            product_stats[p_name]["total_deal_price"] += item["deal_price_total"]
            product_stats[p_name]["total_cost"] += item["item_cost"]
            product_stats[p_name]["orders_count"] += 1
            
            item["allocated_fee"] = allocated_fee
            item["total_fee"] = total_item_fee
            item["net_profit"] = item["item_total"] - total_item_fee - item["item_cost"]

    ads_by_product = {}
    for a in ads_records:
        norm_name = normalize_product_name(a.campaign_name)
        if norm_name not in ads_by_product:
            ads_by_product[norm_name] = {
                "campaign_name": a.campaign_name,
                "normalized_name": norm_name,
                "expense": 0,
                "gmv": 0,
                "clicks": 0,
                "impressions": 0,
                "orders_count": 0
            }
        ads_by_product[norm_name]["expense"] += a.expense
        ads_by_product[norm_name]["gmv"] += a.gmv
        ads_by_product[norm_name]["clicks"] += a.clicks
        ads_by_product[norm_name]["impressions"] += a.impressions
        ads_by_product[norm_name]["orders_count"] += a.orders

    ads_details = []
    for norm_name, ad_data in ads_by_product.items():
        p_data = product_stats.get(norm_name, {"revenue": 0, "fees": 0, "orders_count": 0, "quantity_sold": 0, "total_deal_price": 0, "total_cost": 0})
        
        qty = p_data["quantity_sold"]
        avg_price = (p_data["total_deal_price"] / qty) if qty > 0 else 0
        
        prod_net_revenue = p_data["revenue"] - p_data["fees"]
        final_profit = prod_net_revenue - ad_data["expense"] - p_data["total_cost"] 

        merged = {
            **ad_data,
            "product_revenue": p_data["revenue"],
            "product_fees": p_data["fees"],
            "product_net": final_profit, 
            "quantity_sold": qty,
            "avg_price": avg_price,
            "orders_total": p_data["orders_count"]
        }
        ads_details.append(merged)

    total_revenue = sum(g["total_revenue"] for g in grouped_orders.values())
    total_orders = len(grouped_orders)
    total_fees = sum(g["total_fees"] for g in grouped_orders.values())
    total_ads_expense = sum(a.expense for a in ads_records)
    total_ads_gmv = sum(a.gmv for a in ads_records)
    net_revenue = total_revenue - total_fees - total_ads_expense
    
    gross_profit = net_revenue - total_cogs
    
    return {
        "shop_name": session.shop_name,
        "total_revenue": total_revenue,
        "total_orders": total_orders,
        "total_ads_expense": total_ads_expense,
        "total_ads_gmv": total_ads_gmv,
        "total_fees": total_fees,
        "net_revenue": net_revenue,
        "total_cost": total_cogs, 
        "gross_profit": gross_profit,
        "details": list(grouped_orders.values()),
        "ads_details": ads_details
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8090)
