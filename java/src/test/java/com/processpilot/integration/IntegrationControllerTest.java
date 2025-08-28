package com.processpilot.integration;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.time.LocalDateTime;
import java.util.Map;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(IntegrationController.class)
public class IntegrationControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @MockBean
    private SystemEventRepository systemEventRepository;

    @Autowired
    private ObjectMapper objectMapper;

    @Test
    void testReceiveIntegrationData() throws Exception {
        Map<String, Object> payload = Map.of("key", "value", "number", 123);

        mockMvc.perform(post("/integrations/receive")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(payload)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("received"));
    }

    @Test
    void testReceiveSystemEvent() throws Exception {
        SystemEvent event = new SystemEvent();
        event.setEventType("TEST_EVENT");
        event.setTimestamp(LocalDateTime.now());
        event.setPayloadJson(objectMapper.writeValueAsString(Map.of("data", "test")));

        SystemEvent savedEvent = new SystemEvent();
        savedEvent.setId(1L);
        savedEvent.setEventType("TEST_EVENT");
        savedEvent.setTimestamp(LocalDateTime.now());
        savedEvent.setPayloadJson(objectMapper.writeValueAsString(Map.of("data", "test")));

        when(systemEventRepository.save(any(SystemEvent.class))).thenReturn(savedEvent);

        mockMvc.perform(post("/integrations/events")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(event)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("event processed"))
                .andExpect(jsonPath("$.event_id").value(1L));
    }
}