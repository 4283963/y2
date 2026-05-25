package com.water.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class PauseWaterResponse {

    private String orderNo;
    private String cardNo;
    private String machineId;
    private Integer milliliters;
    private BigDecimal totalAmount;
    private String status;
    private String reason;
    private LocalDateTime pausedAt;
}
