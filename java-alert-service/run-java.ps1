# run-java.ps1 — Compile and run the AQI Alert Evaluator Service (Windows PowerShell)
# Requires: Java 11+ on PATH
# Optional: Maven (uses javac fallback if mvn not found)

param([int]$Port = 8080)

Set-Location $PSScriptRoot

$src  = "src\main\java\com\aqi\AlertEvaluatorApp.java"
$outDir = "target\classes"

Write-Host "=== AQI Alert Evaluator Service ===" -ForegroundColor Cyan

$mvnAvailable = $null -ne (Get-Command mvn -ErrorAction SilentlyContinue)

if ($mvnAvailable) {
    Write-Host "[Build] Using Maven..." -ForegroundColor Green
    mvn -q package -DskipTests
    Write-Host "[Run]  Starting service on port $Port..." -ForegroundColor Green
    java -jar "target\alert-service.jar" $Port
} else {
    Write-Host "[Build] Maven not found — using javac directly..." -ForegroundColor Yellow
    New-Item -ItemType Directory -Force -Path $outDir | Out-Null
    javac -d $outDir $src
    Write-Host "[Run]  Starting service on port $Port..." -ForegroundColor Green
    java -cp $outDir com.aqi.AlertEvaluatorApp $Port
}
