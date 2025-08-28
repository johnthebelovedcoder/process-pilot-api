package com.processpilot.integration;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.util.Map;

@Service
public class IntegrationServiceImpl implements IntegrationService {

    private static final Logger logger = LoggerFactory.getLogger(IntegrationServiceImpl.class);

    @Autowired
    private SystemEventRepository systemEventRepository;

    private final ObjectMapper objectMapper = new ObjectMapper();

    @Override
    public void processIntegrationData(Map<String, Object> payload) {
        logger.info("Processing integration data in service: {}", payload);
        // TODO: Implement actual business logic for processing integration data
        // This might involve data validation, transformation, routing to other services, etc.
    }

    @Override
    public void processSystemEvent(SystemEvent event) {
        try {
            // Convert payload map to JSON string before saving
            String payloadJson = objectMapper.writeValueAsString(event.getPayload());
            event.setPayloadJson(payloadJson);
            
            SystemEvent savedEvent = systemEventRepository.save(event);
            logger.info("Saved system event: {} (ID: {})", savedEvent.getEventType(), savedEvent.getId());
            // TODO: Implement further business logic for system events
            // This might involve triggering other processes, updating analytics, etc.
        } catch (Exception e) {
            logger.error("Error processing system event: {}", e.getMessage());
            throw new RuntimeException("Failed to process system event", e);
        }
    }
}