// static/js/correlation.js
// Dashboard: Market Value & Performance Correlation

let globalPositionCorrelationData = [];
let globalClusterCorrelationData = [];

/* =========================================================
   Feature formatting
========================================================= */

function formatFeatureName(feature) {
    if (!feature) return "Không xác định";

    const customNames = {
        performance_gls: "Bàn thắng",
        performance_ast: "Kiến tạo",
        performance_g_plus_a: "Bàn thắng + Kiến tạo",
        goal_contribution: "Đóng góp bàn thắng",

        per90_gls: "Bàn thắng mỗi 90 phút",
        per90_ast: "Kiến tạo mỗi 90 phút",
        per90_g_plus_a: "G+A mỗi 90 phút",
        goal_contribution_per90: "Đóng góp bàn thắng mỗi 90 phút",

        standard_sh: "Số cú sút",
        standard_sot: "Sút trúng đích",
        standard_sot_pct: "Tỷ lệ sút trúng đích",
        standard_g_per_sh: "Bàn thắng mỗi cú sút",
        standard_g_per_sot: "Bàn thắng mỗi cú sút trúng đích",
        shot_efficiency: "Hiệu quả dứt điểm",

        performance_int: "Cắt bóng",
        performance_tklw: "Tắc bóng thắng",
        defensive_contribution: "Đóng góp phòng ngự",

        playing_time_mp: "Số trận thi đấu",
        playing_time_starts: "Số trận đá chính",
        playing_time_min: "Số phút thi đấu",
        playing_time_min_pct: "Tỷ lệ phút thi đấu",
        playing_time_90s: "Số trận quy đổi 90 phút",
        availability_ratio: "Tỷ lệ sẵn sàng thi đấu",
        minutes_per_match: "Số phút trung bình mỗi trận",

        team_success_ppm: "Điểm trung bình của đội",
        team_success_on_minus_off: "Tác động On-Off của đội",

        age: "Tuổi"
    };

    return customNames[feature] || String(feature)
        .replaceAll("_", " ")
        .replace(/\b\w/g, char => char.toUpperCase());
}

function getFeatureGroup(feature) {
    const attacking = [
        "performance_gls",
        "performance_ast",
        "performance_g_plus_a",
        "goal_contribution",
        "per90_gls",
        "per90_ast",
        "per90_g_plus_a",
        "goal_contribution_per90"
    ];

    const shooting = [
        "standard_sh",
        "standard_sot",
        "standard_sot_pct",
        "standard_g_per_sh",
        "standard_g_per_sot",
        "shot_efficiency"
    ];

    const defensive = [
        "performance_int",
        "performance_tklw",
        "defensive_contribution"
    ];

    const playingTime = [
        "playing_time_mp",
        "playing_time_starts",
        "playing_time_min",
        "playing_time_min_pct",
        "playing_time_90s",
        "availability_ratio",
        "minutes_per_match"
    ];

    const teamImpact = [
        "team_success_ppm",
        "team_success_on_minus_off"
    ];

    const playerContext = [
        "age"
    ];

    if (attacking.includes(feature)) return "Tấn công";
    if (shooting.includes(feature)) return "Dứt điểm";
    if (defensive.includes(feature)) return "Phòng ngự";
    if (playingTime.includes(feature)) return "Thời lượng thi đấu";
    if (teamImpact.includes(feature)) return "Tác động đội bóng";
    if (playerContext.includes(feature)) return "Bối cảnh cầu thủ";

    return "Khác";
}

function translateFeatureGroup(group) {
    const names = {
        attacking_volume: "Tấn công",
        attacking_per90: "Tấn công",
        Attacking: "Tấn công",
        "Attacking Volume": "Tấn công",
        "Attacking Per90": "Tấn công",

        shooting: "Dứt điểm",
        Shooting: "Dứt điểm",

        defensive: "Phòng ngự",
        Defensive: "Phòng ngự",

        playing_time: "Thời lượng thi đấu",
        "Playing Time": "Thời lượng thi đấu",

        team_context: "Tác động đội bóng",
        "Team Impact": "Tác động đội bóng",
        "Team Context": "Tác động đội bóng",

        player_context: "Bối cảnh cầu thủ",
        "Player Context": "Bối cảnh cầu thủ",

        Khác: "Khác"
    };

    return names[group] || group || "Khác";
}

