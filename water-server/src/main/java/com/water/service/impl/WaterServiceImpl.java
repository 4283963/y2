package com.water.service.impl;

import com.water.dto.CardInfoResponse;
import com.water.dto.CompleteWaterRequest;
import com.water.dto.PauseWaterRequest;
import com.water.dto.PauseWaterResponse;
import com.water.dto.StartWaterRequest;
import com.water.dto.StartWaterResponse;
import com.water.entity.WaterCard;
import com.water.entity.WaterOrder;
import com.water.exception.BusinessException;
import com.water.repository.WaterCardRepository;
import com.water.repository.WaterOrderRepository;
import com.water.service.WaterService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDateTime;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.TimeUnit;

@Slf4j
@Service
@RequiredArgsConstructor
public class WaterServiceImpl implements WaterService {

    private final WaterCardRepository cardRepository;
    private final WaterOrderRepository orderRepository;
    private final RedisTemplate<String, Object> redisTemplate;

    @Value("${water.price-per-liter:0.50}")
    private BigDecimal pricePerLiter;

    @Value("${water.pending-order-ttl-seconds:600}")
    private long pendingOrderTtlSeconds;

    @Value("${water.card-prefix:WATER-}")
    private String cardPrefix;

    private static final String PENDING_ORDER_PREFIX = "water:pending:";
    private static final String CARD_CACHE_PREFIX = "water:card:";
    private static final BigDecimal MILLILITERS_PER_LITER = BigDecimal.valueOf(1000);
    private static final BigDecimal MAX_AMOUNT = new BigDecimal("9999999999.99");

    @Override
    @Transactional
    public WaterCard createCard(String ownerName, BigDecimal initialBalance) {
        String cardNo = generateCardNo();
        while (cardRepository.existsByCardNo(cardNo)) {
            cardNo = generateCardNo();
        }

        WaterCard card = WaterCard.builder()
                .cardNo(cardNo)
                .ownerName(ownerName)
                .balance(initialBalance != null ? initialBalance : BigDecimal.ZERO)
                .active(true)
                .build();

        card = cardRepository.save(card);
        log.info("Created new card: {}, owner: {}, balance: {}", cardNo, ownerName, initialBalance);
        return card;
    }

    @Override
    public CardInfoResponse getCardInfo(String cardNo) {
        WaterCard card = getActiveCard(cardNo);
        return CardInfoResponse.builder()
                .cardNo(card.getCardNo())
                .ownerName(card.getOwnerName())
                .balance(card.getBalance())
                .active(card.getActive())
                .createdAt(card.getCreatedAt())
                .updatedAt(card.getUpdatedAt())
                .build();
    }

    @Override
    @Transactional
    public StartWaterResponse startWater(StartWaterRequest request) {
        String cardNo = request.getCardNo();
        String machineId = request.getMachineId();

        log.info("Received start water request - cardNo: {}, machineId: {}", cardNo, machineId);

        WaterCard card = getActiveCard(cardNo);

        if (card.getBalance().compareTo(BigDecimal.ZERO) <= 0) {
            throw new BusinessException("余额不足，请先充值");
        }

        Optional<WaterOrder> existingOrder = orderRepository.findByCardNoAndStatus(cardNo, WaterOrder.OrderStatus.DISPENSING);
        if (existingOrder.isPresent()) {
            throw new BusinessException("该卡存在正在进行的订单，请先完成或取消");
        }

        String orderNo = generateOrderNo();
        WaterOrder order = WaterOrder.builder()
                .orderNo(orderNo)
                .cardNo(cardNo)
                .machineId(machineId)
                .status(WaterOrder.OrderStatus.DISPENSING)
                .build();
        order = orderRepository.save(order);

        String redisKey = PENDING_ORDER_PREFIX + orderNo;
        redisTemplate.opsForValue().set(redisKey, orderNo, pendingOrderTtlSeconds, TimeUnit.SECONDS);

        log.info("Order created - orderNo: {}, cardNo: {}, machineId: {}", orderNo, cardNo, machineId);

        return StartWaterResponse.builder()
                .orderNo(orderNo)
                .cardNo(cardNo)
                .machineId(machineId)
                .balance(card.getBalance())
                .status("DISPENSING")
                .startTime(LocalDateTime.now())
                .build();
    }

