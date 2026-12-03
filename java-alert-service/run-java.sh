#!/usr/bin/env bash
# run-java.sh — Compile and run the AQI Alert Evaluator Service
# Requires: Java 11+ on PATH
# Optional: Maven (uses javac fallback if mvn not found)

set -e
cd "$(dirname "$0")"

PORT=${1:-8080}
SRC="src/main/java/com/aqi/AlertEvaluatorApp.java"
OUT_DIR="target/classes"

echo "=== AQI Alert Evaluator Service ==="

if command -v mvn &>/dev/null; then
  echo "[Build] Using Maven..."
  mvn -q package -DskipTests
  echo "[Run]  Starting service on port $PORT..."
  java -jar target/alert-service.jar "$PORT"
else
  echo "[Build] Maven not found — using javac directly..."
  mkdir -p "$OUT_DIR"
  javac -d "$OUT_DIR" "$SRC"
  echo "[Run]  Starting service on port $PORT..."
  java -cp "$OUT_DIR" com.aqi.AlertEvaluatorApp "$PORT"
fi