function getFeatureGroupColor(group) {
    const colors = {
        "Tấn công": "#7c3aed",
        "Dứt điểm": "#f97316",
        "Phòng ngự": "#16a34a",
        "Thời lượng thi đấu": "#2563eb",
        "Tác động đội bóng": "#f59e0b",
        "Bối cảnh cầu thủ": "#64748b",
        "Khác": "#64748b"
    };

    return colors[group] || "#64748b";
}

function safeNumber(value, fallback = 0) {
    const num = Number(value);
    if (value === null || value === undefined || Number.isNaN(num)) {
        return fallback;
    }
    return num;
}

function getCorrelationStrength(value) {
    const absValue = Math.abs(Number(value));

    if (absValue >= 0.70) return "Rất mạnh";
    if (absValue >= 0.50) return "Mạnh";
    if (absValue >= 0.30) return "Trung bình";
    if (absValue >= 0.10) return "Yếu";
    return "Rất yếu";
}

function getInterpretation(row) {
    const feature = row.feature_display;
    const group = row.feature_group;
    const corr = row.correlation;

    if (corr < 0) {
        return `${feature} có tương quan âm với log market value trong tập dữ liệu này. Cần kiểm tra thêm theo vị trí, tuổi và thời lượng thi đấu.`;
    }

    if (Math.abs(corr) < 0.10) {
        return `${feature} có liên hệ tuyến tính rất yếu với market value trong tập dữ liệu hiện tại.`;
    }

    if (group === "Thời lượng thi đấu") {
        return `Cầu thủ có ${feature.toLowerCase()} cao hơn thường có vai trò ổn định hơn và market value cao hơn.`;
    }

    if (group === "Tấn công") {
        return `${feature} phản ánh output tấn công, thường được thị trường đánh giá cao hơn.`;
    }

    if (group === "Dứt điểm") {
        return `${feature} thể hiện khối lượng hoặc hiệu quả dứt điểm, có xu hướng đi cùng valuation cao hơn.`;
    }

    if (group === "Phòng ngự") {
        return `${feature} có liên hệ với market value, nhưng cần đọc theo vị trí vì defender và midfielder được định giá khác forward.`;
    }

    if (group === "Tác động đội bóng") {
        return `${feature} phản ánh bối cảnh thành công của đội, có thể hỗ trợ định giá cầu thủ nhưng không nên xem là nguyên nhân trực tiếp.`;
    }

    if (group === "Bối cảnh cầu thủ") {
        return `${feature} là biến nền quan trọng, đặc biệt vì tuổi và tiềm năng ảnh hưởng mạnh tới market value.`;
    }

    return `${feature} có tương quan dương với log giá trị thị trường.`;
}

/* =========================================================
   Data cleaning
========================================================= */

function cleanCorrelationData(data) {
    if (!Array.isArray(data)) return [];

    return data
        .map(row => {
            const corr =
                row.pearson ??
                row.pearson_corr ??
                row.correlation_with_market_value_log ??
                row.correlation ??
                row.raw_corr;

            const spearman =
                row.spearman ??
                row.spearman_corr ??
                null;

            const featureGroup =
                translateFeatureGroup(row.feature_group) ||
                getFeatureGroup(row.feature);

            return {
                feature: row.feature,
                feature_display: formatFeatureName(row.feature),
                feature_group: featureGroup || getFeatureGroup(row.feature),
                correlation: Number(corr),
                abs_correlation: Math.abs(Number(corr)),
                spearman_corr: spearman !== null && spearman !== undefined ? Number(spearman) : null,
                p_value: row.p_value ?? row.pearson_p_value ?? null,
                n: row.n !== undefined && row.n !== null ? Number(row.n) : safeNumber(row.sample_size, null)
            };
        })
        .filter(row =>
            row.feature &&
            row.correlation !== null &&
            row.correlation !== undefined &&
            !Number.isNaN(row.correlation)
        );
}

