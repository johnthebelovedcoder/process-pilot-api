package com.processpilot.integration;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

@RestController
public class ProcessController {

    @GetMapping("/processes")
    public List<Process> getProcesses() {
        List<Process> processes = new ArrayList<>();

        Process p1 = new Process();
        p1.setId(1);
        p1.setName("Onboarding");
        p1.setDescription("New employee onboarding process");
        p1.setOwner("HR");
        p1.setStakeholders(List.of("Hiring Manager", "IT"));
        p1.setVersion("1.0");
        p1.setLastUpdated(LocalDateTime.now());
        processes.add(p1);

        Process p2 = new Process();
        p2.setId(2);
        p2.setName("Procurement");
        p2.setDescription("Procurement of new hardware");
        p2.setOwner("Finance");
        p2.setStakeholders(List.of("IT", "Department Head"));
        p2.setVersion("1.2");
        p2.setLastUpdated(LocalDateTime.now());
        processes.add(p2);

        return processes;
    }
}
