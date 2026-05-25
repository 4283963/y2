package com.water;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableScheduling;

@SpringBootApplication
@EnableScheduling
public class WaterServerApplication {
    public static void main(String[] args) {
        SpringApplication.run(WaterServerApplication.class, args);
    }
}
