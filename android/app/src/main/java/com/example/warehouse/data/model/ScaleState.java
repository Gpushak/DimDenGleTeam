package com.example.warehouse.data.model;

/** Snapshot returned by GET /scale. Missing freshness information is unsafe. */
public final class ScaleState {
    public Double weight_g;
    public Boolean stale;
    public String source;

    public boolean usable() {
        return Boolean.FALSE.equals(stale) && weight_g != null
                && Double.isFinite(weight_g) && weight_g >= 0;
    }
}
