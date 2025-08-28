package com.processpilot.integration;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

@RestController
@RequestMapping("/processes")
public class ProcessController {

    private static final Logger logger = LoggerFactory.getLogger(ProcessController.class);

    @Autowired
    private ProcessRepository processRepository;

    @GetMapping
    public List<Process> getProcesses() {
        try {
            List<Process> processes = processRepository.findAll();
            logger.info("Returning {} processes from database.", processes.size());
            return processes;
        } catch (Exception e) {
            logger.error("Error getting processes: {}", e.getMessage());
            throw new RuntimeException("Error retrieving processes", e);
        }
    }

    @PostMapping
    public Process createProcess(@RequestBody Process process) {
        try {
            process.setLastUpdated(LocalDateTime.now());
            Process savedProcess = processRepository.save(process);
            logger.info("Created new process with ID: {}", savedProcess.getId());
            return savedProcess;
        } catch (Exception e) {
            logger.error("Error creating process: {}", e.getMessage());
            throw new RuntimeException("Error creating process", e);
        }
    }
}
