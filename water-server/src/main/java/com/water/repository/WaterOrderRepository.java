package com.water.repository;

import com.water.entity.WaterOrder;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
public interface WaterOrderRepository extends JpaRepository<WaterOrder, Long> {
    Optional<WaterOrder> findByOrderNo(String orderNo);
    Optional<WaterOrder> findByCardNoAndStatus(String cardNo, WaterOrder.OrderStatus status);
}
