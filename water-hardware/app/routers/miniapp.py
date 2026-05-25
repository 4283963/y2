import logging

from fastapi import APIRouter, HTTPException
from app.schemas import (
    StartWaterRequest,
    StartWaterResponse,
    CompleteWaterResponse,
    PauseWaterResponse,
    CardInfoResponse,
)
from app.hardware import dispenser
from app.water_server_client import water_server_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/miniapp", tags=["miniapp"])


@router.post("/start", response_model=StartWaterResponse)
async def miniapp_start_water(request: StartWaterRequest):
    try:
        logger.info(f"[小程序] 用户请求开始加水: card_no={request.card_no}")
        return await dispenser.start_water(request.card_no)
    except Exception as e:
        logger.error(f"[小程序] 开始加水失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/stop", response_model=CompleteWaterResponse)
async def miniapp_stop_water():
    try:
        logger.info("[小程序] 用户请求停止加水")
        return await dispenser.stop_water()
    except Exception as e:
        logger.error(f"[小程序] 停止加水失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/fill-bucket", response_model=CompleteWaterResponse)
async def miniapp_fill_bucket(bucket_capacity_ml: int = 18900):
    try:
        logger.info(f"[小程序] 用户请求装满水桶: {bucket_capacity_ml}ml")
        return await dispenser.fill_bucket(bucket_capacity_ml)
    except Exception as e:
        logger.error(f"[小程序] 装满水桶失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/cancel")
async def miniapp_cancel_order():
    try:
        logger.info("[小程序] 用户请求取消订单")
        return await dispenser.cancel_current_order()
    except Exception as e:
        logger.error(f"[小程序] 取消订单失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/card/{card_no}", response_model=CardInfoResponse)
async def miniapp_get_card(card_no: str):
    try:
        return await water_server_client.get_card_info(card_no)
    except Exception as e:
        logger.error(f"[小程序] 查询卡信息失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/machine/status")
async def miniapp_machine_status():
    try:
        return dispenser.get_status()
    except Exception as e:
        logger.error(f"[小程序] 获取机器状态失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/emergency-pause", response_model=PauseWaterResponse)
async def miniapp_emergency_pause(reason: str = "小程序手动触发紧急暂停"):
    try:
        logger.warning(f"[小程序] 用户触发紧急暂停: {reason}")
        return await dispenser.emergency_pause(reason)
    except Exception as e:
        logger.error(f"[小程序] 紧急暂停失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/simulate-bucket-removed", response_model=PauseWaterResponse)
async def miniapp_simulate_bucket_removed():
    try:
        logger.warning("[小程序] 模拟水桶被移走场景")
        return await dispenser.simulate_bucket_removed()
    except Exception as e:
        logger.error(f"[小程序] 模拟水桶被移走失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))