function getGroupAvgAbs(row) {
    return safeNumber(
        row.avg_abs_correlation ??
        row.mean_abs_spearman ??
        row.max_abs_spearman ??
        row.mean_abs_pearson ??
        row.avg_abs_pearson ??
        row.abs_corr ??
        row.avg_abs_corr,
        0
    );
}

function cleanGroupData(groupData) {
    if (!Array.isArray(groupData)) return [];

    return groupData
        .map(row => ({
            feature_group: translateFeatureGroup(row.feature_group),
            avg_abs_correlation: getGroupAvgAbs(row),
            feature_count: safeNumber(row.feature_count ?? row.n_features, null)
        }))
        .filter(row =>
            row.feature_group &&
            row.avg_abs_correlation !== null &&
            row.avg_abs_correlation !== undefined &&
            !Number.isNaN(row.avg_abs_correlation)
        )
        .sort((a, b) => b.avg_abs_correlation - a.avg_abs_correlation);
}

/* =========================================================
   Empty state
========================================================= */

function showEmptyChart(elementId, message) {
    const el = document.getElementById(elementId);
    if (!el) return;

    if (el.classList.contains("js-plotly-plot")) {
        Plotly.purge(el);
    }

    el.innerHTML = `
        <div class="empty-chart-message">
            <h5>Chưa có dữ liệu</h5>
            <p>${message}</p>
        </div>
    `;
}

/* =========================================================
   Summary Cards
========================================================= */

function loadSummaryCards(correlationData, groupData) {
    const positive = [...correlationData]
        .filter(row => row.correlation > 0)
        .sort((a, b) => b.correlation - a.correlation);

    const strongest = positive[0];

    const weakest = [...correlationData]
        .sort((a, b) => Math.abs(a.correlation) - Math.abs(b.correlation))[0];

    const cleanGroups = cleanGroupData(groupData);
    const dominantGroup = cleanGroups[0];

    const featureCountEl = document.getElementById("feature-count");
    const strongestFeatureEl = document.getElementById("strongest-positive-feature");
    const strongestValueEl = document.getElementById("strongest-positive-value");
    const weakestFeatureEl = document.getElementById("weakest-feature");
    const weakestValueEl = document.getElementById("weakest-value");
    const dominantGroupEl = document.getElementById("dominant-group");
    const dominantGroupValueEl = document.getElementById("dominant-group-value");

    if (strongest && strongestFeatureEl && strongestValueEl) {
        strongestFeatureEl.innerText = strongest.feature_display;
        strongestValueEl.innerText = `Pearson: ${strongest.correlation.toFixed(3)}`;
    }

    if (weakest && weakestFeatureEl && weakestValueEl) {
        weakestFeatureEl.innerText = weakest.feature_display;
        weakestValueEl.innerText = `Pearson: ${weakest.correlation.toFixed(3)}`;
    }

    if (featureCountEl) {
        featureCountEl.innerText = correlationData.length;
    }

    if (dominantGroup && dominantGroupEl && dominantGroupValueEl) {
        dominantGroupEl.innerText = dominantGroup.feature_group;
        dominantGroupValueEl.innerText =
            `Tương quan TB: ${dominantGroup.avg_abs_correlation.toFixed(3)}`;
    }
}

/* =========================================================
   Overall Correlation Bar Chart
========================================================= */

