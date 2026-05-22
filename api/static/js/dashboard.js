// api/static/js/dashboard.js

const API_BASE = "";

let marketValueByPositionChart = null;
let marketValueByClusterChart = null;
let correlationChart = null;

function formatEuro(value) {
    if (value === null || value === undefined || isNaN(value)) {
        return "N/A";
    }

    return "€" + Number(value).toLocaleString();
}

function formatNumber(value, digits = 2) {
    if (value === null || value === undefined || isNaN(value)) {
        return "N/A";
    }

    return Number(value).toFixed(digits);
}

async function fetchJSON(url) {
    const response = await fetch(url);

    if (!response.ok) {
        throw new Error(`API error: ${response.status} - ${url}`);
    }

    return await response.json();
}

function destroyChart(chart) {
    if (chart !== null) {
        chart.destroy();
    }
}

async function loadKPIs() {
    const data = await fetchJSON(`${API_BASE}/api/dw/overview-kpis`);

    document.getElementById("totalPlayerSeasons").innerText =
        data.total_player_seasons;

    document.getElementById("uniquePlayers").innerText =
        data.unique_players;

    document.getElementById("uniqueTeams").innerText =
        data.unique_teams;

    document.getElementById("avgMarketValue").innerText =
        formatEuro(data.avg_market_value_eur);

    document.getElementById("medianMarketValue").innerText =
        formatEuro(data.median_market_value_eur);
}

async function loadFilters() {
    const seasons = await fetchJSON(`${API_BASE}/api/dw/seasons`);
    const teams = await fetchJSON(`${API_BASE}/api/dw/teams`);
    const positions = await fetchJSON(`${API_BASE}/api/dw/positions`);
    const clusters = await fetchJSON(`${API_BASE}/api/dw/clusters`);

    const seasonSelect = document.getElementById("seasonFilter");
    const teamSelect = document.getElementById("teamFilter");
    const positionSelect = document.getElementById("positionFilter");
    const clusterSelect = document.getElementById("clusterFilter");

    seasons.forEach(row => {
        seasonSelect.innerHTML += `<option value="${row.season}">${row.season}</option>`;
    });

    teams.forEach(row => {
        teamSelect.innerHTML += `<option value="${row.team}">${row.team}</option>`;
    });

    positions.forEach(row => {
        positionSelect.innerHTML += `<option value="${row.position}">${row.position}</option>`;
    });

    clusters.forEach(row => {
        clusterSelect.innerHTML += `<option value="${row.cluster_label}">${row.cluster_label}</option>`;
    });
}

function buildPlayerQuery() {
    const season = document.getElementById("seasonFilter").value;
    const team = document.getElementById("teamFilter").value;
    const position = document.getElementById("positionFilter").value;
    const cluster = document.getElementById("clusterFilter").value;

    const params = new URLSearchParams();

    if (season) params.append("season", season);
    if (team) params.append("team", team);
    if (position) params.append("position", position);
    if (cluster) params.append("cluster", cluster);

    params.append("limit", "500");

    return `${API_BASE}/api/dw/players?${params.toString()}`;
}

async function loadPlayersTable() {
    const players = await fetchJSON(buildPlayerQuery());

    if ($.fn.DataTable.isDataTable("#playersTable")) {
        $("#playersTable").DataTable().destroy();
    }

    const tbody = document.getElementById("playersTableBody");
    tbody.innerHTML = "";

    players.forEach(row => {
        tbody.innerHTML += `
            <tr>
                <td>${row.player ?? "N/A"}</td>
                <td>${row.team ?? "N/A"}</td>
                <td>${row.season ?? "N/A"}</td>
                <td>${row.position ?? "N/A"}</td>
                <td>${row.age ?? "N/A"}</td>
                <td>${row.cluster_label ?? "N/A"}</td>
                <td>${row.performance_gls ?? 0}</td>
                <td>${row.performance_ast ?? 0}</td>
                <td>${formatNumber(row.goal_contribution_per90)}</td>
                <td>${formatNumber(row.playing_time_90s)}</td>
                <td>${formatEuro(row.market_value_eur)}</td>
            </tr>
        `;
    });

    $("#playersTable").DataTable({
        pageLength: 10,
        order: [[10, "desc"]]
    });
}

