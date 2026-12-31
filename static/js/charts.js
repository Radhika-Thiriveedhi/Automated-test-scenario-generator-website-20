/* Zero-blue Chart.js palette and initialization helpers for TestForge */
(function () {
  const PALETTE = {
    sage: "#2f5e42",
    rust: "#b44326",
    amber: "#a46012",
    crimson: "#992929",
    olive: "#4d5d33",
    plum: "#6d3c52",
    taupe: "#766f64",
    stone: "#d6cfc2",
    ink: "#1b1917",
  };

  function renderCharts(payload) {
    if (typeof Chart === "undefined" || !payload) return;

    Chart.defaults.color = "#4a453e";
    Chart.defaults.font.family = "'Plus Jakarta Sans', sans-serif";

    const catEl = document.getElementById("tfCategoryChart");
    if (catEl && payload.categories) {
      new Chart(catEl, {
        type: "doughnut",
        data: {
          labels: payload.categories.labels,
          datasets: [
            {
              data: payload.categories.values,
              backgroundColor: [
                PALETTE.sage,
                PALETTE.amber,
                PALETTE.crimson,
                PALETTE.rust,
                PALETTE.olive,
                PALETTE.taupe,
                PALETTE.plum,
              ],
              borderColor: "#fffefb",
              borderWidth: 2,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { position: "bottom", labels: { boxWidth: 12, padding: 12 } },
          },
          cutout: "60%",
        },
      });
    }

    const covEl = document.getElementById("tfCoverageChart");
    if (covEl && payload.coverage_by_project) {
      new Chart(covEl, {
        type: "bar",
        data: {
          labels: payload.coverage_by_project.labels,
          datasets: [
            {
              label: "Function %",
              data: payload.coverage_by_project.function_cov,
              backgroundColor: PALETTE.sage,
              borderRadius: 4,
            },
            {
              label: "Branch %",
              data: payload.coverage_by_project.branch_cov,
              backgroundColor: PALETTE.rust,
              borderRadius: 4,
            },
            {
              label: "Overall %",
              data: payload.coverage_by_project.overall,
              backgroundColor: PALETTE.amber,
              borderRadius: 4,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            y: { beginAtZero: true, max: 100, grid: { color: "#ece6da" } },
            x: { grid: { display: false } },
          },
          plugins: { legend: { position: "bottom" } },
        },
      });
    }

    const riskEl = document.getElementById("tfRiskChart");
    if (riskEl && payload.complexity_risk) {
      new Chart(riskEl, {
        type: "bar",
        data: {
          labels: payload.complexity_risk.labels,
          datasets: [
            {
              label: "Functions",
              data: payload.complexity_risk.values,
              backgroundColor: [PALETTE.sage, PALETTE.amber, PALETTE.rust, PALETTE.crimson],
              borderRadius: 4,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: "#ece6da" } },
            x: { grid: { display: false } },
          },
          plugins: { legend: { display: false } },
        },
      });
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    const dataScript = document.getElementById("tfDashboardChartData");
    if (dataScript) {
      try {
        renderCharts(JSON.parse(dataScript.textContent));
      } catch (_err) {
        // ignore invalid json
      }
    }
  });
})();
