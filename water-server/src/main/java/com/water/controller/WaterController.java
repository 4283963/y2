package com.water.controller;

import com.water.dto.*;
import com.water.entity.WaterCard;
import com.water.entity.WaterOrder;
import com.water.service.WaterService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.web.bind.annotation.*;

import java.math.BigDecimal;

@Slf4j
@RestController
@RequestMapping("/api/water")
@RequiredArgsConstructor
public class WaterController {

    private final WaterService waterService;

    @PostMapping("/cards")
    public ApiResponse<CardInfoResponse> createCard(
            @RequestParam String ownerName,
            @RequestParam(defaultValue = "0") BigDecimal initialBalance) {
        WaterCard card = waterService.createCard(ownerName, initialBalance);
        return ApiResponse.success("办卡成功", CardInfoResponse.builder()
                .cardNo(card.getCardNo())
                .ownerName(card.getOwnerName())
                .balance(card.getBalance())
                .active(card.getActive())
                .createdAt(card.getCreatedAt())
                .updatedAt(card.getUpdatedAt())
                .build());
    }

    @GetMapping("/cards/{cardNo}")
    public ApiResponse<CardInfoResponse> getCardInfo(@PathVariable String cardNo) {
        CardInfoResponse info = waterService.getCardInfo(cardNo);
        return ApiResponse.success(info);
    }

    @PostMapping("/start")
    public ApiResponse<StartWaterResponse> startWater(@Valid @RequestBody StartWaterRequest request) {
        log.info("Start water API called - cardNo: {}, machineId: {}", request.getCardNo(), request.getMachineId());
        StartWaterResponse response = waterService.startWater(request);
        return ApiResponse.success("允许出水", response);
    }

    @PostMapping("/complete")
    public ApiResponse<CompleteWaterResponse> completeWater(@Valid @RequestBody CompleteWaterRequest request) {
        log.info("Complete water API called - orderNo: {}, milliliters: {}",
                request.getOrderNo(), request.getMilliliters());
        WaterOrder order = waterService.completeWater(request);
        return ApiResponse.success("扣费成功", CompleteWaterResponse.builder()
                .orderNo(order.getOrderNo())
                .cardNo(order.getCardNo())
                .machineId(order.getMachineId())
                .milliliters(order.getMilliliters())
                .totalAmount(order.getTotalAmount())
                .status(order.getStatus().name())
                .completedAt(order.getCompletedAt())
                .build());
    }

    @PostMapping("/cancel/{orderNo}")
    public ApiResponse<String> cancelOrder(@PathVariable String orderNo) {
        waterService.cancelOrder(orderNo);
        return ApiResponse.success("订单已取消", orderNo);
    }

    @PostMapping("/pause")
    public ApiResponse<PauseWaterResponse> pauseWater(@Valid @RequestBody PauseWaterRequest request) {
        log.warn("Pause water API called - orderNo: {}, milliliters: {}, reason: {}",
                request.getOrderNo(), request.getMilliliters(), request.getReason());
        PauseWaterResponse response = waterService.pauseWater(request);
        return ApiResponse.success("防漏水暂停已触发，水阀已关闭", response);
    }
}
