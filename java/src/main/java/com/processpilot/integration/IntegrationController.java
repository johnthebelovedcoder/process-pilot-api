package com.processpilot.integration;

import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.beans.factory.annotation.Autowired;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import java.util.Map;

@RestController
public class IntegrationController {

    private static final Logger logger = LoggerFactory.getLogger(IntegrationController.class);

    @Autowired
    private IntegrationService integrationService;

    @PostMapping("/integrations/receive")
    public Map<String, Object> receiveIntegrationData(@RequestBody Map<String, Object> payload) {
        try {
            integrationService.processIntegrationData(payload);
            return Map.of("status", "received");
        } catch (Exception e) {
            logger.error("Error receiving integration data: {}", e.getMessage());
            return Map.of("status", "error", "message", e.getMessage());
        }
    }

    @PostMapping("/integrations/events")
    public Map<String, Object> receiveSystemEvent(@RequestBody SystemEvent event) {
        try {
            integrationService.processSystemEvent(event);
            return Map.of("status", "event processed", "event_id", event.getId());
        } catch (Exception e) {
            logger.error("Error receiving system event: {}", e.getMessage());
            return Map.of("status", "error", "message", e.getMessage());
        }
    }
}
