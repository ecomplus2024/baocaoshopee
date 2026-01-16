from typing import Optional, List
from datetime import datetime
from sqlmodel import Field, SQLModel, Relationship

class SessionBase(SQLModel):
    shop_name: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Session(SessionBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    orders: List["Order"] = Relationship(back_populates="session")
    ads_records: List["AdsRecord"] = Relationship(back_populates="session")
    balance_records: List["BalanceRecord"] = Relationship(back_populates="session")

class SessionCreate(SessionBase):
    pass

class SessionRead(SessionBase):
    id: int

class Order(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="session.id")
    
    order_id: str = Field(index=True)
    order_status: Optional[str] = None
    cancel_reason: Optional[str] = None
    tracking_number: Optional[str] = None
    shipping_option: Optional[str] = None
    shipment_method: Optional[str] = None
    
    estimated_ship_out_date: Optional[datetime] = None
    ship_time: Optional[datetime] = None
    order_creation_date: Optional[datetime] = None
    payment_time: Optional[datetime] = None
    
    product_name: Optional[str] = None
    sku_reference_no: Optional[str] = None
    variation_name: Optional[str] = None
    original_price: float = 0.0
    deal_price: float = 0.0
    quantity: int = 1
    returned_quantity: int = 0
    total_amount: float = 0.0 # GMV
    
    # New Fee Fields
    fixed_fee: float = 0.0
    service_fee: float = 0.0
    payment_fee: float = Field(default=0.0)
    total_payment: float = Field(default=0.0)
    
    # New breakdown fields
    shop_combo_discount: float = Field(default=0.0)
    shop_voucher: float = Field(default=0.0) # Net received from buyer (gross) or net payout? 
    # Based on column "Tổng số tiền người mua thanh toán", that's what buyer pays.
    # We might need "Tuỳ chọn: Người bán nhận" if available, but for now we calculate Net = GMV - Fees.
    
    session: "Session" = Relationship(back_populates="orders")

class AdsRecord(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="session.id")
    
    campaign_name: Optional[str] = None
    date: Optional[datetime] = None
    impressions: int = 0
    clicks: int = 0
    ctr: float = 0.0
    orders: int = 0
    gmv: float = 0.0
    expense: float = 0.0
    items_sold: int = 0
    
    session: "Session" = Relationship(back_populates="ads_records")

class BalanceRecord(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="session.id")
    
    date: Optional[datetime] = None
    type: Optional[str] = None
    amount: float = 0.0
    description: Optional[str] = None
    order_id: Optional[str] = None
    
    session: "Session" = Relationship(back_populates="balance_records")

class ProductCost(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    product_name: str = Field(index=True)
    variation_name: Optional[str] = Field(default=None, index=True)
    cost: float = 0.0
