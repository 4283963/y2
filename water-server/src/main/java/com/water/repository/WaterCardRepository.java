package com.water.repository;

import com.water.entity.WaterCard;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
public interface WaterCardRepository extends JpaRepository<WaterCard, Long> {
    Optional<WaterCard> findByCardNo(String cardNo);
    boolean existsByCardNo(String cardNo);
}
