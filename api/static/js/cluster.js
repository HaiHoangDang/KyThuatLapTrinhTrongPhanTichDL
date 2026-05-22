/**
 * cluster.js
 * Player Clusters page for the current K=3 player-season clustering output.
 */

const clusterNames = {
    0: "Rotation / Limited Minutes Players",
    1: "High Attacking Output Players",
    2: "Defensive Regular Starters"
};

const clusterColors = {
    0: "#3b82f6",
    1: "#10b981",
    2: "#8b5cf6"
};

const clusterPlotLayoutBase = typeof plotLayoutBase !== "undefined"
    ? plotLayoutBase
    : {
        font: {
            family: "'Inter', sans-serif",
            color: "#2d3748"
        },
        paper_bgcolor: "rgba(0,0,0,0)",
        plot_bgcolor: "rgba(0,0,0,0)",
        margin: { t: 40, r: 20, b: 60, l: 60 },
        hovermode: "closest"
    };

const clusterPlotConfig = typeof plotConfig !== "undefined"
    ? plotConfig
    : {
        responsive: true,
        displayModeBar: false
    };

let globalClusterFeatures = [];
let clusterTableInstance = null;

document.addEventListener("DOMContentLoaded", loadClusterData);

async function loadClusterData() {
    try {
        const [summaryData, featuresData, positionDistributionData] = await Promise.all([
            fetchJSONSafe("/api/analytics/cluster-summary"),
            fetchJSONSafe("/api/analytics/top-features-by-cluster"),
            fetchJSONSafe("/api/analytics/cluster-position-distribution").catch(() => [])
        ]);

        const cleanSummary = cleanClusterSummary(summaryData);
        globalClusterFeatures = cleanTopFeatures(featuresData);

        if (cleanSummary.length > 0) {
            renderClusterCards(cleanSummary);
            renderRadarChart(cleanSummary);
            renderSummaryTable(cleanSummary);
            populateClusterSelect(cleanSummary);
        } else {
            showEmptyMessage("cluster-cards-container", "No cluster summary data is available from the warehouse.");
            showEmptyMessage("chart-radar", "No cluster summary data is available for the radar chart.");
            renderSummaryTable([]);
            populateClusterSelectFromFeatures();
        }

        renderPositionDistribution(cleanPositionDistribution(positionDistributionData));
    } catch (error) {
        console.error("Failed to load cluster dashboard:", error);
        showEmptyMessage("cluster-cards-container", "Could not load cluster dashboard data.");
        showEmptyMessage("chart-radar", "Could not load cluster profile data.");
        showEmptyMessage("chart-cluster-pos", "Could not load position distribution data.");
        showEmptyMessage("chart-cluster-features", "Could not load top valuation drivers.");
    }
}

/* ===============================
   Fallback helpers
================================ */

function formatCompactEuroSafe(value) {
    if (typeof formatCompactEuro === "function") return formatCompactEuro(value);
    const numberValue = Number(value);
    if (!Number.isFinite(numberValue)) return "N/A";
    return new Intl.NumberFormat("en-IE", {
        style: "currency",
        currency: "EUR",
        notation: "compact",
        maximumFractionDigits: 1
    }).format(numberValue);
}

async function fetchJSONSafe(url) {
    if (typeof fetchJSON === "function") return fetchJSON(url);

    const response = await fetch(url);
    if (!response.ok) {
        throw new Error(`API Error (${response.status}): ${url}`);
    }
    return response.json();
}

function formatNumberSafe(value, digits = 2) {
    if (typeof formatNumber === "function") return formatNumber(value, digits);
    const numberValue = Number(value);
    if (!Number.isFinite(numberValue)) return "N/A";
    return numberValue.toLocaleString("en-US", {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits
    });
}

function safeNumber(value, fallback = 0) {
    const numberValue = Number(value);
    return Number.isFinite(numberValue) ? numberValue : fallback;
}

function getClusterNameSafe(clusterLabel, fallbackName = null) {
    if (fallbackName) return fallbackName;
    const numericLabel = Number(clusterLabel);
    return clusterNames[numericLabel] || `Cluster ${clusterLabel ?? "Unknown"}`;
}

function getClusterColor(clusterLabel) {
    const numericLabel = Number(clusterLabel);
    return clusterColors[numericLabel] || "#64748b";
}

function getClusterBadgeLocal(clusterLabel, clusterName = null) {
    const color = getClusterColor(clusterLabel);
    return `
        <span class="badge rounded-pill" style="background:${color}20; color:${color};">
            ${getClusterNameSafe(clusterLabel, clusterName)}
        </span>
    `;
}