function renderMarketValueDriverChart(correlationData) {
    const topData = [...correlationData]
        .filter(row => row.correlation > 0)
        .sort((a, b) => b.correlation - a.correlation)
        .slice(0, 18)
        .reverse();

    if (topData.length === 0) {
        showEmptyChart("chart-market-value-drivers", "Không có dữ liệu correlation tổng quan.");
        return;
    }

    const maxCorr = Math.max(...topData.map(row => row.correlation));

    const trace = {
        x: topData.map(row => row.correlation),
        y: topData.map(row => row.feature_display),
        type: "bar",
        orientation: "h",
        marker: {
            color: topData.map(row => getFeatureGroupColor(row.feature_group))
        },
        text: topData.map(row => row.correlation.toFixed(3)),
        textposition: "auto",
        customdata: topData.map(row => [
            row.feature_group,
            getCorrelationStrength(row.correlation),
            row.spearman_corr,
            row.n
        ]),
        hovertemplate:
            "<b>%{y}</b><br>" +
            "Pearson: %{x:.3f}<br>" +
            "Spearman: %{customdata[2]:.3f}<br>" +
            "Nhóm chỉ số: %{customdata[0]}<br>" +
            "Mức độ: %{customdata[1]}<br>" +
            "N: %{customdata[3]}<extra></extra>"
    };

    const layout = {
        ...plotLayoutBase,
        title: {
            text: "Các chỉ số hiệu suất liên hệ mạnh nhất với giá trị thị trường",
            x: 0.02,
            xanchor: "left"
        },
        xaxis: {
            title: "Hệ số tương quan Pearson với log market value",
            range: [0, Math.min(1, maxCorr + 0.08)]
        },
        yaxis: {
            automargin: true
        },
        margin: {
            l: 240,
            r: 40,
            t: 70,
            b: 70
        },
        showlegend: false
    };

    Plotly.newPlot("chart-market-value-drivers", [trace], layout, plotConfig);
}

/* =========================================================
   Feature Group Chart
========================================================= */

function renderFeatureGroupChart(groupData) {
    const cleanData = cleanGroupData(groupData);

    if (cleanData.length === 0) {
        showEmptyChart("chart-group-corr", "Không có dữ liệu feature group correlation.");
        return;
    }

    const trace = {
        x: cleanData.map(row => row.feature_group),
        y: cleanData.map(row => row.avg_abs_correlation),
        type: "bar",
        marker: {
            color: cleanData.map(row => getFeatureGroupColor(row.feature_group))
        },
        text: cleanData.map(row => row.avg_abs_correlation.toFixed(3)),
        textposition: "auto",
        hovertemplate:
            "<b>%{x}</b><br>" +
            "Tương quan tuyệt đối TB: %{y:.3f}<extra></extra>"
    };

    const layout = {
        ...plotLayoutBase,
        title: {
            text: "Nhóm chỉ số nào liên hệ mạnh hơn?",
            x: 0.02,
            xanchor: "left"
        },
        yaxis: {
            title: "Tương quan tuyệt đối trung bình",
            range: [0, 1]
        },
        xaxis: {
            tickangle: -20,
            automargin: true
        },
        margin: {
            l: 70,
            r: 30,
            t: 70,
            b: 100
        }
    };

    Plotly.newPlot("chart-group-corr", [trace], layout, plotConfig);
}

/* =========================================================
   Top Driver Category Breakdown
========================================================= */

function renderDriverCategoryBreakdown(correlationData) {
    const topData = [...correlationData]
        .filter(row => row.correlation > 0)
        .sort((a, b) => b.correlation - a.correlation)
        .slice(0, 18);

    if (topData.length === 0) {
        showEmptyChart("chart-driver-category-breakdown", "Không có dữ liệu top drivers.");
        return;
    }

    const counts = {};

    topData.forEach(row => {
        counts[row.feature_group] = (counts[row.feature_group] || 0) + 1;
    });

    const labels = Object.keys(counts);
    const values = Object.values(counts);

    const trace = {
        labels,
        values,
        type: "pie",
        hole: 0.55,
        marker: {
            colors: labels.map(label => getFeatureGroupColor(label))
        },
        textinfo: "label+percent",
        hovertemplate:
            "<b>%{label}</b><br>" +
            "Số feature trong top drivers: %{value}<br>" +
            "Tỷ trọng: %{percent}<extra></extra>"
    };

    const layout = {
        ...plotLayoutBase,
        title: {
            text: "Cơ cấu nhóm chỉ số trong Top Drivers",
            x: 0.02,
            xanchor: "left"
        },
        showlegend: true,
        margin: {
            l: 30,
            r: 30,
            t: 70,
            b: 40
        }
    };

    Plotly.newPlot("chart-driver-category-breakdown", [trace], layout, plotConfig);
}

