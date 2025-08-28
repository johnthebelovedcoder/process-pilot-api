package com.processpilot.performance;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

@RestController
public class AnalyticsController {

    private static final Logger logger = LoggerFactory.getLogger(AnalyticsController.class);

    @Autowired
    private AnalyticsService analyticsService;

    @GetMapping("/analytics/performance")
    public Map<String, Object> getPerformanceAnalytics() {
        try {
            Map<String, Object> analytics = analyticsService.getPerformanceAnalytics();
            logger.info("Returning performance analytics.");
            return analytics;
        } catch (Exception e) {
            logger.error("Error getting performance analytics: {}", e.getMessage());
            throw new RuntimeException("Error retrieving performance analytics", e);
        }
    }
}
