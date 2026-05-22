/**
 * position.js
 * Logic for the Position Analysis page.
 */

let positionFeaturesData = [];
let positionTableInstance = null;

document.addEventListener('DOMContentLoaded', () => {
    loadPositionData();
});

async function loadPositionData() {
    try {
        const [summaryData, featuresData] = await Promise.all([
            fetchJSON('/api/analytics/position-summary'),
            fetchJSON('/api/analytics/top-features-by-position')
        ]);

        const summaryRows = Array.isArray(summaryData) ? summaryData : [];
        positionFeaturesData = Array.isArray(featuresData) ? featuresData : [];

        renderMetricsChart(summaryRows);
        renderSummaryTable(summaryRows);
        populatePositionSelect(summaryRows, positionFeaturesData);
    } catch (error) {
        console.error('Failed to load position data:', error);
        showEmptyState('chart-pos-metrics', 'Không tải được dữ liệu tổng quan theo vị trí.');
        showEmptyState('chart-pos-features', 'Không tải được dữ liệu yếu tố định giá.');
        showTableEmptyState('Không tải được dữ liệu thống kê.');
    }
}

function renderMetricsChart(data) {
    clearChartState('chart-pos-metrics');

    if (!data.length) {
        showEmptyState('chart-pos-metrics', 'Chưa có dữ liệu tổng quan theo vị trí.');
        return;
    }

    const positions = data.map(row => safeText(row.position));
    const attackVals = data.map(getGoalContributionPer90);
    const defenseVals = data.map(row => toNumber(row.avg_defensive_contribution));

    const attackTrace = {
        x: positions,
        y: attackVals,
        name: 'G+A/90 TB',
        type: 'bar',
        marker: { color: PL_COLORS.blue }
    };

    const defenseTrace = {
        x: positions,
        y: defenseVals,
        name: 'Đóng góp phòng ngự TB',
        type: 'scatter',
        mode: 'lines+markers',
        yaxis: 'y2',
        line: { color: PL_COLORS.red, width: 3, shape: 'spline' },
        marker: { size: 8 }
    };

    const layout = {
        ...plotLayoutBase,
        title: false,
        xaxis: {
            ...plotLayoutBase.xaxis,
            title: 'Vị trí'
        },
        yaxis: {
            ...plotLayoutBase.yaxis,
            title: 'G+A/90',
            titlefont: { color: PL_COLORS.blue },
            tickfont: { color: PL_COLORS.blue }
        },
        yaxis2: {
            title: 'Đóng góp phòng ngự',
            titlefont: { color: PL_COLORS.red },
            tickfont: { color: PL_COLORS.red },
            overlaying: 'y',
            side: 'right',
            gridcolor: 'rgba(0,0,0,0)'
        },
        legend: {
            orientation: 'h',
            yanchor: 'bottom',
            y: 1.05,
            xanchor: 'center',
            x: 0.5
        },
        margin: { t: 40, r: 70, b: 60, l: 60 }
    };

    Plotly.newPlot('chart-pos-metrics', [attackTrace, defenseTrace], layout, plotConfig);
}

function populatePositionSelect(summaryData, featuresData) {
    const select = document.getElementById('select-pos-chart');
    if (!select) return;

    select.innerHTML = '';

    const positions = uniqueValues([
        ...summaryData.map(row => row.position),
        ...featuresData.map(getFeaturePosition)
    ]);

    if (!positions.length) {
        select.disabled = true;
        select.innerHTML = '<option>Không có vị trí</option>';
        showEmptyState('chart-pos-features', 'Chưa có dữ liệu yếu tố định giá theo vị trí.');
        return;
    }

    select.disabled = false;
    positions.forEach(position => {
        const option = document.createElement('option');
        option.value = position;
        option.textContent = position;
        select.appendChild(option);
    });

    select.addEventListener('change', event => {
        renderTopFeaturesChart(event.target.value);
    });

    renderTopFeaturesChart(positions[0]);
}

function renderTopFeaturesChart(position) {
    clearChartState('chart-pos-features');

    if (!positionFeaturesData.length) {
        showEmptyState('chart-pos-features', 'Chưa có dữ liệu yếu tố định giá theo vị trí.');
        return;
    }

    const posData = positionFeaturesData
        .filter(row => getFeaturePosition(row) === position)
        .map(normalizeFeatureRow)
        .filter(row => row.feature && Number.isFinite(row.correlation))
        .sort((a, b) => Math.abs(b.correlation) - Math.abs(a.correlation))
        .slice(0, 8)
        .reverse();

    if (!posData.length) {
        showEmptyState('chart-pos-features', `Không có dữ liệu tương quan cho vị trí ${position}.`);
        return;
    }

    const correlations = posData.map(row => row.correlation);
    const colors = correlations.map(value => value >= 0 ? PL_COLORS.green : PL_COLORS.purple);

    const trace = {
        x: correlations,
        y: posData.map(row => `${formatFeatureNameStr(row.feature)} (${formatFeatureGroup(row.featureGroup)})`),
        type: 'bar',
        orientation: 'h',
        marker: {
            color: colors,
            opacity: 0.85
        },
        text: correlations.map(value => formatNumber(value, 3)),
        textposition: 'auto',
        customdata: posData.map(row => row.sampleSize),
        hovertemplate:
            '<b>%{y}</b><br>' +
            'Tương quan: %{x:.3f}<br>' +
            'Cỡ mẫu: %{customdata}<extra></extra>'
    };

    const layout = {
        ...plotLayoutBase,
        xaxis: {
            ...plotLayoutBase.xaxis,
            title: 'Tương quan với giá trị thị trường',
            range: [-1, 1]
        },
        yaxis: {
            ...plotLayoutBase.yaxis,
            automargin: true
        },
        margin: { t: 10, r: 20, b: 50, l: 170 }
    };

    Plotly.newPlot('chart-pos-features', [trace], layout, plotConfig);
}

