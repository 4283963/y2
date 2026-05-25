from pydantic import BaseModel, Field


class StartWaterRequest(BaseModel):
    card_no: str


class StartWaterResponse(BaseModel):
    order_no: str
    card_no: str
    machine_id: str
    balance: float
    status: str
    start_time: str


class CompleteWaterRequest(BaseModel):
    order_no: str
    milliliters: int


class CompleteWaterResponse(BaseModel):
    order_no: str
    card_no: str
    machine_id: str
    milliliters: int
    total_amount: float
    status: str
    completed_at: str


class PauseWaterRequest(BaseModel):
    order_no: str
    milliliters: int
    reason: str | None = None


class PauseWaterResponse(BaseModel):
    order_no: str
    card_no: str
    machine_id: str
    milliliters: int
    total_amount: float
    status: str
    reason: str
    paused_at: str


class GravitySensorReading(BaseModel):
    weight_grams: float = Field(description="当前重力传感器读数(克)")
    bucket_present: bool = Field(description="水桶是否在位")


class CardInfoResponse(BaseModel):
    card_no: str
    owner_name: str
    balance: float
    active: bool
    created_at: str
    updated_at: str


class ApiResponse(BaseModel):
    code: int
    message: str
    data: dict | None = None
    timestamp: str


class HardwareStatus(BaseModel):
    machine_id: str
    status: str
    current_order: str | None = None
    total_dispensed_ml: int = 0