/* =========================================================
   Correlation Strength Distribution
========================================================= */

function renderStrengthDistributionChart(correlationData) {
    const buckets = {
        "Rất mạnh": 0,
        "Mạnh": 0,
        "Trung bình": 0,
        "Yếu": 0,
        "Rất yếu": 0
    };

    correlationData.forEach(row => {
        const strength = getCorrelationStrength(row.correlation);
        buckets[strength] += 1;
    });

    const labels = Object.keys(buckets);
    const values = Object.values(buckets);

    const trace = {
        labels,
        values,
        type: "pie",
        hole: 0.55,
        marker: {
            colors: ["#14532d", "#16a34a", "#f59e0b", "#60a5fa", "#d1d5db"]
        },
        textinfo: "label+percent",
        hovertemplate:
            "<b>%{label}</b><br>" +
            "Số lượng chỉ số: %{value}<br>" +
            "Tỷ trọng: %{percent}<extra></extra>"
    };

    const layout = {
        ...plotLayoutBase,
        title: {
            text: "Mức độ mạnh/yếu của các tương quan",
            x: 0.02,
            xanchor: "left"
        },
        showlegend: true,
        margin: {
            l: 30,
            r: 30,
            t: 70,
            b: 40
        }
    };

    Plotly.newPlot("chart-strength-distribution", [trace], layout, plotConfig);
}

/* =========================================================
   Position Correlation
========================================================= */

function getPositionFromRow(row) {
    return row.position ?? row.position_group ?? row.player_position ?? row.group ?? "Unknown";
}

function cleanPositionCorrelationData(data) {
    if (!Array.isArray(data)) return [];

    return data
        .map(row => {
            const corr =
                row.pearson ??
                row.pearson_corr ??
                row.correlation ??
                row.correlation_with_market_value_log;

            return {
                position: getPositionFromRow(row),
                feature: row.feature,
                feature_display: formatFeatureName(row.feature),
                feature_group: translateFeatureGroup(row.feature_group) || getFeatureGroup(row.feature),
                correlation: Number(corr),
                abs_correlation: Math.abs(Number(corr)),
                n: row.n !== undefined && row.n !== null ? Number(row.n) : safeNumber(row.sample_size, null)
            };
        })
        .filter(row =>
            row.position &&
            row.feature &&
            !Number.isNaN(row.correlation)
        );
}

function populatePositionSelect(data) {
    const select = document.getElementById("select-position-correlation");
    if (!select) return;

    const positions = [...new Set(data.map(row => row.position))]
        .filter(Boolean)
        .sort();

    select.innerHTML = "";

    positions.forEach(position => {
        const option = document.createElement("option");
        option.value = position;
        option.textContent = position;
        select.appendChild(option);
    });

    select.addEventListener("change", event => {
        renderPositionCorrelationChart(event.target.value);
    });

    if (positions.length > 0) {
        renderPositionCorrelationChart(positions[0]);
    } else {
        showEmptyChart("chart-position-correlation", "Không có dữ liệu correlation theo position.");
    }
}

