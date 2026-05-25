package com.water.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class StartWaterRequest {

    @NotBlank(message = "卡号不能为空")
    @Size(min = 6, max = 32, message = "卡号长度必须在6-32之间")
    private String cardNo;

    @NotBlank(message = "机器ID不能为空")
    private String machineId;
}
