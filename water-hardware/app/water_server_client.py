import httpx
import logging

from app.config import settings
from app.schemas import (
    StartWaterRequest,
    StartWaterResponse,
    CompleteWaterRequest,
    CompleteWaterResponse,
    PauseWaterRequest,
    PauseWaterResponse,
    CardInfoResponse,
)

logger = logging.getLogger(__name__)


class WaterServerClient:

    def __init__(self):
        self.base_url = settings.WATER_SERVER_URL
        self.timeout = settings.WATER_SERVER_TIMEOUT

    async def start_water(self, card_no: str) -> StartWaterResponse:
        payload = StartWaterRequest(
            card_no=card_no,
            machine_id=settings.MACHINE_ID,
        )
        logger.info(f"Sending start water request to Java backend: card_no={card_no}")

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/api/water/start",
                json=payload.model_dump(),
            )
            response.raise_for_status()
            data = response.json()

        if data.get("code") != 200:
            raise Exception(f"Java backend error: {data.get('message')}")

        result = data["data"]
        logger.info(f"Java backend approved: order_no={result['orderNo']}, balance={result['balance']}")
        return StartWaterResponse(
            order_no=result["orderNo"],
            card_no=result["cardNo"],
            machine_id=result["machineId"],
            balance=float(result["balance"]),
            status=result["status"],
            start_time=result["startTime"],
        )

    async def complete_water(self, order_no: str, milliliters: int) -> CompleteWaterResponse:
        payload = CompleteWaterRequest(
            order_no=order_no,
            milliliters=milliliters,
        )
        logger.info(f"Sending complete water request: order_no={order_no}, ml={milliliters}")

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/api/water/complete",
                json=payload.model_dump(),
            )
            response.raise_for_status()
            data = response.json()

        if data.get("code") != 200:
            raise Exception(f"Java backend error: {data.get('message')}")

        result = data["data"]
        logger.info(f"Java backend confirmed: order_no={order_no}, amount={result['totalAmount']}")
        return CompleteWaterResponse(
            order_no=result["orderNo"],
            card_no=result["cardNo"],
            machine_id=result["machineId"],
            milliliters=result["milliliters"],
            total_amount=float(result["totalAmount"]),
            status=result["status"],
            completed_at=result["completedAt"],
        )

    async def cancel_order(self, order_no: str) -> dict:
        logger.info(f"Sending cancel order request: order_no={order_no}")

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/api/water/cancel/{order_no}",
            )
            response.raise_for_status()
            data = response.json()

        if data.get("code") != 200:
            raise Exception(f"Java backend error: {data.get('message')}")

        logger.info(f"Order cancelled: order_no={order_no}")
        return data

    async def pause_water(self, order_no: str, milliliters: int, reason: str | None = None) -> PauseWaterResponse:
        payload = PauseWaterRequest(
            order_no=order_no,
            milliliters=milliliters,
            reason=reason,
        )
        logger.warning(f"Sending PAUSE water request (leak prevention): order_no={order_no}, ml={milliliters}, reason={reason}")

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/api/water/pause",
                json=payload.model_dump(),
            )
            response.raise_for_status()
            data = response.json()

        if data.get("code") != 200:
            raise Exception(f"Java backend error: {data.get('message')}")

        result = data["data"]
        logger.warning(f"Java backend paused: order_no={order_no}, amount={result['totalAmount']}, reason={result['reason']}")
        return PauseWaterResponse(
            order_no=result["orderNo"],
            card_no=result["cardNo"],
            machine_id=result["machineId"],
            milliliters=result["milliliters"],
            total_amount=float(result["totalAmount"]),
            status=result["status"],
            reason=result["reason"],
            paused_at=result["pausedAt"],
        )

    async def get_card_info(self, card_no: str) -> CardInfoResponse:
        logger.info(f"Fetching card info: card_no={card_no}")

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(
                f"{self.base_url}/api/water/cards/{card_no}",
            )
            response.raise_for_status()
            data = response.json()

        if data.get("code") != 200:
            raise Exception(f"Java backend error: {data.get('message')}")

        result = data["data"]
        return CardInfoResponse(
            card_no=result["cardNo"],
            owner_name=result["ownerName"],
            balance=float(result["balance"]),
            active=result["active"],
            created_at=result["createdAt"],
            updated_at=result["updatedAt"],
        )


water_server_client = WaterServerClient()
