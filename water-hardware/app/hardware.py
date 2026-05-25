import asyncio
import logging
import random
import time
from dataclasses import dataclass, field

from app.config import settings
from app.water_server_client import water_server_client
from app.schemas import StartWaterResponse, CompleteWaterResponse, PauseWaterResponse, GravitySensorReading

logger = logging.getLogger(__name__)

BUCKET_WEIGHT_GRAMS = 200
BUCKET_CAPACITY_ML = 18900
WATER_DENSITY_G_PER_ML = 1.0


@dataclass
class MachineState:
    machine_id: str = field(default_factory=lambda: settings.MACHINE_ID)
    status: str = "IDLE"
    current_order: str | None = None
    current_card: str | None = None
    start_time: float = 0.0
    total_dispensed_ml: int = 0
    flow_rate: int = field(default_factory=lambda: settings.FLOW_RATE_ML_PER_SEC)
    bucket_weight_grams: float = 0.0
    bucket_present: bool = False


class WaterDispenser:

    def __init__(self):
        self.state = MachineState()
        self._dispense_task: asyncio.Task | None = None

    @property
    def is_dispensing(self) -> bool:
        return self.state.status == "DISPENSING"

    @property
    def machine_id(self) -> str:
        return self.state.machine_id

    def get_status(self) -> dict:
        return {
            "machine_id": self.state.machine_id,
            "status": self.state.status,
            "current_order": self.state.current_order,
            "current_card": self.state.current_card,
            "total_dispensed_ml": self.state.total_dispensed_ml,
            "elapsed_seconds": round(time.time() - self.state.start_time, 1) if self.is_dispensing else 0,
            "bucket_present": self.state.bucket_present,
            "bucket_weight_grams": round(self.state.bucket_weight_grams, 1),
        }

    async def start_water(self, card_no: str) -> StartWaterResponse:
        if self.is_dispensing:
            raise Exception(f"机器正在出水，当前订单: {self.state.current_order}")

        logger.info(f"[硬件模拟] 刷卡/小程序请求开始加水 - 卡号: {card_no}")

        response = await water_server_client.start_water(card_no)

        self.state.status = "DISPENSING"
        self.state.current_order = response.order_no
        self.state.current_card = card_no
        self.state.start_time = time.time()
        self.state.total_dispensed_ml = 0
        self.state.bucket_present = True
        self.state.bucket_weight_grams = BUCKET_WEIGHT_GRAMS

        logger.info(f"[硬件模拟] 开始出水! 订单号: {response.order_no}, 余额: {response.balance}")

        self._dispense_task = asyncio.create_task(self._simulate_dispense())

        return response

    async def _simulate_dispense(self):
        try:
            while self.is_dispensing:
                await asyncio.sleep(1)
                self.state.total_dispensed_ml += self.state.flow_rate
                self.state.bucket_weight_grams = (
                    BUCKET_WEIGHT_GRAMS + self.state.total_dispensed_ml * WATER_DENSITY_G_PER_ML
                )
                logger.debug(
                    f"[硬件模拟] 出水中... 已出 {self.state.total_dispensed_ml}ml "
                    f"({self.state.total_dispensed_ml / 1000:.1f}L), "
                    f"水桶重量: {self.state.bucket_weight_grams:.0f}g"
                )
        except asyncio.CancelledError:
            logger.info("[硬件模拟] 出水任务被取消")
        except Exception as e:
            logger.error(f"[硬件模拟] 出水过程异常: {e}")

    async def stop_water(self) -> CompleteWaterResponse:
        if not self.is_dispensing:
            raise Exception("当前没有正在进行的出水订单")

        if self._dispense_task and not self._dispense_task.done():
            self._dispense_task.cancel()
            try:
                await self._dispense_task
            except asyncio.CancelledError:
                pass

        dispensed_ml = self.state.total_dispensed_ml
        order_no = self.state.current_order

        logger.info(f"[硬件模拟] 停止出水! 订单号: {order_no}, 总出水量: {dispensed_ml}ml ({dispensed_ml / 1000:.1f}L)")

        response = await water_server_client.complete_water(order_no, dispensed_ml)

        self.state.status = "IDLE"
        self.state.current_order = None
        self.state.current_card = None
        self.state.total_dispensed_ml = 0

        logger.info(f"[硬件模拟] 扣费完成! 金额: {response.total_amount}元")

        return response

    async def fill_bucket(self, bucket_capacity_ml: int = 18900) -> CompleteWaterResponse:
        if not self.is_dispensing:
            raise Exception("当前没有正在进行的出水订单")

        logger.info(f"[硬件模拟] 水桶容量: {bucket_capacity_ml}ml, 模拟装满...")

        if self._dispense_task and not self._dispense_task.done():
            self._dispense_task.cancel()
            try:
                await self._dispense_task
            except asyncio.CancelledError:
                pass

        dispensed_ml = bucket_capacity_ml
        order_no = self.state.current_order

        logger.info(f"[硬件模拟] 水桶已装满! 订单号: {order_no}, 出水量: {dispensed_ml}ml")

        response = await water_server_client.complete_water(order_no, dispensed_ml)

        self.state.status = "IDLE"
        self.state.current_order = None
        self.state.current_card = None
        self.state.total_dispensed_ml = 0

        logger.info(f"[硬件模拟] 扣费完成! 金额: {response.total_amount}元")

        return response

    async def cancel_current_order(self) -> dict:
        if not self.is_dispensing:
            raise Exception("当前没有正在进行的出水订单")

        if self._dispense_task and not self._dispense_task.done():
            self._dispense_task.cancel()
            try:
                await self._dispense_task
            except asyncio.CancelledError:
                pass

        order_no = self.state.current_order
        result = await water_server_client.cancel_order(order_no)

        self.state.status = "IDLE"
        self.state.current_order = None
        self.state.current_card = None
        self.state.total_dispensed_ml = 0

        logger.info(f"[硬件模拟] 订单已取消: {order_no}")
        return result

    def read_gravity_sensor(self) -> GravitySensorReading:
        if self.is_dispensing:
            expected_weight = BUCKET_WEIGHT_GRAMS + self.state.total_dispensed_ml * WATER_DENSITY_G_PER_ML
            noise = random.uniform(-50, 50)
            current_weight = self.state.bucket_weight_grams + noise
            bucket_present = current_weight > BUCKET_WEIGHT_GRAMS * 0.5
        else:
            current_weight = 0.0
            bucket_present = self.state.bucket_present

        self.state.bucket_weight_grams = current_weight
        self.state.bucket_present = bucket_present

        return GravitySensorReading(
            weight_grams=round(current_weight, 1),
            bucket_present=bucket_present,
        )

    def check_bucket_removed(self) -> bool:
        if not self.is_dispensing:
            return False

        expected_min_weight = BUCKET_WEIGHT_GRAMS * 0.5
        current_weight = self.state.bucket_weight_grams

        if current_weight < expected_min_weight:
            logger.warning(
                f"[防漏水] 检测到水桶被移走! 当前重量: {current_weight:.0f}g, "
                f"阈值: {expected_min_weight:.0f}g"
            )
            return True

        return False

    async def emergency_pause(self, reason: str = "重力传感器检测到水桶被移走") -> PauseWaterResponse:
        if not self.is_dispensing:
            raise Exception("当前没有正在进行的出水订单")

        logger.warning(f"[防漏水] 触发紧急暂停! 原因: {reason}")

        if self._dispense_task and not self._dispense_task.done():
            self._dispense_task.cancel()
            try:
                await self._dispense_task
            except asyncio.CancelledError:
                pass

        dispensed_ml = self.state.total_dispensed_ml
        order_no = self.state.current_order

        logger.warning(
            f"[防漏水] 水阀已关闭! 订单号: {order_no}, "
            f"已出水量: {dispensed_ml}ml ({dispensed_ml / 1000:.1f}L)"
        )

        response = await water_server_client.pause_water(order_no, dispensed_ml, reason)

        self.state.status = "PAUSED"
        self.state.current_order = None
        self.state.current_card = None
        self.state.total_dispensed_ml = 0
        self.state.bucket_present = False
        self.state.bucket_weight_grams = 0.0

        logger.warning(f"[防漏水] 暂停完成! 已扣金额: {response.total_amount}元")

        return response

    async def simulate_bucket_removed(self) -> PauseWaterResponse:
        if not self.is_dispensing:
            raise Exception("当前没有正在进行的出水订单")

        logger.warning("[防漏水] 模拟水桶被移走场景...")

        self.state.bucket_weight_grams = 0.0
        self.state.bucket_present = False

        return await self.emergency_pause("模拟:居民将水桶拿走，水阀自动关闭")


dispenser = WaterDispenser()
