package com.aqi;

import com.sun.net.httpserver.HttpServer;
import com.sun.net.httpserver.HttpHandler;
import com.sun.net.httpserver.HttpExchange;

import java.io.*;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.stream.Collectors;

/**
 * AlertEvaluatorApp — Lightweight Java HTTP microservice.
 *
 * Endpoints:
 *   GET  /health      → {"status":"ok","service":"AQI Alert Evaluator"}
 *   POST /evaluate    → evaluates AQI severity and returns alert tags + priority score
 *
 * No external dependencies — compiles with standard JDK (Java 11+).
 * Run:  javac AlertEvaluatorApp.java && java com.aqi.AlertEvaluatorApp
 *       (or via Maven: mvn package && java -jar target/alert-service.jar)
 */
public class AlertEvaluatorApp {

    private static final int DEFAULT_PORT = 8080;

    public static void main(String[] args) throws Exception {
        int port = DEFAULT_PORT;
        if (args.length > 0) {
            try { port = Integer.parseInt(args[0]); } catch (NumberFormatException ignored) {}
        }

        HttpServer server = HttpServer.create(new InetSocketAddress(port), 0);
        server.createContext("/health", new HealthHandler());
        server.createContext("/evaluate", new EvaluateHandler());
        server.setExecutor(null); // default executor
        server.start();
        System.out.println("[AQI Alert Service] Listening on http://0.0.0.0:" + port);
    }

    // -----------------------------------------------------------------------
    // GET /health
    // -----------------------------------------------------------------------
    static class HealthHandler implements HttpHandler {
        @Override
        public void handle(HttpExchange exchange) throws IOException {
            if (!"GET".equalsIgnoreCase(exchange.getRequestMethod())) {
                sendResponse(exchange, 405, "{\"error\":\"Method not allowed\"}");
                return;
            }
            String body = "{\"status\":\"ok\",\"service\":\"AQI Alert Evaluator\",\"version\":\"1.0.0\"}";
            sendResponse(exchange, 200, body);
        }
    }

    // -----------------------------------------------------------------------
    // POST /evaluate
    // -----------------------------------------------------------------------
    static class EvaluateHandler implements HttpHandler {
        @Override
        public void handle(HttpExchange exchange) throws IOException {
            // Handle CORS preflight
            exchange.getResponseHeaders().add("Access-Control-Allow-Origin", "*");
            exchange.getResponseHeaders().add("Access-Control-Allow-Methods", "POST, OPTIONS");
            exchange.getResponseHeaders().add("Access-Control-Allow-Headers", "Content-Type");

            if ("OPTIONS".equalsIgnoreCase(exchange.getRequestMethod())) {
                sendResponse(exchange, 204, "");
                return;
            }

            if (!"POST".equalsIgnoreCase(exchange.getRequestMethod())) {
                sendResponse(exchange, 405, "{\"error\":\"Method not allowed\"}");
                return;
            }

            // Read request body
            String requestBody;
            try (InputStream is = exchange.getRequestBody()) {
                requestBody = new String(is.readAllBytes(), StandardCharsets.UTF_8);
            }

            // Parse JSON manually (no external library dependency)
            int aqi = extractInt(requestBody, "aqi", 0);
            double pm25 = extractDouble(requestBody, "pm25", 0.0);
            int forecastWorstAqi = extractForecastWorst(requestBody);

            // Evaluate
            AlertResult result = evaluate(aqi, pm25, forecastWorstAqi);
            String responseJson = result.toJson();

            sendResponse(exchange, 200, responseJson);
        }
    }

    // -----------------------------------------------------------------------
    // Core evaluation logic
    // -----------------------------------------------------------------------
    static AlertResult evaluate(int aqi, double pm25, int forecastWorstAqi) {
        String severityTier = getSeverityTier(aqi);
        int priorityScore = computePriorityScore(aqi, pm25, forecastWorstAqi);
        List<String> alertTags = computeAlertTags(aqi, pm25, forecastWorstAqi);
        String recommendation = getRecommendation(aqi, priorityScore);

        return new AlertResult(aqi, pm25, forecastWorstAqi, severityTier, priorityScore, alertTags, recommendation);
    }

    static String getSeverityTier(int aqi) {
        if (aqi <= 50)  return "GOOD";
        if (aqi <= 100) return "MODERATE";
        if (aqi <= 150) return "UNHEALTHY_SENSITIVE_GROUPS";
        if (aqi <= 200) return "UNHEALTHY";
        if (aqi <= 300) return "VERY_UNHEALTHY";
        return "HAZARDOUS";
    }

    static int computePriorityScore(int aqi, double pm25, int forecastWorstAqi) {
        // Base score from AQI
        int score = 1;
        if (aqi > 50)  score = 2;
        if (aqi > 100) score = 3;
        if (aqi > 150) score = 4;
        if (aqi > 200) score = 5;

        // Boost if PM2.5 is severely elevated
        if (pm25 > 150.4 && score < 5) score = Math.min(5, score + 1);

        // Boost if multi-day forecast is worse than current
        if (forecastWorstAqi > aqi + 50 && score < 5) score = Math.min(5, score + 1);

        return score;
    }

