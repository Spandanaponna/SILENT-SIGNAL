
let signalChart = null;


// LOAD DASHBOARD DATA
async function loadDashboard() {
    try {
        const response = await fetch("/api/dashboard");

        if (!response.ok) {
            throw new Error("Could not load dashboard");
        }

        const data = await response.json();

        updateMetrics(data.stats);
        updateChart(data.reports);
        updateAlerts(data.alerts);
        updateReports(data.reports);
        updateTimeline(data.reports);
        updateLocationIntelligence(data.location_intelligence);

    } catch (error) {
        console.error("Dashboard error:", error);
    }
}



// UPDATE DASHBOARD NUMBERS
function updateMetrics(stats) {
    document.getElementById("totalReports").textContent =
        stats.total_reports;

    document.getElementById("activeAlerts").textContent =
        stats.active_alerts;

    document.getElementById("highSeverity").textContent =
        stats.high_severity;

    document.getElementById("criticalAlerts").textContent =
        stats.critical_alerts;
}


// CREATE CATEGORY CHART
function updateChart(reports) {
    const categories = {};

    reports.forEach(report => {
        categories[report.category] =
            (categories[report.category] || 0) + 1;
    });

    const labels = Object.keys(categories);
    const values = Object.values(categories);

    const context = document
        .getElementById("signalChart")
        .getContext("2d");

    if (signalChart) {
        signalChart.destroy();
    }

    signalChart = new Chart(context, {
        type: "bar",

        data: {
            labels: labels,
            datasets: [{
                label: "Reports",
                data: values,
                backgroundColor: [
                    "#39d5e8",
                    "#5688ff",
                    "#ffad5c"
                ],
                borderRadius: 7,
                borderSkipped: false
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    display: false
                }
            },

            scales: {
                x: {
                    ticks: {
                        color: "#8493a9"
                    },
                    grid: {
                        display: false
                    }
                },

                y: {
                    beginAtZero: true,
                    ticks: {
                        color: "#8493a9",
                        precision: 0
                    },
                    grid: {
                        color: "#202e43"
                    }
                }
            }
        }
    });
}

// DISPLAY EARLY WARNINGS
function updateAlerts(alerts) {
    const alertList = document.getElementById("alertList");

    document.getElementById("alertCount").textContent =
        alerts.length;

    if (!alerts || alerts.length === 0) {
        alertList.innerHTML = `
            <p class="empty-state">
                No active warning patterns detected.
            </p>`;
        return;
    }

    alertList.innerHTML = alerts.map(alert => {

        const riskClass = {
            Critical: "risk-critical",
            High: "risk-high",
            Moderate: "risk-moderate",
            Low: "risk-low"
        }[alert.risk_level] || "risk-low";

        const trend = {
            Escalating: ["trend-up", "↑ Escalating"],
            Improving: ["trend-down", "↓ Improving"],
            Stable: ["trend-stable", "→ Stable"]
        }[alert.trend] || ["trend-stable", "→ Insufficient data"];

        const recommendation = {
            Critical: "Immediate investigation recommended. Notify the relevant local authorities.",
            High: "Investigate this location and review the reported incidents.",
            Moderate: "Monitor incoming reports and check whether the pattern continues.",
            Low: "Continue monitoring community signals for changes."
        }[alert.risk_level] || "Continue monitoring this location.";

        return `
            <div class="alert-card redesigned-alert">

                <div class="alert-top">
                    <div>
                        <h3>${escapeHTML(alert.location)}</h3>
                        <span class="alert-subtitle">
                            Community Risk Assessment
                        </span>
                    </div>

                    <span class="risk-badge ${riskClass}">
                        ${escapeHTML(alert.risk_level)}
                    </span>
                </div>

                <div class="alert-score-section">
                    <div>
                        <span class="alert-score-label">
                            Risk Indicator
                        </span>
                        <div class="alert-score">
                            ${alert.risk_score}<small>/100</small>
                        </div>
                    </div>

                    <div class="alert-trend ${trend[0]}">
                        ${trend[1]}
                    </div>
                </div>

                <div class="alert-progress">
                    <div style="width: ${Math.min(100, Math.max(0, Number(alert.risk_score) || 0))}%"></div>
                </div>

                <div class="alert-explanation">
                    <h4>Why was this warning generated?</h4>
                    <p>${escapeHTML(alert.evidence)}</p>
                </div>

                <div class="alert-recommendation">
                    <h4>Recommended Action</h4>
                    <p>${recommendation}</p>
                </div>

            </div>
        `;
    }).join("");
}