function renderPositionCorrelationChart(position) {
    const chartId = "chart-position-correlation";

    const data = globalPositionCorrelationData
        .filter(row => row.position === position)
        .sort((a, b) => b.abs_correlation - a.abs_correlation)
        .slice(0, 12)
        .reverse();

    if (data.length === 0) {
        showEmptyChart(chartId, `Không có dữ liệu cho vị trí ${position}.`);
        return;
    }

    const trace = {
        x: data.map(row => row.correlation),
        y: data.map(row => row.feature_display),
        type: "bar",
        orientation: "h",
        marker: {
            color: data.map(row => row.correlation >= 0 ? getFeatureGroupColor(row.feature_group) : "#ef4444")
        },
        text: data.map(row => row.correlation.toFixed(3)),
        textposition: "auto",
        customdata: data.map(row => [row.feature_group, row.n]),
        hovertemplate:
            "<b>%{y}</b><br>" +
            "Pearson: %{x:.3f}<br>" +
            "Nhóm: %{customdata[0]}<br>" +
            "N: %{customdata[1]}<extra></extra>"
    };

    const layout = {
        ...plotLayoutBase,
        title: {
            text: `Top valuation drivers - ${position}`,
            x: 0.02,
            xanchor: "left"
        },
        xaxis: {
            title: "Pearson correlation",
            range: [-1, 1],
            zeroline: true,
            zerolinecolor: "#111827"
        },
        yaxis: {
            automargin: true
        },
        margin: {
            l: 230,
            r: 40,
            t: 70,
            b: 70
        }
    };

    Plotly.newPlot(chartId, [trace], layout, plotConfig);
}

/* =========================================================
   Raw vs Partial Correlation
========================================================= */

function cleanRawVsPartialData(data) {
    if (!Array.isArray(data)) return [];

    return data
        .map(row => {
            const raw =
                row.spearman ??
                row.raw_corr ??
                row.pearson_corr ??
                row.raw_pearson_corr ??
                row.correlation;

            const partial =
                row.partial_spearman ??
                row.partial_corr ??
                row.controlled_corr ??
                row.partial_pearson_corr;

            return {
                feature: row.feature,
                feature_display: formatFeatureName(row.feature),
                raw_corr: Number(raw),
                partial_corr: Number(partial),
                feature_group: translateFeatureGroup(row.feature_group) || getFeatureGroup(row.feature)
            };
        })
        .filter(row =>
            row.feature &&
            !Number.isNaN(row.raw_corr) &&
            !Number.isNaN(row.partial_corr)
        );
}

