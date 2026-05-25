import logging

from fastapi import APIRouter, HTTPException
from app.schemas import (
    StartWaterResponse,
    CompleteWaterResponse,
    PauseWaterResponse,
    CardInfoResponse,
    HardwareStatus,
    GravitySensorReading,
)
from app.hardware import dispenser
from app.water_server_client import water_server_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/hardware", tags=["hardware"])


@router.get("/status", response_model=HardwareStatus)
async def get_status():
    status = dispenser.get_status()
    return HardwareStatus(
        machine_id=status["machine_id"],
        status=status["status"],
        current_order=status["current_order"],
        total_dispensed_ml=status["total_dispensed_ml"],
    )


@router.get("/status/detail")
async def get_status_detail():
    return dispenser.get_status()


@router.post("/swipe-card/{card_no}", response_model=StartWaterResponse)
async def swipe_card(card_no: str):
    try:
        return await dispenser.start_water(card_no)
    except Exception as e:
        logger.error(f"刷卡失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/stop", response_model=CompleteWaterResponse)
async def stop_water():
    try:
        return await dispenser.stop_water()
    except Exception as e:
        logger.error(f"停止出水失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/fill-bucket", response_model=CompleteWaterResponse)
async def fill_bucket(bucket_capacity_ml: int = 18900):
    try:
        return await dispenser.fill_bucket(bucket_capacity_ml)
    except Exception as e:
        logger.error(f"装满水桶失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/cancel")
async def cancel_order():
    try:
        return await dispenser.cancel_current_order()
    except Exception as e:
        logger.error(f"取消订单失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/card/{card_no}", response_model=CardInfoResponse)
async def get_card_info(card_no: str):
    try:
        return await water_server_client.get_card_info(card_no)
    except Exception as e:
        logger.error(f"查询卡信息失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/gravity", response_model=GravitySensorReading)
async def read_gravity():
    try:
        return dispenser.read_gravity_sensor()
    except Exception as e:
        logger.error(f"读取重力传感器失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/leak-check")
async def check_leak():
    try:
        removed = dispenser.check_bucket_removed()
        return {
            "bucket_removed": removed,
            "machine_status": dispenser.state.status,
            "current_order": dispenser.state.current_order,
        }
    except Exception as e:
        logger.error(f"漏水检测失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/emergency-pause", response_model=PauseWaterResponse)
async def emergency_pause(reason: str = "重力传感器检测到水桶被移走"):
    try:
        return await dispenser.emergency_pause(reason)
    except Exception as e:
        logger.error(f"紧急暂停失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/simulate-bucket-removed", response_model=PauseWaterResponse)
async def simulate_bucket_removed():
    try:
        return await dispenser.simulate_bucket_removed()
    except Exception as e:
        logger.error(f"模拟水桶被移走失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))
