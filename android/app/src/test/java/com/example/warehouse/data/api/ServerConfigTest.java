package com.example.warehouse.data.api;

import org.junit.Test;
import static org.junit.Assert.assertEquals;

public class ServerConfigTest {
    @Test public void acceptsEmulatorAndLan() {
        assertEquals("http://10.0.2.2:8000/", ServerConfig.normalize(" 10.0.2.2:8000 "));
        assertEquals("https://warehouse.example.org/api/",
                ServerConfig.normalize("https://warehouse.example.org/api"));
    }

    @Test public void rejectsInvalidServerBeforeSaving() {
        for (String value : new String[]{null, "", "bad host", "http://0.0.0.0:8000",
                "ftp://localhost", "http://[::]", "host:99999", "http://host?x=1"}) {
            assertEquals("", ServerConfig.normalize(value));
        }
    }
}
