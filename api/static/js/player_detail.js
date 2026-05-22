// api/static/js/player_detail.js

let playerSeasonTableInstance = null;

document.addEventListener("DOMContentLoaded", () => {
    loadPlayerDetailPage();
});

function getClusterName(clusterId) {
    const names = {
        0: "Rotation Players",
        1: "Elite Attackers",
        2: "Defensive Players",
        3: "Outliers",
        4: "Creative Attackers"
    };

    if (clusterId === null || clusterId === undefined) {
        return "Unclustered";
    }

    return names[clusterId] || "Unclustered";
}

function safeNum(value) {
    if (value === null || value === undefined || isNaN(value)) {
        return 0;
    }

    return Number(value);
}

function normalizeValue(value, maxValue) {
    if (!maxValue || maxValue === 0) return 0;
    return Math.min(1, safeNum(value) / maxValue);
}

async function loadPlayerDetailPage() {
    try {
        const playerId = document.getElementById("player-id").value;
        const detailQuery = buildPlayerDetailQuery();

        const detail = await fetchJSON(`/api/dw/player/${playerId}${detailQuery}`);
        const seasons = await fetchJSON(`/api/dw/player/${playerId}/seasons`);
        const profileBenchmark = await fetchJSON(`/api/dw/player/${playerId}/profile-benchmark${detailQuery}`);

        renderPlayerHero(detail);
        renderPlayerKPIs(detail);
        renderMarketProgression(seasons);
        renderPerformanceRadar(profileBenchmark);
        renderSeasonBreakdown(seasons);
        renderPlayerProfileInsight(detail);
        renderSeasonTable(seasons);

    } catch (error) {
        console.error("Failed to load player detail page:", error);
    }
}

function buildPlayerDetailQuery() {
    const sourceParams = new URLSearchParams(window.location.search);
    const apiParams = new URLSearchParams();

    const seasonId = sourceParams.get("season_id");
    const teamId = sourceParams.get("team_id");
    const season = sourceParams.get("season");

    if (seasonId) {
        apiParams.append("season_id", seasonId);
    } else if (season) {
        apiParams.append("season", season);
    }

    if (teamId) {
        apiParams.append("team_id", teamId);
    }

    const queryString = apiParams.toString();
    return queryString ? `?${queryString}` : "";
}

function renderPlayerHero(player) {
    const playerName = player.player || "Unknown Player";

    document.getElementById("player-initial").textContent =
        playerName.charAt(0).toUpperCase();

    document.getElementById("player-name").textContent =
        playerName;

    document.getElementById("player-nationality").textContent =
        player.nationality || "N/A";

    document.getElementById("player-team").textContent =
        player.team || "N/A";

    document.getElementById("player-position").textContent =
        player.position || "N/A";

    document.getElementById("player-age").textContent =
        player.age ? `${player.age} tuổi` : "N/A";

    document.getElementById("player-market-value").textContent =
        formatCompactEuro(player.market_value_eur);

    document.getElementById("player-season").textContent =
        player.season || "Mùa gần nhất";

    document.getElementById("player-cluster").textContent =
        getClusterName(player.cluster_label);
}

function renderPlayerKPIs(player) {
    document.getElementById("kpi-goals").textContent =
        safeValue(player.performance_gls, 0);

    document.getElementById("kpi-assists").textContent =
        safeValue(player.performance_ast, 0);

    document.getElementById("kpi-ga90").textContent =
        formatNumber(player.goal_contribution_per90, 2);

    document.getElementById("kpi-90s").textContent =
        formatNumber(player.playing_time_90s, 1);
}