function renderRawVsPartialChart(data) {
    const chartId = "chart-raw-vs-partial";
    const cleanData = cleanRawVsPartialData(data)
        .sort((a, b) => Math.abs(b.raw_corr) - Math.abs(a.raw_corr))
        .slice(0, 15)
        .reverse();

    if (cleanData.length === 0) {
        showEmptyChart(chartId, "Không có dữ liệu raw vs partial correlation.");
        return;
    }

    const traceRaw = {
        x: cleanData.map(row => row.raw_corr),
        y: cleanData.map(row => row.feature_display),
        type: "bar",
        orientation: "h",
        name: "Raw correlation",
        marker: {
            color: "#2563eb"
        },
        hovertemplate:
            "<b>%{y}</b><br>" +
            "Raw corr: %{x:.3f}<extra></extra>"
    };

    const tracePartial = {
        x: cleanData.map(row => row.partial_corr),
        y: cleanData.map(row => row.feature_display),
        type: "bar",
        orientation: "h",
        name: "Controlled correlation",
        marker: {
            color: "#f97316"
        },
        hovertemplate:
            "<b>%{y}</b><br>" +
            "Controlled corr: %{x:.3f}<extra></extra>"
    };

    const layout = {
        ...plotLayoutBase,
        barmode: "group",
        title: {
            text: "Raw vs Controlled Correlation",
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
        legend: {
            orientation: "h",
            y: -0.2
        },
        margin: {
            l: 240,
            r: 40,
            t: 70,
            b: 90
        }
    };

    Plotly.newPlot(chartId, [traceRaw, tracePartial], layout, plotConfig);
}

/* =========================================================
   Cluster Correlation
========================================================= */

function getClusterNameSafe(clusterLabel, fallbackName) {
    if (fallbackName) return fallbackName;

    const names = {
        0: "Rotation / Limited Minutes Players",
        1: "High Attacking Output Players",
        2: "Defensive Regular Starters"
    };

    return names[clusterLabel] || `Cluster ${clusterLabel}`;
}

function cleanClusterCorrelationData(data) {
    if (!Array.isArray(data)) return [];

    return data
        .map(row => {
            const corr =
                row.pearson ??
                row.pearson_corr ??
                row.correlation ??
                row.correlation_with_market_value_log;

            const clusterLabel = row.cluster_label ?? row.cluster ?? row.group;
            const clusterName = row.cluster_name ?? row.group;

            return {
                cluster_label: clusterLabel,
                cluster_name: getClusterNameSafe(clusterLabel, clusterName),
                feature: row.feature,
                feature_display: formatFeatureName(row.feature),
                feature_group: translateFeatureGroup(row.feature_group) || getFeatureGroup(row.feature),
                correlation: Number(corr),
                abs_correlation: Math.abs(Number(corr)),
                n: row.n !== undefined && row.n !== null ? Number(row.n) : safeNumber(row.sample_size, null)
            };
        })
        .filter(row =>
            row.cluster_label !== null &&
            row.cluster_label !== undefined &&
            row.feature &&
            !Number.isNaN(row.correlation)
        );
}

function populateClusterSelect(data) {
    const select = document.getElementById("select-cluster-correlation");
    if (!select) return;

    const clusterMap = new Map();

    data.forEach(row => {
        clusterMap.set(String(row.cluster_label), row.cluster_name);
    });

    const clusters = [...clusterMap.entries()]
        .sort((a, b) => String(a[1]).localeCompare(String(b[1])));

    select.innerHTML = "";

    clusters.forEach(([clusterLabel, clusterName]) => {
        const option = document.createElement("option");
        option.value = clusterLabel;
        option.textContent = clusterName;
        select.appendChild(option);
    });

    select.addEventListener("change", event => {
        renderClusterCorrelationChart(event.target.value);
    });

    if (clusters.length > 0) {
        renderClusterCorrelationChart(clusters[0][0]);
    } else {
        showEmptyChart("chart-cluster-correlation", "Không có dữ liệu correlation theo cluster.");
    }
}

function renderClusterCorrelationChart(clusterLabel) {
    const chartId = "chart-cluster-correlation";

    const data = globalClusterCorrelationData
        .filter(row => String(row.cluster_label) === String(clusterLabel))
        .sort((a, b) => b.abs_correlation - a.abs_correlation)
        .slice(0, 12)
        .reverse();

    if (data.length === 0) {
        showEmptyChart(chartId, `Không có dữ liệu cho cluster ${clusterLabel}.`);
        return;
    }

    const clusterName = data[0].cluster_name;

    const trace = {
        x: data.map(row => row.correlation),
        y: data.map(row => row.feature_display),
        type: "bar",
        orientation: "h",
        marker: {
            color: data.map(row => row.correlation >= 0 ? getFeatureGroupColor(row.feature_group) : "#ef4444")
        },
        text: data.map(row => row.correlation.toFixed(3)),
        textposition: "auto",
        customdata: data.map(row => [row.feature_group, row.n]),
        hovertemplate:
            "<b>%{y}</b><br>" +
            "Pearson: %{x:.3f}<br>" +
            "Nhóm: %{customdata[0]}<br>" +
            "N: %{customdata[1]}<extra></extra>"
    };

    const layout = {
        ...plotLayoutBase,
        title: {
            text: `Top valuation drivers - ${clusterName}`,
            x: 0.02,
            xanchor: "left"
        },
        xaxis: {
            title: "Pearson correlation",
            range: [-1, 1],
            zeroline: true,
            zerolinecolor: "#111827"
        },
        yaxis: {
            automargin: true
        },
        margin: {
            l: 230,
            r: 40,
            t: 70,
            b: 70
        }
    };

    Plotly.newPlot(chartId, [trace], layout, plotConfig);
}

/* =========================================================
   Correlation Table
========================================================= */

function renderCorrelationTable(correlationData) {
    if ($.fn.DataTable.isDataTable("#table-corr")) {
        $("#table-corr").DataTable().destroy();
    }

    const sortedData = [...correlationData]
        .sort((a, b) => b.abs_correlation - a.abs_correlation);

    const tbody = document.querySelector("#table-corr tbody");
    if (!tbody) return;

    tbody.innerHTML = "";

    sortedData.forEach((row, index) => {
        const strength = getCorrelationStrength(row.correlation);
        const interpretation = getInterpretation(row);
        const groupColor = getFeatureGroupColor(row.feature_group);

        const spearmanText = row.spearman_corr !== null && row.spearman_corr !== undefined
            ? row.spearman_corr.toFixed(3)
            : "-";

        tbody.innerHTML += `
            <tr>
                <td>${index + 1}</td>
                <td>${row.feature_display}</td>
                <td>
                    <span class="feature-group-badge" style="background:${groupColor}20; color:${groupColor};">
                        ${row.feature_group}
                    </span>
                </td>
                <td class="${row.correlation >= 0 ? "corr-positive" : "corr-negative"}">
                    ${row.correlation.toFixed(3)}
                </td>
                <td>${spearmanText}</td>
                <td>${strength}</td>
                <td>${interpretation}</td>
            </tr>
        `;
    });

    $("#table-corr").DataTable({
        pageLength: 10,
        order: [[3, "desc"]],
        responsive: true
    });
}

/* =========================================================
   Main loader
========================================================= */

async function loadCorrelationPage() {
    try {
        const [
            rawCorrelationData,
            groupData,
            positionData,
            rawVsPartialData,
            clusterData
        ] = await Promise.all([
            fetchJSON("/api/analytics/market-value-correlation"),
            fetchJSON("/api/analytics/feature-groups"),
            fetchJSON("/api/analytics/top-features-by-position").catch(() => []),
            fetchJSON("/api/analytics/raw-vs-partial-correlation").catch(() => []),
            fetchJSON("/api/analytics/top-features-by-cluster").catch(() => [])
        ]);

        const correlationData = cleanCorrelationData(rawCorrelationData);

        globalPositionCorrelationData = cleanPositionCorrelationData(positionData);
        globalClusterCorrelationData = cleanClusterCorrelationData(clusterData);

        loadSummaryCards(correlationData, groupData);
        renderMarketValueDriverChart(correlationData);
        renderFeatureGroupChart(groupData);
        renderDriverCategoryBreakdown(correlationData);
        renderStrengthDistributionChart(correlationData);
        renderCorrelationTable(correlationData);

        populatePositionSelect(globalPositionCorrelationData);
        renderRawVsPartialChart(rawVsPartialData);
        populateClusterSelect(globalClusterCorrelationData);

    } catch (error) {
        console.error("Không thể tải dữ liệu trang correlation:", error);

        showEmptyChart("chart-market-value-drivers", "Không thể tải dữ liệu correlation.");
        showEmptyChart("chart-group-corr", "Không thể tải dữ liệu feature groups.");
        showEmptyChart("chart-driver-category-breakdown", "Không thể tải dữ liệu top drivers.");
        showEmptyChart("chart-strength-distribution", "Không thể tải dữ liệu strength distribution.");
        showEmptyChart("chart-position-correlation", "Không thể tải dữ liệu position correlation.");
        showEmptyChart("chart-raw-vs-partial", "Không thể tải dữ liệu raw vs partial correlation.");
        showEmptyChart("chart-cluster-correlation", "Không thể tải dữ liệu cluster correlation.");
    }
}

document.addEventListener("DOMContentLoaded", loadCorrelationPage);