function showEmptyMessage(elementId, message) {
    const element = document.getElementById(elementId);
    if (!element) return;

    if (element.classList.contains("js-plotly-plot")) {
        Plotly.purge(element);
    }

    element.innerHTML = `
        <div class="empty-chart-message">
            <h5>No data</h5>
            <p>${message}</p>
        </div>
    `;
}

function sortByClusterLabel(data) {
    return [...data].sort((a, b) => safeNumber(a.cluster_label) - safeNumber(b.cluster_label));
}

function formatFeatureName(name) {
    const names = {
        age: "Age",
        performance_gls: "Goals",
        performance_ast: "Assists",
        performance_g_plus_a: "Goals + Assists",
        goal_contribution: "Goal Contribution",
        per90_gls: "Goals per 90",
        per90_ast: "Assists per 90",
        per90_g_plus_a: "G+A per 90",
        goal_contribution_per90: "Goal Contribution per 90",
        standard_sh: "Shots",
        standard_sot: "Shots on Target",
        standard_sot_pct: "Shot on Target %",
        standard_g_per_sh: "Goals per Shot",
        standard_g_per_sot: "Goals per Shot on Target",
        shot_efficiency: "Shot Efficiency",
        performance_int: "Interceptions",
        performance_tklw: "Tackles Won",
        defensive_contribution: "Defensive Contribution",
        playing_time_90s: "90s Played",
        availability_ratio: "Availability",
        minutes_per_match: "Minutes per Match",
        team_success_ppm: "Team Points per Match",
        team_success_on_minus_off: "Team On-Off Impact"
    };

    if (!name) return "Unknown";
    return names[name] || String(name)
        .split("_")
        .map(word => word.charAt(0).toUpperCase() + word.slice(1))
        .join(" ");
}

/* ===============================
   Data normalization
================================ */

function getCorrelationValue(row) {
    return row.correlation ??
        row.pearson_corr ??
        row.correlation_with_market_value_log ??
        row.raw_corr ??
        row.pearson ??
        null;
}

function getAbsCorrelationValue(row) {
    return row.abs_correlation ??
        row.abs_corr ??
        row.abs_pearson ??
        Math.abs(safeNumber(getCorrelationValue(row), 0));
}

function cleanClusterSummary(data) {
    if (!Array.isArray(data)) return [];

    return data
        .map(row => ({
            ...row,
            cluster_label: Number(row.cluster_label),
            cluster_name: getClusterNameSafe(row.cluster_label, row.cluster_name),
            player_season_count: safeNumber(row.player_season_count, 0)
        }))
        .filter(row => [0, 1, 2].includes(row.cluster_label));
}

function cleanTopFeatures(data) {
    if (!Array.isArray(data)) return [];

    return data
        .map(row => ({
            ...row,
            cluster_label: Number(row.cluster_label),
            cluster_name: getClusterNameSafe(row.cluster_label, row.cluster_name),
            correlation: safeNumber(getCorrelationValue(row), null),
            abs_correlation: safeNumber(getAbsCorrelationValue(row), null),
            n: row.n ?? row.sample_size ?? null
        }))
        .filter(row =>
            [0, 1, 2].includes(row.cluster_label) &&
            row.feature &&
            row.correlation !== null
        );
}

function cleanPositionDistribution(data) {
    if (!Array.isArray(data)) return [];

    return data
        .map(row => ({
            ...row,
            cluster_label: Number(row.cluster_label),
            cluster_name: getClusterNameSafe(row.cluster_label, row.cluster_name),
            position: row.position || "Unknown",
            player_season_count: safeNumber(row.player_season_count, 0),
            cluster_position_pct: safeNumber(row.cluster_position_pct, 0)
        }))
        .filter(row => [0, 1, 2].includes(row.cluster_label));
}

/* ===============================
   Cluster cards
================================ */

function renderClusterCards(data) {
    const container = document.getElementById("cluster-cards-container");
    if (!container) return;

    container.innerHTML = "";

    sortByClusterLabel(data).forEach(item => {
        const color = getClusterColor(item.cluster_label);
        container.innerHTML += `
            <div class="col-lg-4 col-md-6 mb-3">
                <div class="analytics-card cluster-summary-card text-center h-100 mb-0 p-3"
                     style="border-top: 4px solid ${color};">
                    <div class="cluster-card-icon" style="background:${color}18; color:${color};">
                        <i class="fa-solid fa-users"></i>
                    </div>
                    <h6 class="fw-bold mb-2">${item.cluster_name}</h6>
                    <div class="text-muted small mb-2">Cluster ${item.cluster_label}</div>
                    <div class="fs-4 fw-bold" style="color:${color};">
                        ${formatCompactEuroSafe(item.avg_market_value_eur)}
                    </div>
                    <div class="small text-muted mb-2">Avg Market Value</div>
                    <div class="badge rounded-pill text-dark" style="background-color:${color}18;">
                        ${formatNumberSafe(item.player_season_count, 0)} player-seasons
                    </div>
                </div>
            </div>
        `;
    });
}