    @Override
    @Transactional
    public WaterOrder completeWater(CompleteWaterRequest request) {
        String orderNo = request.getOrderNo();
        Integer milliliters = request.getMilliliters();

        log.info("Received complete water request - orderNo: {}, milliliters: {}", orderNo, milliliters);

        WaterOrder order = orderRepository.findByOrderNo(orderNo)
                .orElseThrow(() -> new BusinessException("订单不存在: " + orderNo));

        if (order.getStatus() != WaterOrder.OrderStatus.DISPENSING) {
            throw new BusinessException("订单状态异常，当前状态: " + order.getStatus());
        }

        String redisKey = PENDING_ORDER_PREFIX + orderNo;
        Boolean exists = redisTemplate.hasKey(redisKey);
        if (Boolean.FALSE.equals(exists)) {
            log.warn("Order {} not found in Redis (may have expired), but proceeding with completion", orderNo);
        } else {
            redisTemplate.delete(redisKey);
        }

        if (pricePerLiter == null || pricePerLiter.compareTo(BigDecimal.ZERO) <= 0) {
            throw new BusinessException("水价配置异常，请联系管理员");
        }

        BigDecimal mlValue = BigDecimal.valueOf(milliliters.longValue());
        BigDecimal totalAmount = mlValue.multiply(pricePerLiter)
                .divide(MILLILITERS_PER_LITER, 4, RoundingMode.HALF_UP)
                .setScale(2, RoundingMode.HALF_UP);

        if (totalAmount.compareTo(MAX_AMOUNT) > 0) {
            log.error("Calculated amount {} exceeds column capacity, orderNo={}, ml={}", totalAmount, orderNo, milliliters);
            throw new BusinessException("计费金额异常，请联系管理员");
        }

        WaterCard card = getActiveCard(order.getCardNo());

        if (card.getBalance().compareTo(totalAmount) < 0) {
            totalAmount = card.getBalance();
            log.warn("Card balance insufficient for full amount, charging remaining balance: orderNo={}, totalAmount={}", orderNo, totalAmount);
        }

        card.setBalance(card.getBalance().subtract(totalAmount));
        cardRepository.save(card);

        order.setMilliliters(milliliters);
        order.setTotalAmount(totalAmount);
        order.setStatus(WaterOrder.OrderStatus.COMPLETED);
        order.setCompletedAt(LocalDateTime.now());
        order = orderRepository.save(order);

        String cardCacheKey = CARD_CACHE_PREFIX + card.getCardNo();
        redisTemplate.delete(cardCacheKey);

        log.info("Order completed - orderNo: {}, milliliters: {}, amount: {}, remaining balance: {}",
                orderNo, milliliters, totalAmount, card.getBalance());

        return order;
    }

