package com.example.warehouse.data.api;

import android.content.Context;
import android.content.SharedPreferences;

import com.example.warehouse.BuildConfig;

/**
 * Хранит базовый адрес API. По умолчанию это общий сервер склада
 * из BuildConfig (http://10.0.2.2:8000/). Своей базы у приложения нет.
 */
public final class ServerConfig {

    private static final String PREFS = "server";
    private static final String KEY_BASE_URL = "base_url";

    private ServerConfig() {
    }

    public static String getBaseUrl(Context context) {
        String saved = prefs(context).getString(KEY_BASE_URL, null);
        String normalized = normalize(saved);
        return normalized.isEmpty() ? BuildConfig.API_BASE_URL : normalized;
    }

    public static void setBaseUrl(Context context, String url) {
        prefs(context).edit().putString(KEY_BASE_URL, normalize(url)).apply();
        ApiClient.reset();
        ApiClient.init(context);
    }

    /** Убирает сохранённый адрес — приложение вернётся к значению из BuildConfig. */
    public static void clearBaseUrl(Context context) {
        prefs(context).edit().remove(KEY_BASE_URL).apply();
        ApiClient.reset();
        ApiClient.init(context);
    }

    /** Приводит адрес к виду scheme://host[:port]/ — Retrofit требует завершающий «/». */
    public static String normalize(String url) {
        String text = url == null ? "" : url.trim();
        if (text.isEmpty()) return "";
        if (!text.contains("://")) text = "http://" + text;
        okhttp3.HttpUrl parsed = okhttp3.HttpUrl.parse(text);
        if (parsed == null || parsed.host().equals("0.0.0.0") || parsed.host().equals("::")
                || !parsed.username().isEmpty() || !parsed.password().isEmpty()
                || parsed.query() != null || parsed.fragment() != null) {
            return "";
        }
        String normalized = parsed.toString();
        return normalized.endsWith("/") ? normalized : normalized + "/";
    }

    private static SharedPreferences prefs(Context context) {
        return context.getApplicationContext()
                .getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }
}
