package com.processpilot.integration;

import java.util.Map;

public interface IntegrationService {
    void processIntegrationData(Map<String, Object> payload);
    void processSystemEvent(SystemEvent event);
}