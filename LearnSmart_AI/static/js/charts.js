/**
 * static/js/charts.js
 * Client-side chart rendering using Chart.js (loaded from CDN in templates that need it).
 */

function renderTopicChart(canvasId, topicData) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || !topicData) return;

  // Lazy-load Chart.js from CDN if not already present
  if (typeof Chart === "undefined") {
    const script = document.createElement("script");
    script.src = "https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js";
    script.onload = () => _draw(canvas, topicData);
    document.head.appendChild(script);
  } else {
    _draw(canvas, topicData);
  }
}

function _draw(canvas, topicData) {
  const labels  = Object.keys(topicData);
  const values  = labels.map(t => topicData[t].accuracy);
  const colors  = labels.map(t => {
    const lvl = topicData[t].level;
    if (lvl === "Weak")     return "#ef4444";
    if (lvl === "Moderate") return "#f59e0b";
    return "#10b981";
  });

  new Chart(canvas, {
    type: "bar",
    data: {
      labels,
      datasets: [{
        label: "Accuracy (%)",
        data: values,
        backgroundColor: colors,
        borderRadius: 6,
        borderSkipped: false,
      }],
    },
    options: {
      responsive: true,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: ctx => ` ${ctx.parsed.y.toFixed(1)}%  (${topicData[ctx.label].level})`,
          },
        },
        annotation: {
          annotations: {
            weakLine: {
              type: "line", yMin: 60, yMax: 60,
              borderColor: "#ef4444", borderWidth: 2,
              borderDash: [6, 4], label: { content: "Weak 60%", display: true },
            },
            modLine: {
              type: "line", yMin: 80, yMax: 80,
              borderColor: "#f59e0b", borderWidth: 2,
              borderDash: [6, 4], label: { content: "Moderate 80%", display: true },
            },
          },
        },
      },
      scales: {
        y: {
          beginAtZero: true, max: 110,
          ticks: { callback: v => v + "%" },
          grid: { color: "#e2e8f0" },
        },
        x: { grid: { display: false } },
      },
    },
  });
}