function renderSummaryTable(data) {
    if (positionTableInstance) {
        positionTableInstance.destroy();
        positionTableInstance = null;
    }

    if (!data.length) {
        showTableEmptyState('Chưa có dữ liệu thống kê tổng quan theo vị trí.');
        return;
    }

    const tbody = document.querySelector('#table-position tbody');
    tbody.innerHTML = '';

    data.forEach(item => {
        const tr = document.createElement('tr');

        tr.innerHTML = `
            <td class="fw-bold">${safeText(item.position)}</td>
            <td>${formatNumber(item.player_season_count, 0)}</td>
            <td>${formatNumber(item.unique_players, 0)}</td>
            <td>${formatNumber(item.avg_age, 1)}</td>
            <td class="text-primary fw-bold" data-order="${toNumber(item.median_market_value_eur)}">${formatCompactEuro(item.median_market_value_eur)}</td>
            <td>${formatNumber(item.avg_market_value_log, 2)}</td>
            <td>${formatNumber(getGoalContributionPer90(item), 2)}</td>
            <td>${formatNumber(item.avg_defensive_contribution, 2)}</td>
        `;
        tbody.appendChild(tr);
    });

    positionTableInstance = $('#table-position').DataTable({
        paging: false,
        searching: false,
        info: false,
        order: [[4, 'desc']],
        language: {
            emptyTable: 'Không có dữ liệu'
        }
    });
}

function normalizeFeatureRow(row) {
    return {
        position: getFeaturePosition(row),
        feature: row.feature,
        featureGroup: row.feature_group || mapFeatureGroup(row.feature),
        correlation: getCorrelation(row),
        sampleSize: row.sample_size || row.n || 'N/A'
    };
}

function getFeaturePosition(row) {
    return safeText(row.position || row.group, '');
}

function getCorrelation(row) {
    const value = row.pearson_corr
        ?? row.correlation
        ?? row.correlation_with_market_value_log
        ?? row.pearson;

    const numberValue = Number(value);
    return Number.isFinite(numberValue) ? numberValue : NaN;
}

function getGoalContributionPer90(row) {
    if (row.avg_goal_contribution_per90 !== undefined && row.avg_goal_contribution_per90 !== null) {
        return toNumber(row.avg_goal_contribution_per90);
    }

    if (row.avg_per90_g_plus_a !== undefined && row.avg_per90_g_plus_a !== null) {
        return toNumber(row.avg_per90_g_plus_a);
    }

    return toNumber(row.avg_per90_gls) + toNumber(row.avg_per90_ast);
}

function mapFeatureGroup(feature) {
    const name = String(feature || '').toLowerCase();

    if (name.includes('gls') || name.includes('ast') || name.includes('g_plus_a') || name.includes('goal')) {
        return 'attacking';
    }
    if (name.includes('sh') || name.includes('sot') || name.includes('shot')) {
        return 'shooting';
    }
    if (name.includes('defensive') || name.includes('tkl') || name.includes('int')) {
        return 'defensive';
    }
    if (name.includes('playing_time') || name.includes('minutes') || name.includes('starts') || name.includes('90s')) {
        return 'playing_time';
    }
    if (name.includes('team_success')) {
        return 'team_context';
    }

    return 'other';
}

function formatFeatureGroup(group) {
    const labels = {
        attacking: 'tấn công',
        shooting: 'dứt điểm',
        defensive: 'phòng ngự',
        playing_time: 'thời lượng',
        team_context: 'bối cảnh đội',
        other: 'khác'
    };

    return labels[group] || group || 'khác';
}

function formatFeatureNameStr(name) {
    const labels = {
        standard_sot: 'Sút trúng đích',
        standard_sh: 'Số cú sút',
        team_success_ppm: 'Điểm/trận của đội',
        performance_tklw: 'Tắc bóng thắng',
        defensive_contribution: 'Đóng góp phòng ngự',
        playing_time_min: 'Số phút thi đấu',
        playing_time_90s: 'Số 90 phút',
        playing_time_mp: 'Số trận',
        playing_time_starts: 'Đá chính',
        playing_time_min_pct: 'Tỷ lệ phút thi đấu'
    };

    if (labels[name]) return labels[name];

    return String(name || '')
        .split('_')
        .filter(Boolean)
        .map(word => word.charAt(0).toUpperCase() + word.slice(1))
        .join(' ');
}

function showEmptyState(elementId, message) {
    const element = document.getElementById(elementId);
    if (!element) return;

    if (window.Plotly) {
        Plotly.purge(elementId);
    }

    element.innerHTML = `
        <div class="alert alert-info mt-3 mb-0">
            ${message}
        </div>
    `;
}

function clearChartState(elementId) {
    const element = document.getElementById(elementId);
    if (!element) return;

    if (window.Plotly) {
        Plotly.purge(elementId);
    }

    element.innerHTML = '';
}

function showTableEmptyState(message) {
    const tbody = document.querySelector('#table-position tbody');
    if (!tbody) return;

    tbody.innerHTML = `
        <tr>
            <td colspan="8" class="text-center text-muted py-4">${message}</td>
        </tr>
    `;
}

function uniqueValues(values) {
    return [...new Set(values.map(value => safeText(value, '')).filter(Boolean))];
}

function safeText(value, fallback = 'N/A') {
    return value !== null && value !== undefined && value !== '' ? String(value) : fallback;
}

function toNumber(value) {
    const numberValue = Number(value);
    return Number.isFinite(numberValue) ? numberValue : 0;
}
