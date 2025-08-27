package com.processpilot.performance;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.HashMap;
import java.util.Map;

@RestController
public class AnalyticsController {

    @GetMapping("/analytics/performance")
    public Map<String, Object> getPerformanceAnalytics() {
        Map<String, Object> analytics = new HashMap<>();
        analytics.put("averageProcessCycleTime", "2.5 days");
        analytics.put("bottleneckIdentification", "Approval Step in Procurement");
        analytics.put("resourceUtilization", "85%");
        return analytics;
    }
}