/* ===============================
   Radar chart
================================ */

function renderRadarChart(data) {
    const chartId = "chart-radar";
    if (!document.getElementById(chartId)) return;

    const metrics = [
        { key: "avg_goal_contribution_per90", label: "Goal Contribution/90" },
        { key: "avg_shot_efficiency", label: "Shot Efficiency" },
        { key: "avg_defensive_contribution", label: "Defensive Contribution" },
        { key: "avg_playing_time_90s", label: "90s Played" },
        { key: "avg_availability_ratio", label: "Availability" },
        { key: "avg_minutes_per_match", label: "Minutes/Match" }
    ];

    const maxValues = {};
    metrics.forEach(metric => {
        maxValues[metric.key] = Math.max(...data.map(row => safeNumber(row[metric.key], 0)), 0);
    });

    const traces = sortByClusterLabel(data).map(cluster => {
        const values = metrics.map(metric => {
            const maxValue = maxValues[metric.key] || 1;
            return safeNumber(cluster[metric.key], 0) / maxValue;
        });

        return {
            type: "scatterpolar",
            r: [...values, values[0]],
            theta: [...metrics.map(metric => metric.label), metrics[0].label],
            fill: "toself",
            name: cluster.cluster_name,
            line: {
                color: getClusterColor(cluster.cluster_label),
                width: 2
            },
            fillcolor: `${getClusterColor(cluster.cluster_label)}33`,
            customdata: metrics
                .map(metric => safeNumber(cluster[metric.key], 0))
                .concat([safeNumber(cluster[metrics[0].key], 0)]),
            hovertemplate:
                "<b>%{theta}</b><br>" +
                "Raw value: %{customdata:.2f}<br>" +
                "Normalized: %{r:.2f}<extra></extra>"
        };
    });

    Plotly.newPlot(chartId, traces, {
        ...clusterPlotLayoutBase,
        title: {
            text: "Cluster Performance Profiles",
            x: 0.02,
            xanchor: "left"
        },
        polar: {
            radialaxis: {
                visible: true,
                range: [0, 1],
                tickvals: [0, 0.25, 0.5, 0.75, 1],
                ticktext: ["0", "25%", "50%", "75%", "100%"]
            }
        },
        showlegend: true,
        legend: {
            orientation: "h",
            y: -0.18
        },
        margin: {
            t: 70,
            r: 40,
            b: 90,
            l: 40
        }
    }, clusterPlotConfig);
}

/* ===============================
   Position distribution
================================ */

function renderPositionDistribution(data) {
    const chartId = "chart-cluster-pos";

    if (!document.getElementById(chartId)) return;

    if (!Array.isArray(data) || data.length === 0) {
        showEmptyMessage(chartId, "No position distribution data is available from player_clusters and dim_player.");
        return;
    }

    const clusters = sortByClusterLabel(
        [...new Map(data.map(row => [row.cluster_label, row])).values()]
    );
    const positions = [...new Set(data.map(row => row.position))].sort();

    const traces = positions.map(position => ({
        x: clusters.map(cluster => cluster.cluster_name),
        y: clusters.map(cluster => {
            const match = data.find(row =>
                row.cluster_label === cluster.cluster_label &&
                row.position === position
            );
            return match ? match.cluster_position_pct * 100 : 0;
        }),
        type: "bar",
        name: position,
        customdata: clusters.map(cluster => {
            const match = data.find(row =>
                row.cluster_label === cluster.cluster_label &&
                row.position === position
            );
            return match ? match.player_season_count : 0;
        }),
        hovertemplate:
            "<b>%{x}</b><br>" +
            `Position: ${position}<br>` +
            "Share: %{y:.1f}%<br>" +
            "Player-seasons: %{customdata}<extra></extra>"
    }));

    Plotly.newPlot(chartId, traces, {
        ...clusterPlotLayoutBase,
        barmode: "stack",
        title: {
            text: "Position Distribution by Cluster",
            x: 0.02,
            xanchor: "left"
        },
        yaxis: {
            title: "Share of cluster player-seasons (%)",
            range: [0, 100]
        },
        xaxis: {
            title: "Cluster",
            tickangle: 20,
            automargin: true
        },
        legend: {
            orientation: "h",
            y: -0.25
        },
        margin: {
            t: 70,
            r: 30,
            b: 120,
            l: 70
        }
    }, clusterPlotConfig);
}

