package com.example.warehouse;

import com.example.warehouse.data.model.ScaleState;
import org.junit.Test;

import static org.junit.Assert.*;

public class ScaleStateTest {
    @Test public void onlyFreshFiniteMeasurementsAreUsable() {
        ScaleState state = new ScaleState();
        state.weight_g = 125.5;
        assertFalse(state.usable());
        state.stale = true;
        assertFalse(state.usable());
        state.stale = false;
        assertTrue(state.usable());
        state.weight_g = 0.0;
        assertTrue(state.usable());
        for (Double invalid : new Double[]{null, -1.0, Double.NaN, Double.POSITIVE_INFINITY}) {
            state.weight_g = invalid;
            assertFalse(state.usable());
        }
    }
}
