package com.processpilot.integration;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.time.LocalDateTime;
import java.util.Arrays;
import java.util.List;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(ProcessController.class)
public class ProcessControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @MockBean
    private ProcessRepository processRepository;

    @Autowired
    private ObjectMapper objectMapper;

    @Test
    void testGetProcesses() throws Exception {
        Process p1 = new Process();
        p1.setId(1L);
        p1.setName("Onboarding");
        p1.setDescription("New employee onboarding process");
        p1.setOwner("HR");
        p1.setStakeholdersJson("["Hiring Manager", "IT"]");
        p1.setVersion("1.0");
        p1.setLastUpdated(LocalDateTime.now());

        Process p2 = new Process();
        p2.setId(2L);
        p2.setName("Procurement");
        p2.setDescription("Procurement of new hardware");
        p2.setOwner("Finance");
        p2.setStakeholdersJson("["IT", "Department Head"]");
        p2.setVersion("1.2");
        p2.setLastUpdated(LocalDateTime.now());

        List<Process> allProcesses = Arrays.asList(p1, p2);

        when(processRepository.findAll()).thenReturn(allProcesses);

        mockMvc.perform(get("/processes"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(2))
                .andExpect(jsonPath("$[0].name").value("Onboarding"));
    }

    @Test
    void testCreateProcess() throws Exception {
        Process newProcess = new Process();
        newProcess.setName("New Process");
        newProcess.setDescription("A newly created process");
        newProcess.setOwner("Test User");
        newProcess.setStakeholdersJson("["Stakeholder A"]");
        newProcess.setVersion("1.0");
        newProcess.setLastUpdated(LocalDateTime.now());

        Process savedProcess = new Process();
        savedProcess.setId(3L);
        savedProcess.setName("New Process");
        savedProcess.setDescription("A newly created process");
        savedProcess.setOwner("Test User");
        savedProcess.setStakeholdersJson("["Stakeholder A"]");
        savedProcess.setVersion("1.0");
        savedProcess.setLastUpdated(LocalDateTime.now());

        when(processRepository.save(any(Process.class))).thenReturn(savedProcess);

        mockMvc.perform(post("/processes")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(newProcess)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.id").value(3L))
                .andExpect(jsonPath("$.name").value("New Process"));
    }
}