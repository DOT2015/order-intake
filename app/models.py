from pydantic import BaseModel, Field


class Item(BaseModel):
    sku: str | None = Field(description="Product code exactly as written, or null")
    name: str | None = Field(description="Product name exactly as written, or null")
    quantity: int | None = Field(description="Units ordered, or null if not stated")


class Order(BaseModel):
    customer_name: str | None = Field(description="Organization placing the order")
    po_number: str | None = Field(description="Purchase order number, or null")
    order_date: str | None = Field(description="Order date as YYYY-MM-DD, or null")
    items: list[Item]