    @Override
    @Transactional
    public PauseWaterResponse pauseWater(PauseWaterRequest request) {
        String orderNo = request.getOrderNo();
        Integer milliliters = request.getMilliliters();
        String reason = request.getReason();

        log.warn("Received pause water request - orderNo: {}, milliliters: {}, reason: {}",
                orderNo, milliliters, reason);

        WaterOrder order = orderRepository.findByOrderNo(orderNo)
                .orElseThrow(() -> new BusinessException("订单不存在: " + orderNo));

        if (order.getStatus() != WaterOrder.OrderStatus.DISPENSING) {
            throw new BusinessException("订单当前状态不支持暂停: " + order.getStatus());
        }

        String redisKey = PENDING_ORDER_PREFIX + orderNo;
        redisTemplate.delete(redisKey);

        BigDecimal totalAmount = BigDecimal.ZERO;
        if (milliliters != null && milliliters > 0) {
            if (pricePerLiter == null || pricePerLiter.compareTo(BigDecimal.ZERO) <= 0) {
                throw new BusinessException("水价配置异常，请联系管理员");
            }

            BigDecimal mlValue = BigDecimal.valueOf(milliliters.longValue());
            totalAmount = mlValue.multiply(pricePerLiter)
                    .divide(MILLILITERS_PER_LITER, 4, RoundingMode.HALF_UP)
                    .setScale(2, RoundingMode.HALF_UP);

            if (totalAmount.compareTo(MAX_AMOUNT) > 0) {
                log.error("Pause: calculated amount {} exceeds column capacity, orderNo={}", totalAmount, orderNo);
                throw new BusinessException("计费金额异常，请联系管理员");
            }

            WaterCard card = getActiveCard(order.getCardNo());

            if (card.getBalance().compareTo(totalAmount) < 0) {
                totalAmount = card.getBalance();
                log.warn("Pause: card balance insufficient, charging remaining balance: orderNo={}", orderNo);
            }

            card.setBalance(card.getBalance().subtract(totalAmount));
            cardRepository.save(card);

            String cardCacheKey = CARD_CACHE_PREFIX + card.getCardNo();
            redisTemplate.delete(cardCacheKey);
        }

        order.setMilliliters(milliliters);
        order.setTotalAmount(totalAmount);
        order.setStatus(WaterOrder.OrderStatus.PAUSED);
        order.setCompletedAt(LocalDateTime.now());
        order.setRemark("防漏水暂停: " + (reason != null ? reason : "重力传感器检测到水桶被移走"));
        order = orderRepository.save(order);

        log.warn("Order paused due to water leak prevention - orderNo: {}, ml: {}, amount: {}",
                orderNo, milliliters, totalAmount);

        return PauseWaterResponse.builder()
                .orderNo(orderNo)
                .cardNo(order.getCardNo())
                .machineId(order.getMachineId())
                .milliliters(milliliters)
                .totalAmount(totalAmount)
                .status("PAUSED")
                .reason(order.getRemark())
                .pausedAt(LocalDateTime.now())
                .build();
    }

    @Override
    @Transactional
    public WaterOrder cancelOrder(String orderNo) {
        log.info("Received cancel order request - orderNo: {}", orderNo);

        WaterOrder order = orderRepository.findByOrderNo(orderNo)
                .orElseThrow(() -> new BusinessException("订单不存在: " + orderNo));

        if (order.getStatus() == WaterOrder.OrderStatus.COMPLETED ||
                order.getStatus() == WaterOrder.OrderStatus.CANCELLED) {
            throw new BusinessException("订单已结束，无法取消");
        }

        order.setStatus(WaterOrder.OrderStatus.CANCELLED);
        order.setCompletedAt(LocalDateTime.now());
        order = orderRepository.save(order);

        String redisKey = PENDING_ORDER_PREFIX + orderNo;
        redisTemplate.delete(redisKey);

        log.info("Order cancelled - orderNo: {}", orderNo);
        return order;
    }

    private WaterCard getActiveCard(String cardNo) {
        WaterCard card = cardRepository.findByCardNo(cardNo)
                .orElseThrow(() -> new BusinessException("卡号不存在: " + cardNo));

        if (!card.getActive()) {
            throw new BusinessException("该卡已被冻结: " + cardNo);
        }

        return card;
    }

    private String generateCardNo() {
        String uuid = UUID.randomUUID().toString().replace("-", "").substring(0, 8).toUpperCase();
        return cardPrefix + uuid;
    }

    private String generateOrderNo() {
        return "ORD" + System.currentTimeMillis() + UUID.randomUUID().toString().substring(0, 4).toUpperCase();
    }
}
