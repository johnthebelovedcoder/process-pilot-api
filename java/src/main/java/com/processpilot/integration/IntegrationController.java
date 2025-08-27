package com.processpilot.integration;

import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

@RestController
public class IntegrationController {

    @PostMapping("/integrations/receive")
    public Map<String, Object> receiveIntegrationData(@RequestBody Map<String, Object> payload) {
        System.out.println("Received data from external system: " + payload);
        return Map.of("status", "received");
    }

    @PostMapping("/integrations/events")
    public Map<String, Object> receiveSystemEvent(@RequestBody SystemEvent event) {
        System.out.println("Received system event: " + event.getEventType() + " at " + event.getTimestamp() + " with payload: " + event.getPayload());
        return Map.of("status", "event processed");
    }
}