function renderMarketProgression(seasons) {
    const trace = {
        x: seasons.map(row => row.season),
        y: seasons.map(row => row.market_value_eur),
        type: "scatter",
        mode: "lines+markers",
        line: {
            color: "#16a34a",
            width: 4
        },
        marker: {
            size: 9,
            color: "#22c55e"
        },
        text: seasons.map(row => formatCompactEuro(row.market_value_eur)),
        hovertemplate:
            "<b>%{x}</b><br>" +
            "Market Value: %{text}<extra></extra>"
    };

    const layout = {
        ...plotLayoutBase,
        title: {
            text: "Market Value theo mùa",
            x: 0.02,
            xanchor: "left"
        },
        xaxis: {
            title: "Season"
        },
        yaxis: {
            title: "Market Value EUR",
            tickformat: "~s"
        },
        margin: {
            l: 70,
            r: 30,
            t: 70,
            b: 60
        }
    };

    Plotly.newPlot(
        "chart-market-progression",
        [trace],
        layout,
        plotConfig
    );
}

function renderPerformanceRadar(profile) {
    const values = [
        safeNum(profile.attacking_percentile),
        safeNum(profile.shooting_percentile),
        safeNum(profile.defensive_percentile),
        safeNum(profile.playing_time_percentile),
        safeNum(profile.team_impact_percentile)
    ];

    const labels = [
        "Tấn công",
        "Dứt điểm",
        "Phòng ngự",
        "Thời lượng",
        "Tác động đội"
    ];

    const hoverText = [
        `G+A/90: ${formatNumber(profile.goal_contribution_per90, 2)}`,
        `Shot Efficiency: ${formatNumber(profile.shot_efficiency, 3)}`,
        `Defensive Contribution: ${formatNumber(profile.defensive_contribution, 2)}`,
        `90s Played: ${formatNumber(profile.playing_time_90s, 1)}`,
        `Team PPM: ${formatNumber(profile.team_success_ppm, 2)}`
    ];

    const trace = {
        type: "scatterpolar",
        r: [...values, values[0]],
        theta: [...labels, labels[0]],
        fill: "toself",
        name: profile.player,
        text: [...hoverText, hoverText[0]],
        hovertemplate:
            "<b>%{theta}</b><br>" +
            "Percentile trong nhóm cùng vị trí: %{r:.2f}<br>" +
            "%{text}<extra></extra>",
        line: {
            color: "#2563eb",
            width: 3
        },
        fillcolor: "rgba(37, 99, 235, 0.25)"
    };

    const layout = {
        ...plotLayoutBase,
        title: {
            text: `Performance percentile so với nhóm ${profile.position || ""} - ${profile.season || ""}`,
            x: 0.02,
            xanchor: "left"
        },
        polar: {
            radialaxis: {
                visible: true,
                range: [0, 1],
                tickvals: [0, 0.25, 0.5, 0.75, 1],
                ticktext: ["0%", "25%", "50%", "75%", "100%"]
            }
        },
        showlegend: false,
        margin: {
            l: 40,
            r: 40,
            t: 80,
            b: 40
        }
    };

    Plotly.newPlot(
        "chart-performance-radar",
        [trace],
        layout,
        plotConfig
    );
}

function renderSeasonBreakdown(seasons) {
    const goalsTrace = {
        x: seasons.map(row => row.season),
        y: seasons.map(row => row.performance_gls),
        type: "bar",
        name: "Goals",
        marker: {
            color: "#7c3aed"
        }
    };

    const assistsTrace = {
        x: seasons.map(row => row.season),
        y: seasons.map(row => row.performance_ast),
        type: "bar",
        name: "Assists",
        marker: {
            color: "#2563eb"
        }
    };

    const ga90Trace = {
        x: seasons.map(row => row.season),
        y: seasons.map(row => row.goal_contribution_per90),
        type: "scatter",
        mode: "lines+markers",
        name: "G+A/90",
        yaxis: "y2",
        line: {
            color: "#16a34a",
            width: 3
        }
    };

    const layout = {
        ...plotLayoutBase,
        title: {
            text: "Goals, Assists và G+A/90",
            x: 0.02,
            xanchor: "left"
        },
        barmode: "group",
        yaxis: {
            title: "Goals / Assists"
        },
        yaxis2: {
            title: "G+A/90",
            overlaying: "y",
            side: "right"
        },
        margin: {
            l: 60,
            r: 60,
            t: 70,
            b: 60
        }
    };

    Plotly.newPlot(
        "chart-season-breakdown",
        [goalsTrace, assistsTrace, ga90Trace],
        layout,
        plotConfig
    );
}

