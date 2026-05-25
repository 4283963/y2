package com.water.service;

import com.water.dto.CardInfoResponse;
import com.water.dto.CompleteWaterRequest;
import com.water.dto.PauseWaterRequest;
import com.water.dto.PauseWaterResponse;
import com.water.dto.StartWaterRequest;
import com.water.dto.StartWaterResponse;
import com.water.entity.WaterCard;
import com.water.entity.WaterOrder;

import java.math.BigDecimal;

public interface WaterService {

    WaterCard createCard(String ownerName, BigDecimal initialBalance);

    CardInfoResponse getCardInfo(String cardNo);

    StartWaterResponse startWater(StartWaterRequest request);

    WaterOrder completeWater(CompleteWaterRequest request);

    PauseWaterResponse pauseWater(PauseWaterRequest request);

    WaterOrder cancelOrder(String orderNo);
}