// DISPLAY REPORTS TABLE
function updateReports(reports) {
    const table = document.getElementById("reportTable");

    if (reports.length === 0) {
        table.innerHTML = `
            <tr>
                <td colspan="6" class="empty-state">
                    No reports available.
                </td>
            </tr>
        `;
        return;
    }

    table.innerHTML = reports.map(report => {
        const severityClass =
            "severity-" + report.severity.toLowerCase();

        return `
            <tr>
                <td>${escapeHTML(report.reporter)}</td>
                <td>${escapeHTML(report.category)}</td>
                <td>${escapeHTML(report.location)}</td>
                <td>${escapeHTML(report.description)}</td>
                <td>
                    <span class="severity ${severityClass}">
                        ${escapeHTML(report.severity)}
                    </span>
                </td>
                <td>${escapeHTML(report.created_at)}</td>
            </tr>
        `;
    }).join("");
}


// SAFELY DISPLAY USER-SUBMITTED TEXT
function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);
}


// OPEN REPORT FORM
function openModal() {
    document.getElementById("reportModal")
        .classList.add("show");
}


// CLOSE REPORT FORM
function closeModal() {
    document.getElementById("reportModal")
        .classList.remove("show");
}


// SUBMIT NEW REPORT
document.getElementById("reportForm")
    .addEventListener("submit", async function(event) {

        event.preventDefault();

        const message = document.getElementById("formMessage");
        const submitButton = this.querySelector(
            'button[type="submit"]'
        );

        const formData = new FormData(this);

        const report = Object.fromEntries(formData.entries());

        submitButton.disabled = true;
        message.textContent = "Submitting report...";

        try {
            const response = await fetch("/api/reports", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(report)
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.error || "Submission failed");
            }

            message.textContent = "✓ Report submitted successfully!";

            this.reset();

            await loadDashboard();

            setTimeout(() => {
                closeModal();
                message.textContent = "";
            }, 1200);

        } catch (error) {
            message.textContent = "Error: " + error.message;

        } finally {
            submitButton.disabled = false;
        }
    });


// VERIFY AN ALERT
async function verifyAlert(alertId) {
    try {
        const response = await fetch(
            `/api/alerts/${alertId}/verify`,
            { method: "POST" }
        );

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Verification failed");
        }

        await loadDashboard();

    } catch (error) {
        alert(error.message);
    }
}


// CLOSE MODAL WHEN CLICKING OUTSIDE
document.getElementById("reportModal")
    .addEventListener("click", function(event) {
        if (event.target === this) {
            closeModal();
        }
    });


// INITIAL LOAD AND AUTOMATIC REFRESH
loadDashboard();

setInterval(loadDashboard, 15000);

// COMMUNITY SIGNAL TIMELINE
function updateTimeline(reports) {

    const timeline = document.getElementById("signalTimeline");

    // Group reports by date
    const grouped = {};

    reports.forEach(report => {

        if (!grouped[report.created_at]) {
            grouped[report.created_at] = [];
        }

        grouped[report.created_at].push(report);
    });

    // Sort dates from oldest to newest
    const dates = Object.keys(grouped).sort((a, b) => b.localeCompare(a));

    if (dates.length === 0) {
        timeline.innerHTML =
            '<p class="empty-state">No signal history available.</p>';
        return;
    }

    timeline.innerHTML = dates.map(date => {

        const entries = grouped[date];

        return `
            <div class="timeline-day">

                <div class="timeline-date">
                    ${escapeHTML(date)}
                    · ${entries.length} signal(s)
                </div>

                ${entries.map(report => `

                    <div class="timeline-entry">

                        <div class="timeline-meta">

                            <span>
                                ${escapeHTML(report.location)}
                                · ${escapeHTML(report.reporter)}
                            </span>

                            <span class="timeline-severity">
                                ${escapeHTML(report.severity)}
                            </span>

                        </div>

                        <p>
                            ${escapeHTML(report.category)}
                            — ${escapeHTML(report.description)}
                        </p>

                    </div>

                `).join("")}

            </div>
        `;

    }).join("");
}

// LOCATION INTELLIGENCE
function updateLocationIntelligence(locations) {

    const container = document.getElementById("locationList");

    if (!locations || locations.length === 0) {
        container.innerHTML =
            '<p class="empty-state">No location data available.</p>';
        return;
    }

    container.innerHTML = locations.map(location => `
        <div class="timeline-entry">

            <div class="timeline-meta">
                <strong>${escapeHTML(location.location)}</strong>
                <span>${location.report_count} reports</span>
            </div>

            <p>
                High-severity signals:
                ${location.high_severity_count}
            </p>

        </div>
    `).join("");
}