    static List<String> computeAlertTags(int aqi, double pm25, int forecastWorstAqi) {
        List<String> tags = new ArrayList<>();

        if (aqi > 100) tags.add("MASK_RECOMMENDED");
        if (aqi > 150) tags.add("MASK_REQUIRED");
        if (aqi > 100) tags.add("LIMIT_OUTDOOR_EXERCISE");
        if (aqi > 200) tags.add("AVOID_ALL_OUTDOOR_ACTIVITY");
        if (pm25 > 35.4) tags.add("PM25_ELEVATED");
        if (pm25 > 150.4) tags.add("PM25_HAZARDOUS");
        if (forecastWorstAqi > 150) tags.add("HIGH_RISK_FORECAST");
        if (forecastWorstAqi > 200) tags.add("EMERGENCY_FORECAST");
        if (aqi > 150) tags.add("SENSITIVE_GROUPS_STAY_INDOORS");
        if (aqi > 200) tags.add("GENERAL_PUBLIC_STAY_INDOORS");

        return tags;
    }

    static String getRecommendation(int aqi, int priority) {
        if (priority <= 1) return "No immediate action required. Air quality is good.";
        if (priority == 2) return "Monitor air quality. Sensitive groups should reduce prolonged outdoor activity.";
        if (priority == 3) return "Sensitive groups: limit outdoor activity. General public: reduce strenuous exercise duration.";
        if (priority == 4) return "Wear N95/FFP2 mask outdoors. Limit all outdoor activity. Close windows at home.";
        return "ALERT: Hazardous conditions. Avoid all outdoor exposure. Keep windows sealed. Use HEPA air purifier.";
    }

    // -----------------------------------------------------------------------
    // Response helper
    // -----------------------------------------------------------------------
    static void sendResponse(HttpExchange exchange, int statusCode, String body) throws IOException {
        byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
        exchange.getResponseHeaders().set("Content-Type", "application/json; charset=utf-8");
        exchange.sendResponseHeaders(statusCode, bytes.length);
        try (OutputStream os = exchange.getResponseBody()) {
            os.write(bytes);
        }
    }

    // -----------------------------------------------------------------------
    // Minimal JSON parsing helpers (no external library)
    // -----------------------------------------------------------------------
    static int extractInt(String json, String key, int defaultVal) {
        String pattern = "\"" + key + "\"\\s*:\\s*(-?\\d+)";
        java.util.regex.Matcher m = java.util.regex.Pattern.compile(pattern).matcher(json);
        if (m.find()) {
            try { return Integer.parseInt(m.group(1)); } catch (NumberFormatException ignored) {}
        }
        return defaultVal;
    }

    static double extractDouble(String json, String key, double defaultVal) {
        String pattern = "\"" + key + "\"\\s*:\\s*(-?\\d+\\.?\\d*)";
        java.util.regex.Matcher m = java.util.regex.Pattern.compile(pattern).matcher(json);
        if (m.find()) {
            try { return Double.parseDouble(m.group(1)); } catch (NumberFormatException ignored) {}
        }
        return defaultVal;
    }

    static int extractForecastWorst(String json) {
        // Find all aqi values inside the forecast array and return the max
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("\"aqi\"\\s*:\\s*(\\d+)").matcher(json);
        int worst = 0;
        while (m.find()) {
            try {
                int val = Integer.parseInt(m.group(1));
                if (val > worst) worst = val;
            } catch (NumberFormatException ignored) {}
        }
        return worst;
    }

    // -----------------------------------------------------------------------
    // Result value object
    // -----------------------------------------------------------------------
    static class AlertResult {
        int aqi;
        double pm25;
        int forecastWorstAqi;
        String severityTier;
        int priorityScore;
        List<String> alertTags;
        String recommendation;

        AlertResult(int aqi, double pm25, int forecastWorstAqi, String severityTier,
                    int priorityScore, List<String> alertTags, String recommendation) {
            this.aqi = aqi;
            this.pm25 = pm25;
            this.forecastWorstAqi = forecastWorstAqi;
            this.severityTier = severityTier;
            this.priorityScore = priorityScore;
            this.alertTags = alertTags;
            this.recommendation = recommendation;
        }

        String toJson() {
            String tagsJson = alertTags.stream()
                .map(t -> "\"" + t + "\"")
                .collect(Collectors.joining(",", "[", "]"));
            String safeRec = recommendation.replace("\"", "\\\"");
            return String.format(
                "{\"aqi\":%d,\"pm25\":%.2f,\"forecastWorstAqi\":%d," +
                "\"severityTier\":\"%s\",\"priorityScore\":%d," +
                "\"alertTags\":%s,\"recommendation\":\"%s\"}",
                aqi, pm25, forecastWorstAqi, severityTier,
                priorityScore, tagsJson, safeRec
            );
        }
    }
}