/* ===============================
   Feature drivers by cluster
================================ */

function populateClusterSelect(summaryData) {
    const select = document.getElementById("select-cluster-chart");
    if (!select) return;

    select.innerHTML = "";

    sortByClusterLabel(summaryData).forEach(item => {
        const option = document.createElement("option");
        option.value = String(item.cluster_label);
        option.textContent = item.cluster_name;
        select.appendChild(option);
    });

    select.addEventListener("change", event => renderTopFeaturesChart(event.target.value));

    if (summaryData.length > 0) {
        renderTopFeaturesChart(String(sortByClusterLabel(summaryData)[0].cluster_label));
    }
}

function populateClusterSelectFromFeatures() {
    const clusters = sortByClusterLabel(
        [...new Map(globalClusterFeatures.map(row => [row.cluster_label, row])).values()]
    );

    if (clusters.length === 0) {
        showEmptyMessage("chart-cluster-features", "No top features by cluster data is available.");
        return;
    }

    populateClusterSelect(clusters);
}

function renderTopFeaturesChart(clusterLabel) {
    const chartId = "chart-cluster-features";

    if (!document.getElementById(chartId)) return;

    const clusterData = globalClusterFeatures
        .filter(row => String(row.cluster_label) === String(clusterLabel))
        .sort((a, b) => b.abs_correlation - a.abs_correlation)
        .slice(0, 10)
        .reverse();

    if (clusterData.length === 0) {
        showEmptyMessage(chartId, `No valuation drivers are available for ${getClusterNameSafe(clusterLabel)}.`);
        return;
    }

    const correlations = clusterData.map(row => safeNumber(row.correlation));
    const color = getClusterColor(clusterLabel);

    Plotly.newPlot(chartId, [{
        x: correlations,
        y: clusterData.map(row => formatFeatureName(row.feature)),
        type: "bar",
        orientation: "h",
        marker: {
            color: correlations.map(value => value >= 0 ? color : "#ef4444"),
            opacity: 0.9
        },
        text: correlations.map(value => formatNumberSafe(value, 3)),
        textposition: "auto",
        customdata: clusterData.map(row => [row.cluster_name, row.n ?? "N/A"]),
        hovertemplate:
            "<b>%{y}</b><br>" +
            "Correlation: %{x:.3f}<br>" +
            "Cluster: %{customdata[0]}<br>" +
            "N: %{customdata[1]}<extra></extra>"
    }], {
        ...clusterPlotLayoutBase,
        title: {
            text: `Top Valuation Drivers - ${getClusterNameSafe(clusterLabel)}`,
            x: 0.02,
            xanchor: "left"
        },
        xaxis: {
            title: "Correlation",
            range: [-1, 1],
            zeroline: true,
            zerolinecolor: "#111827"
        },
        yaxis: {
            automargin: true
        },
        margin: {
            t: 70,
            r: 30,
            b: 60,
            l: 210
        }
    }, clusterPlotConfig);
}

/* ===============================
   Summary table
================================ */

function renderSummaryTable(data) {
    const table = document.getElementById("table-cluster");
    const tbody = document.querySelector("#table-cluster tbody");

    if (!table || !tbody) return;

    if (clusterTableInstance) {
        clusterTableInstance.destroy();
        clusterTableInstance = null;
    }

    tbody.innerHTML = "";

    if (!Array.isArray(data) || data.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="8" class="text-center text-muted">No cluster summary data available.</td>
            </tr>
        `;
        return;
    }

    sortByClusterLabel(data).forEach(item => {
        const row = document.createElement("tr");

        row.innerHTML = `
            <td>${getClusterBadgeLocal(item.cluster_label, item.cluster_name)}</td>
            <td>${formatNumberSafe(item.player_season_count, 0)}</td>
            <td class="fw-bold">${formatCompactEuroSafe(item.avg_market_value_eur)}</td>
            <td>${formatNumberSafe(item.avg_age, 1)}</td>
            <td>${formatNumberSafe(item.avg_goal_contribution_per90, 2)}</td>
            <td>${formatNumberSafe(item.avg_shot_efficiency, 2)}</td>
            <td>${formatNumberSafe(item.avg_defensive_contribution, 2)}</td>
            <td>${formatNumberSafe(item.avg_playing_time_90s, 1)}</td>
        `;

        tbody.appendChild(row);
    });

    if (window.$ && $.fn.DataTable) {
        clusterTableInstance = $("#table-cluster").DataTable({
            paging: false,
            searching: false,
            info: false,
            ordering: false
        });
    }
}
