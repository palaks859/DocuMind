package com.documind.backend;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.boot.test.context.SpringBootTest;

@SpringBootTest
@EnabledIfEnvironmentVariable(named = "POSTGRES_DB", matches = ".+")
class DocumindBackendApplicationTests {

    @Test
    void contextLoads() {
    }
}