function renderPlayerProfileInsight(player) {
    const clusterName = getClusterName(player.cluster_label);

    let html = "";

    if (player.cluster_label === 1) {
        html = `
            <h4>${clusterName}</h4>
            <p>
                Cầu thủ thuộc nhóm tấn công ưu tú. Nhóm này thường có output tấn công nổi bật,
                đóng góp bàn thắng/kiến tạo rõ ràng và thường được thị trường định giá cao.
            </p>
        `;
    } else if (player.cluster_label === 4) {
        html = `
            <h4>${clusterName}</h4>
            <p>
                Cầu thủ thuộc nhóm sáng tạo tấn công. Có thể đóng góp qua kiến tạo,
                tạo cơ hội, khả năng tham gia vào pha bóng và output sáng tạo.
            </p>
        `;
    } else if (player.cluster_label === 2) {
        html = `
            <h4>${clusterName}</h4>
            <p>
                Cầu thủ thiên về phòng ngự. Nên được đánh giá qua defensive contribution,
                interceptions, tackles won và vai trò chiến thuật.
            </p>
        `;
    } else if (player.cluster_label === 0) {
        html = `
            <h4>${clusterName}</h4>
            <p>
                Cầu thủ thuộc nhóm rotation. Thường có vai trò xoay tua,
                thời lượng thi đấu hoặc output không quá nổi bật so với nhóm elite.
            </p>
        `;
    } else if (player.cluster_label === 3) {
        html = `
            <h4>${clusterName}</h4>
            <p>
                Cầu thủ thuộc nhóm outlier. Profile có thể khác biệt so với phần lớn dataset,
                cần được phân tích riêng theo ngữ cảnh.
            </p>
        `;
    } else {
        html = `
            <h4>Unclustered</h4>
            <p>
                Cầu thủ chưa có thông tin phân cụm trong bảng player_clusters.
            </p>
        `;
    }

    html += `
        <div class="profile-mini-stats">
            <div>
                <span>Position</span>
                <strong>${player.position || "N/A"}</strong>
            </div>

            <div>
                <span>Age</span>
                <strong>${player.age || "N/A"}</strong>
            </div>

            <div>
                <span>Market Value</span>
                <strong>${formatCompactEuro(player.market_value_eur)}</strong>
            </div>

            <div>
                <span>G+A/90</span>
                <strong>${formatNumber(player.goal_contribution_per90, 2)}</strong>
            </div>
        </div>
    `;

    document.getElementById("player-profile-insight").innerHTML = html;
}

function renderSeasonTable(seasons) {
    if (playerSeasonTableInstance) {
        playerSeasonTableInstance.destroy();
    }

    document.getElementById("season-record-count").textContent =
        `${seasons.length} records`;

    const tbody = document.querySelector("#table-player-seasons tbody");
    tbody.innerHTML = "";

    seasons.forEach(row => {
        const tr = document.createElement("tr");

        tr.innerHTML = `
            <td>${safeValue(row.season)}</td>
            <td>${safeValue(row.team)}</td>
            <td>${safeValue(row.performance_gls, 0)}</td>
            <td>${safeValue(row.performance_ast, 0)}</td>
            <td>${safeValue(row.performance_g_plus_a, 0)}</td>
            <td>${formatNumber(row.goal_contribution_per90, 2)}</td>
            <td>${formatNumber(row.shot_efficiency, 3)}</td>
            <td>${formatNumber(row.defensive_contribution, 2)}</td>
            <td>${formatNumber(row.playing_time_90s, 1)}</td>
            <td class="fw-bold text-success">${formatCompactEuro(row.market_value_eur)}</td>
        `;

        tbody.appendChild(tr);
    });

    playerSeasonTableInstance = $("#table-player-seasons").DataTable({
        pageLength: 5,
        order: [[0, "desc"]],
        responsive: false,
        autoWidth: false,
        language: {
            search: "_INPUT_",
            searchPlaceholder: "Search seasons..."
        }
    });
}
