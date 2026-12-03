/**
 * app.js — Daily Air Quality Action Agent — 3D Immersive UI
 *
 * Features:
 *  - Particle atmosphere canvas (background)
 *  - Animated AQI gauge ring (hero)
 *  - City pill selector
 *  - Toggle button groups (age / health)
 *  - 3D mouse-tilt card effect
 *  - Animated stat-card counters
 *  - Tab switching
 *  - Flask API calls
 */

(function () {
  "use strict";

  // =========================================================================
  // 1. PARTICLE CANVAS — atmospheric floating particles
  // =========================================================================
  (function initParticles() {
    const canvas = document.getElementById("particle-canvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");

    let W = canvas.width  = window.innerWidth;
    let H = canvas.height = window.innerHeight;

    window.addEventListener("resize", () => {
      W = canvas.width  = window.innerWidth;
      H = canvas.height = window.innerHeight;
    });

    const PARTICLE_COUNT = 90;
    const particles = Array.from({ length: PARTICLE_COUNT }, () => ({
      x:  Math.random() * W,
      y:  Math.random() * H,
      r:  Math.random() * 1.8 + 0.3,
      vx: (Math.random() - 0.5) * 0.25,
      vy: (Math.random() - 0.5) * 0.25,
      a:  Math.random() * 0.5 + 0.1,
      hue: Math.random() < 0.5 ? 210 : 260, // blue or violet
    }));

    // Connections between close particles
    function drawConnections() {
      for (let i = 0; i < particles.length; i++) {
        for (let j = i + 1; j < particles.length; j++) {
          const dx = particles[i].x - particles[j].x;
          const dy = particles[i].y - particles[j].y;
          const dist = Math.sqrt(dx * dx + dy * dy);
          if (dist < 110) {
            ctx.beginPath();
            ctx.moveTo(particles[i].x, particles[i].y);
            ctx.lineTo(particles[j].x, particles[j].y);
            ctx.strokeStyle = `rgba(99,160,255,${0.07 * (1 - dist / 110)})`;
            ctx.lineWidth = 0.5;
            ctx.stroke();
          }
        }
      }
    }

    function tick() {
      ctx.clearRect(0, 0, W, H);
      drawConnections();
      particles.forEach(p => {
        p.x += p.vx;
        p.y += p.vy;
        if (p.x < 0) p.x = W;
        if (p.x > W) p.x = 0;
        if (p.y < 0) p.y = H;
        if (p.y > H) p.y = 0;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fillStyle = `hsla(${p.hue},80%,70%,${p.a})`;
        ctx.fill();
      });
      requestAnimationFrame(tick);
    }
    tick();
  })();

  // =========================================================================
  // 2. AQI GAUGE CANVAS — animated arc ring
  // =========================================================================
  const gaugeCanvas = document.getElementById("aqi-gauge-canvas");
  const gaugeCtx    = gaugeCanvas ? gaugeCanvas.getContext("2d") : null;
  const globeAqiEl  = document.getElementById("globe-aqi");
  const globeLabelEl= document.getElementById("globe-label");

  let gaugeAnim = null;
  let currentGaugeVal = 0;

  function drawGauge(value, color) {
    if (!gaugeCtx) return;
    const W = gaugeCanvas.width, H = gaugeCanvas.height;
    const cx = W / 2, cy = H / 2, R = W * 0.42;
    const startAngle = Math.PI * 0.75;
    const totalArc   = Math.PI * 1.5;
    const fraction   = Math.min(value / 500, 1);
    const endAngle   = startAngle + totalArc * fraction;

    gaugeCtx.clearRect(0, 0, W, H);

    // Track (background arc)
    gaugeCtx.beginPath();
    gaugeCtx.arc(cx, cy, R, startAngle, startAngle + totalArc);
    gaugeCtx.strokeStyle = "rgba(255,255,255,0.08)";
    gaugeCtx.lineWidth   = 14;
    gaugeCtx.lineCap     = "round";
    gaugeCtx.stroke();

    // Value arc
    if (value > 0) {
      const grad = gaugeCtx.createLinearGradient(cx - R, cy, cx + R, cy);
      grad.addColorStop(0,   "#3b82f6");
      grad.addColorStop(0.5, color);
      grad.addColorStop(1,   color);
      gaugeCtx.beginPath();
      gaugeCtx.arc(cx, cy, R, startAngle, endAngle);
      gaugeCtx.strokeStyle = grad;
      gaugeCtx.lineWidth   = 14;
      gaugeCtx.lineCap     = "round";
      gaugeCtx.stroke();

      // Glow dot at tip
      const tipX = cx + R * Math.cos(endAngle);
      const tipY = cy + R * Math.sin(endAngle);
      const glow = gaugeCtx.createRadialGradient(tipX, tipY, 0, tipX, tipY, 20);
      glow.addColorStop(0,   color.replace(")", ",0.7)").replace("rgb", "rgba") || "rgba(99,160,255,0.7)");
      glow.addColorStop(1,   "transparent");
      gaugeCtx.beginPath();
      gaugeCtx.arc(tipX, tipY, 20, 0, Math.PI * 2);
      gaugeCtx.fillStyle = glow;
      gaugeCtx.fill();
    }

    // Tick marks (AQI bands)
    const bands = [0, 50, 100, 150, 200, 300, 500];
    bands.forEach(b => {
      const a = startAngle + totalArc * (b / 500);
      const x1 = cx + (R - 20) * Math.cos(a);
      const y1 = cy + (R - 20) * Math.sin(a);
      const x2 = cx + (R - 8)  * Math.cos(a);
      const y2 = cy + (R - 8)  * Math.sin(a);
      gaugeCtx.beginPath();
      gaugeCtx.moveTo(x1, y1);
      gaugeCtx.lineTo(x2, y2);
      gaugeCtx.strokeStyle = "rgba(255,255,255,0.2)";
      gaugeCtx.lineWidth = 2;
      gaugeCtx.stroke();
    });
  }

  function animateGaugeTo(target, color) {
    if (gaugeAnim) cancelAnimationFrame(gaugeAnim);
    const start = currentGaugeVal;
    const duration = 900;
    const t0 = performance.now();
    function step(now) {
      const t = Math.min((now - t0) / duration, 1);
      const ease = 1 - Math.pow(1 - t, 3); // ease-out cubic
      const val = start + (target - start) * ease;
      currentGaugeVal = val;
      drawGauge(val, color);
      if (t < 1) gaugeAnim = requestAnimationFrame(step);
    }
    gaugeAnim = requestAnimationFrame(step);
  }

  function updateGlobeDisplay(aqi, label, color) {
    animateGaugeTo(aqi, color);
    if (globeAqiEl)   globeAqiEl.textContent   = aqi;
    if (globeLabelEl) globeLabelEl.textContent  = label;
    if (globeAqiEl)   globeAqiEl.style.color    = color;
  }

  // Initial idle ring
  drawGauge(0, "#3b82f6");

  // =========================================================================
  // 3. 3D MOUSE TILT on input card
  // =========================================================================
  const card3d = document.querySelector(".card-3d");
  if (card3d) {
    card3d.addEventListener("mousemove", e => {
      const rect = card3d.getBoundingClientRect();
      const mx = (e.clientX - rect.left) / rect.width  - 0.5;
      const my = (e.clientY - rect.top)  / rect.height - 0.5;
      card3d.style.transform = `perspective(1000px) rotateX(${-my * 5}deg) rotateY(${mx * 7}deg) translateZ(4px)`;
    });
    card3d.addEventListener("mouseleave", () => {
      card3d.style.transform = "";
    });
  }

  // =========================================================================
  // 4. DOM REFERENCES
  // =========================================================================
  const citySelect        = document.getElementById("city-select");
  const locationInput     = document.getElementById("location-input");
  const aqiInput          = document.getElementById("aqi-input");
  const pm25Input         = document.getElementById("pm25-input");
  const forecastDaysEl    = document.getElementById("forecast-days");
  const ageGroupEl        = document.getElementById("age-group");
  const healthSensEl      = document.getElementById("health-sensitivity");
  const activityPlanEl    = document.getElementById("activity-plan");
  const analyzeBtn        = document.getElementById("analyze-btn");
  const btnLabel          = document.getElementById("btn-label");
  const btnSpinner        = document.getElementById("btn-spinner");
  const errorAlert        = document.getElementById("error-alert");
  const headerStatus      = document.getElementById("header-status");
  const generatedAt       = document.getElementById("generated-at");

  // AQI hero
  const aqiStatusSection  = document.getElementById("aqi-status-section");
  const aqiBadge          = document.getElementById("aqi-badge");
  const aqiLabel          = document.getElementById("aqi-label");
  const statLocation      = document.getElementById("stat-location");
  const statPm25          = document.getElementById("stat-pm25");
  const statPm10          = document.getElementById("stat-pm10");
  const statForecastRisk  = document.getElementById("stat-forecast-risk");
  const forecastBar       = document.getElementById("forecast-bar");
  const javaAlertsSection = document.getElementById("java-alerts-section");
  const javaTags          = document.getElementById("java-tags");
  const javaPriority      = document.getElementById("java-priority");

  // Agent tabs
  const agentsSection         = document.getElementById("agents-section");
  const aqiAgentContent       = document.getElementById("aqi-agent-content");
  const forecastAgentContent  = document.getElementById("forecast-agent-content");
  const healthAgentContent    = document.getElementById("health-agent-content");
  const communityAgentContent = document.getElementById("community-agent-content");

  const cityPillsContainer = document.getElementById("city-pills");

  // =========================================================================
  // 5. CITY PILLS — load on startup
  // =========================================================================
  window.addEventListener("DOMContentLoaded", () => {
    fetch("/api/sample-cities")
      .then(r => r.json())
      .then(data => {
        (data.cities || []).forEach(city => {
          // Hidden <select> option (keeps JS compatibility)
          const opt = document.createElement("option");
          opt.value = city;
          opt.textContent = city;
          citySelect.appendChild(opt);

          // Visible pill button
          const pill = document.createElement("button");
          pill.className  = "city-pill";
          pill.textContent = city;
          pill.setAttribute("type", "button");
          pill.setAttribute("aria-label", `Select ${city}`);
          pill.addEventListener("click", () => {
            document.querySelectorAll(".city-pill").forEach(p => p.classList.remove("active"));
            pill.classList.add("active");
            citySelect.value  = city;
            locationInput.value = city;
            aqiInput.value  = "";
            pm25Input.value = "";

            // Show AQI preview on pill click
            const preview = data.data && data.data[city];
            if (preview && preview.aqi) {
              const col = aqiColour(preview.aqi);
              const lbl = aqiCategoryLabel(preview.aqi);
              updateGlobeDisplay(preview.aqi, lbl, col);
            }
          });
          if (cityPillsContainer) cityPillsContainer.appendChild(pill);
        });
        setHeaderStatus(`${data.cities.length} cities ready`);
        setTimeout(() => setHeaderStatus("Ready"), 3000);
      })
      .catch(() => setHeaderStatus("Backend offline"));
  });

  // =========================================================================
  // 6. TOGGLE BUTTON GROUPS (age & health)
  // =========================================================================
  function wireToggleGroup(containerId, selectId) {
    const container = document.getElementById(containerId);
    const select    = document.getElementById(selectId);
    if (!container || !select) return;
    container.querySelectorAll(".toggle-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        container.querySelectorAll(".toggle-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        select.value = btn.dataset.val;
      });
    });
  }
  wireToggleGroup("age-toggle",    "age-group");
  wireToggleGroup("health-toggle", "health-sensitivity");

  // =========================================================================
  // 7. ANALYSE BUTTON
  // =========================================================================
  analyzeBtn.addEventListener("click", runAnalysis);
  document.addEventListener("keydown", e => {
    if (e.key === "Enter" && document.activeElement.tagName !== "TEXTAREA") runAnalysis();
  });

  function runAnalysis() {
    hideError();
    const location = locationInput.value.trim() || citySelect.value;
    if (!location) {
      showError("Please select a city pill or type a city name.");
      return;
    }

    const payload = {
      location:           location,
      forecast_days:      parseInt(forecastDaysEl.value, 10),
      age_group:          ageGroupEl.value,
      health_sensitivity: healthSensEl.value,
      activity_plan:      activityPlanEl.value.trim() || "general daily activities",
    };

    const manualAqi  = parseInt(aqiInput.value, 10);
    const manualPm25 = parseFloat(pm25Input.value);
    if (!isNaN(manualAqi)  && manualAqi  >= 0) payload.aqi  = manualAqi;
    if (!isNaN(manualPm25) && manualPm25 >= 0) payload.pm25 = manualPm25;

    setLoading(true);
    setHeaderStatus("Analysing…");

    fetch("/api/analyze", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify(payload),
    })
      .then(r => { if (!r.ok) return r.json().then(e => Promise.reject(e)); return r.json(); })
      .then(renderResults)
      .catch(err => showError(err.error || err.message || "Analysis failed. Is the Flask server running?"))
      .finally(() => { setLoading(false); setHeaderStatus("Done"); setTimeout(() => setHeaderStatus("Ready"), 4000); });
  }

  // =========================================================================
  // 8. RENDER RESULTS
  // =========================================================================
  function renderResults(data) {
    const aqi    = data.aqi || 0;
    const pm25   = data.pm25 || 0;
    const pm10   = data.pm10 || 0;
    const agents = data.agents || {};

    const aqiInfo = agents.aqi_agent && agents.aqi_agent.aqi_category
      ? agents.aqi_agent.aqi_category
      : { label: aqiCategoryLabel(aqi), colour: aqiColour(aqi) };

    const color = aqiInfo.colour || aqiColour(aqi);
    const label = aqiInfo.label  || aqiCategoryLabel(aqi);

    // Update gauge + globe
    updateGlobeDisplay(aqi, label, color);

    // JS-compat hidden badge
    if (aqiBadge) { aqiBadge.textContent = aqi; aqiBadge.style.background = color; }
    if (aqiLabel) aqiLabel.textContent = label;

    // Stat cards with animated counters
    if (statLocation) statLocation.textContent = data.location || "—";
    animateCount(statPm25,  pm25,  1, " µg/m³");
    animateCount(statPm10,  pm10,  1, " µg/m³");

    const forecastAgent = agents.forecast_agent || {};
    const riskLevel = forecastAgent.risk_level || "—";
    if (statForecastRisk) {
      statForecastRisk.textContent = riskLevel;
      statForecastRisk.style.color = riskColour(riskLevel);
    }

    // Forecast 3D cards
    renderForecastBar(data.forecast || []);

    // Java alert tags
    if (data.java_alerts && data.java_alerts.alertTags && data.java_alerts.alertTags.length) {
      renderJavaAlerts(data.java_alerts);
      javaAlertsSection.classList.remove("hidden");
    } else {
      javaAlertsSection.classList.add("hidden");
    }

    // Show AQI status section
    aqiStatusSection.classList.remove("hidden");

    // Agent tab content
    if (agents.aqi_agent)      aqiAgentContent.innerHTML      = formatAgentText(agents.aqi_agent.analysis || "");
    if (agents.forecast_agent) {
      forecastAgentContent.innerHTML =
        `<p><strong>Risk Level: <span style="color:${riskColour(riskLevel)}">${escapeHtml(riskLevel)}</span></strong></p>` +
        `<p>${formatAgentText(forecastAgent.risk_summary || "")}</p>` +
        `<hr style="margin:14px 0;border:none;border-top:1px solid rgba(255,255,255,.08)"/>` +
        formatAgentText(forecastAgent.forecast_analysis || "");
    }
    if (agents.health_agent)    healthAgentContent.innerHTML    = formatAgentText(agents.health_agent.personalised_advice || "");
    if (agents.community_agent) communityAgentContent.innerHTML = formatAgentText(agents.community_agent.community_actions || "");

    // Show agents section
    agentsSection.classList.remove("hidden");
    setTimeout(() => agentsSection.scrollIntoView({ behavior: "smooth", block: "start" }), 100);

    if (data.generated_at) {
      generatedAt.textContent = "Generated: " + new Date(data.generated_at + "Z").toLocaleString();
    }
  }

  // =========================================================================
  // 9. FORECAST 3D CARDS
  // =========================================================================
  function renderForecastBar(forecast) {
    forecastBar.innerHTML = "";
    forecast.forEach((day, i) => {
      const aqi = day.aqi || 0;
      const color = aqiColour(aqi);
      const cls   = aqiBarClass(aqi);
      const card  = document.createElement("div");
      card.className = "forecast-card";
      card.setAttribute("role", "listitem");
      card.style.animationDelay = `${i * 0.08}s`;
      card.innerHTML = `
        <div class="fc-date">${escapeHtml(day.date || "")}</div>
        <div class="fc-aqi" style="color:${color};text-shadow:0 0 16px ${color}60">${aqi}</div>
        <div class="fc-cat">${escapeHtml(day.category || aqiCategoryLabel(aqi))}</div>
        <div class="fc-bar ${cls}" style="box-shadow:0 0 8px ${color}50"></div>
      `;
      // 3D tilt on hover
      card.addEventListener("mousemove", e => {
        const r = card.getBoundingClientRect();
        const mx = (e.clientX - r.left) / r.width  - 0.5;
        const my = (e.clientY - r.top)  / r.height - 0.5;
        card.style.transform = `perspective(400px) rotateX(${-my * 10}deg) rotateY(${mx * 12}deg) translateY(-8px) translateZ(14px)`;
      });
      card.addEventListener("mouseleave", () => { card.style.transform = ""; });
      forecastBar.appendChild(card);
    });
  }

  // =========================================================================
  // 10. JAVA ALERT TAGS
  // =========================================================================
  function renderJavaAlerts(javaData) {
    javaTags.innerHTML = "";
    (javaData.alertTags || []).forEach(tag => {
      const span = document.createElement("span");
      span.className = "tag" + (isDangerTag(tag) ? " danger" : isWarningTag(tag) ? " warning" : "");
      span.textContent = tag.replace(/_/g, " ");
      javaTags.appendChild(span);
    });
    const score = javaData.priorityScore || 0;
    if (javaPriority) {
      javaPriority.textContent = `Priority ${score}/5`;
      javaPriority.style.background =
        score >= 4 ? "linear-gradient(135deg,#dc2626,#991b1b)" :
        score >= 3 ? "linear-gradient(135deg,#ea580c,#c2410c)" :
                     "linear-gradient(135deg,#2563eb,#7c3aed)";
    }
  }

  function isDangerTag(t)  { return t.includes("HAZARDOUS") || t.includes("EMERGENCY") || t.includes("REQUIRED"); }
  function isWarningTag(t) { return t.includes("ELEVATED")  || t.includes("LIMIT")     || t.includes("HIGH_RISK"); }

  // =========================================================================
  // 11. TAB SWITCHING
  // =========================================================================
  document.querySelectorAll(".tab-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach(b => { b.classList.remove("active"); b.setAttribute("aria-selected","false"); });
      document.querySelectorAll(".tab-panel").forEach(p => p.classList.add("hidden"));
      btn.classList.add("active");
      btn.setAttribute("aria-selected", "true");
      const panel = document.getElementById(btn.dataset.tab);
      if (panel) panel.classList.remove("hidden");
    });
  });

  // =========================================================================
  // 12. ANIMATED COUNTER
  // =========================================================================
  function animateCount(el, target, decimals, suffix) {
    if (!el) return;
    if (!target) { el.textContent = "— " + (suffix || ""); return; }
    const start = 0, duration = 700, t0 = performance.now();
    function step(now) {
      const t    = Math.min((now - t0) / duration, 1);
      const ease = 1 - Math.pow(1 - t, 3);
      el.textContent = (start + (target - start) * ease).toFixed(decimals) + suffix;
      if (t < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  // =========================================================================
  // 13. HELPERS
  // =========================================================================
  function aqiCategoryLabel(aqi) {
    if (aqi <= 50)  return "Good";
    if (aqi <= 100) return "Moderate";
    if (aqi <= 150) return "Unhealthy for Sensitive Groups";
    if (aqi <= 200) return "Unhealthy";
    if (aqi <= 300) return "Very Unhealthy";
    return "Hazardous";
  }

  function aqiColour(aqi) {
    if (aqi <= 50)  return "#22c55e";
    if (aqi <= 100) return "#eab308";
    if (aqi <= 150) return "#f97316";
    if (aqi <= 200) return "#ef4444";
    if (aqi <= 300) return "#a855f7";
    return "#dc2626";
  }

  function aqiBarClass(aqi) {
    if (aqi <= 50)  return "fc-good";
    if (aqi <= 100) return "fc-moderate";
    if (aqi <= 150) return "fc-sensitive";
    if (aqi <= 200) return "fc-unhealthy";
    if (aqi <= 300) return "fc-very";
    return "fc-hazardous";
  }

  function riskColour(risk) {
    const r = (risk || "").toLowerCase();
    if (r.includes("very high")) return "#ef4444";
    if (r.includes("high"))      return "#f97316";
    if (r.includes("moderate"))  return "#eab308";
    return "#22c55e";
  }

  function formatAgentText(text) {
    if (!text) return "";
    let html = escapeHtml(text)
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/\*(.+?)\*/g, "<em>$1</em>")
      .replace(/^#{1,3}\s+(.+)$/gm, "<strong>$1</strong>")
      .replace(/^[•\-]\s+/gm, "• ")
      .replace(/\n\n/g, "</p><p>")
      .replace(/\n/g, "<br>");
    return "<p>" + html + "</p>";
  }

  function escapeHtml(str) {
    if (typeof str !== "string") return String(str || "");
    return str.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;");
  }

  function setLoading(loading) {
    analyzeBtn.disabled = loading;
    btnLabel.textContent = loading ? "Analysing…" : "Analyse Air Quality";
    btnSpinner.classList.toggle("hidden", !loading);
  }

  function setHeaderStatus(msg) { if (headerStatus) headerStatus.textContent = msg; }

  function showError(msg) {
    errorAlert.textContent = "⚠ " + msg;
    errorAlert.classList.remove("hidden");
    errorAlert.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
  function hideError() { errorAlert.classList.add("hidden"); errorAlert.textContent = ""; }

})();
