package com.water.dto;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class CompleteWaterRequest {

    @NotBlank(message = "订单号不能为空")
    private String orderNo;

    @NotNull(message = "出水毫升数不能为空")
    @Min(value = 1, message = "出水毫升数必须大于等于1")
    @Max(value = 500000, message = "出水毫升数不能超过500000（500升）")
    private Integer milliliters;
}