async function loadMarketValueByPositionChart() {
    const data = await fetchJSON(`${API_BASE}/api/dw/market-value-by-position`);

    const labels = data.map(row => row.position);
    const values = data.map(row => row.avg_market_value_eur);

    destroyChart(marketValueByPositionChart);

    marketValueByPositionChart = new Chart(
        document.getElementById("marketValueByPositionChart"),
        {
            type: "bar",
            data: {
                labels: labels,
                datasets: [{
                    label: "Average Market Value by Position",
                    data: values
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    title: {
                        display: true,
                        text: "Average Market Value by Position"
                    }
                },
                scales: {
                    y: {
                        ticks: {
                            callback: value => "€" + Number(value).toLocaleString()
                        }
                    }
                }
            }
        }
    );
}

async function loadMarketValueByClusterChart() {
    const data = await fetchJSON(`${API_BASE}/api/dw/market-value-by-cluster`);

    const labels = data.map(row => row.cluster_label);
    const values = data.map(row => row.avg_market_value_eur);

    destroyChart(marketValueByClusterChart);

    marketValueByClusterChart = new Chart(
        document.getElementById("marketValueByClusterChart"),
        {
            type: "bar",
            data: {
                labels: labels,
                datasets: [{
                    label: "Average Market Value by Cluster",
                    data: values
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    title: {
                        display: true,
                        text: "Average Market Value by Cluster"
                    }
                },
                scales: {
                    y: {
                        ticks: {
                            callback: value => "€" + Number(value).toLocaleString()
                        }
                    }
                }
            }
        }
    );
}

async function loadCorrelationChart() {
    const data = await fetchJSON(`${API_BASE}/api/analytics/market-value-correlation`);

    const topData = data.slice(0, 12).reverse();

    const labels = topData.map(row => row.feature);
    const values = topData.map(row => row.correlation_with_market_value_log);

    destroyChart(correlationChart);

    correlationChart = new Chart(
        document.getElementById("correlationChart"),
        {
            type: "bar",
            data: {
                labels: labels,
                datasets: [{
                    label: "Correlation with Log Market Value",
                    data: values
                }]
            },
            options: {
                indexAxis: "y",
                responsive: true,
                plugins: {
                    title: {
                        display: true,
                        text: "Top Correlated Performance Features"
                    }
                },
                scales: {
                    x: {
                        min: -1,
                        max: 1
                    }
                }
            }
        }
    );
}

async function loadFeatureGroupTable() {
    const data = await fetchJSON(`${API_BASE}/api/analytics/feature-groups`);

    if ($.fn.DataTable.isDataTable("#featureGroupTable")) {
        $("#featureGroupTable").DataTable().destroy();
    }

    const tbody = document.querySelector("#featureGroupTable tbody");
    tbody.innerHTML = "";

    data.forEach(row => {
        tbody.innerHTML += `
            <tr>
                <td>${row.feature_group}</td>
                <td>${formatNumber(row.avg_abs_correlation, 3)}</td>
                <td>${row.top_feature}</td>
                <td>${formatNumber(row.top_feature_correlation, 3)}</td>
            </tr>
        `;
    });

    $("#featureGroupTable").DataTable({
        pageLength: 5,
        searching: false,
        lengthChange: false
    });
}

async function loadClusterSummaryTable() {
    const data = await fetchJSON(`${API_BASE}/api/analytics/cluster-summary`);

    if ($.fn.DataTable.isDataTable("#clusterSummaryTable")) {
        $("#clusterSummaryTable").DataTable().destroy();
    }

    const tbody = document.querySelector("#clusterSummaryTable tbody");
    tbody.innerHTML = "";

    data.forEach(row => {
        tbody.innerHTML += `
            <tr>
                <td>${row.cluster_label}</td>
                <td>${row.player_season_count}</td>
                <td>${row.unique_players}</td>
                <td>${formatEuro(row.avg_market_value_eur)}</td>
                <td>${formatEuro(row.median_market_value_eur)}</td>
                <td>${formatNumber(row.avg_goal_contribution_per90)}</td>
                <td>${formatNumber(row.avg_defensive_contribution)}</td>
            </tr>
        `;
    });

    $("#clusterSummaryTable").DataTable({
        pageLength: 5
    });
}

async function loadScoutingTables() {
    const undervalued = await fetchJSON(`${API_BASE}/api/dw/scouting/undervalued?limit=30`);
    const overvalued = await fetchJSON(`${API_BASE}/api/dw/scouting/overvalued?limit=30`);

    loadScoutingTable("#undervaluedTable", undervalued, "asc");
    loadScoutingTable("#overvaluedTable", overvalued, "desc");
}

function loadScoutingTable(tableId, data, orderDirection) {
    if ($.fn.DataTable.isDataTable(tableId)) {
        $(tableId).DataTable().destroy();
    }

    const tbody = document.querySelector(`${tableId} tbody`);
    tbody.innerHTML = "";

    data.forEach(row => {
        tbody.innerHTML += `
            <tr>
                <td>${row.player}</td>
                <td>${row.team}</td>
                <td>${row.position}</td>
                <td>${row.cluster_label}</td>
                <td>${formatEuro(row.market_value_eur)}</td>
                <td>${formatEuro(row.expected_market_value_eur)}</td>
                <td>${formatEuro(row.market_value_gap)}</td>
            </tr>
        `;
    });

    $(tableId).DataTable({
        pageLength: 5,
        order: [[6, orderDirection]]
    });
}

async function loadDashboard() {
    await loadKPIs();
    await loadFilters();

    await loadMarketValueByPositionChart();
    await loadMarketValueByClusterChart();
    await loadCorrelationChart();

    await loadFeatureGroupTable();
    await loadPlayersTable();
    await loadClusterSummaryTable();
    await loadScoutingTables();
}

document.getElementById("applyFiltersBtn").addEventListener("click", async () => {
    await loadPlayersTable();
});

loadDashboard();