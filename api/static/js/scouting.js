/**
 * scouting.js
 * Logic for the Scouting Insight page.
 */

let scoutingUnderData = [];
let scoutingOverData = [];

document.addEventListener('DOMContentLoaded', () => {
    loadScoutingData();

    const seasonFilter = document.getElementById('scouting-season-filter');
    if (seasonFilter) {
        seasonFilter.addEventListener('change', renderFilteredScoutingData);
    }
});

async function loadScoutingData() {
    try {
        const [underData, overData] = await Promise.all([
            fetchJSON('/api/dw/scouting/undervalued'),
            fetchJSON('/api/dw/scouting/overvalued')
        ]);

        scoutingUnderData = Array.isArray(underData) ? underData : [];
        scoutingOverData = Array.isArray(overData) ? overData : [];

        renderFilteredScoutingData();
    } catch (error) {
        console.error('Failed to load scouting data:', error);
    }
}

function renderFilteredScoutingData() {
    const season = document.getElementById('scouting-season-filter')?.value;
    const underData = filterBySeason(scoutingUnderData, season);
    const overData = filterBySeason(scoutingOverData, season);

    renderGapChart(underData, overData);
    renderTable('table-undervalued', underData, true);
    renderTable('table-overvalued', overData, false);
}

function filterBySeason(data, season) {
    if (!season) return data;

    const normalizedSeason = normalizeSeason(season);
    return data.filter(item => normalizeSeason(item.season) === normalizedSeason);
}

function normalizeSeason(season) {
    const normalized = String(season || '')
        .replace(/\s+/g, '')
        .replace(/[–—/]/g, '-');

    const shortSeasonMatch = normalized.match(/^(\d{4})-(\d{2})$/);
    if (shortSeasonMatch) {
        return `${shortSeasonMatch[1]}-20${shortSeasonMatch[2]}`;
    }

    return normalized;
}

function renderGapChart(underData, overData) {
    if (!underData.length && !overData.length) {
        Plotly.purge('chart-valuation-gap');
        document.getElementById('chart-valuation-gap').innerHTML =
            '<div class="alert alert-info mt-3 mb-0">Không có dữ liệu chênh lệch định giá cho mùa đã chọn.</div>';
        return;
    }

    const topUnder = underData.slice(0, 10).reverse();
    const topOver = overData.slice(0, 10).reverse();
    const combinedData = [...topUnder, ...topOver].sort(
        (a, b) => a.market_value_gap - b.market_value_gap
    );

    const names = combinedData.map(item => `${item.player} (${item.season})`);
    const gaps = combinedData.map(item => item.market_value_gap);
    const colors = gaps.map(gap => gap < 0 ? PL_COLORS.green : PL_COLORS.red);

    const trace = {
        type: 'bar',
        x: gaps,
        y: names,
        orientation: 'h',
        marker: {
            color: colors,
            line: { width: 1, color: 'white' }
        },
        text: gaps.map(gap => formatCompactEuro(Math.abs(gap))),
        textposition: 'auto',
        hoverinfo: 'none'
    };

    const layout = {
        ...plotLayoutBase,
        title: false,
        xaxis: {
            ...plotLayoutBase.xaxis,
            title: 'Chênh lệch giá trị thị trường (€)',
            zeroline: true,
            zerolinewidth: 2,
            zerolinecolor: '#cbd5e1'
        },
        yaxis: {
            ...plotLayoutBase.yaxis,
            automargin: true
        },
        margin: { t: 20, r: 20, b: 50, l: 150 },
        shapes: [
            {
                type: 'line',
                x0: 0,
                y0: 0,
                x1: 0,
                y1: 1,
                yref: 'paper',
                line: {
                    color: '#94a3b8',
                    width: 2,
                    dash: 'dot'
                }
            }
        ],
        annotations: [
            {
                x: -0.1,
                y: 1.05,
                xref: 'paper',
                yref: 'paper',
                text: '← Định giá thấp',
                showarrow: false,
                font: { color: PL_COLORS.green, weight: 'bold' }
            },
            {
                x: 1.1,
                y: 1.05,
                xref: 'paper',
                yref: 'paper',
                text: 'Định giá cao →',
                showarrow: false,
                font: { color: PL_COLORS.red, weight: 'bold' }
            }
        ]
    };

    Plotly.newPlot('chart-valuation-gap', [trace], layout, plotConfig);
}

function renderTable(tableId, data, isUndervalued) {
    if ($.fn.DataTable.isDataTable(`#${tableId}`)) {
        $(`#${tableId}`).DataTable().destroy();
    }

    const tbody = document.querySelector(`#${tableId} tbody`);
    tbody.innerHTML = '';

    const gapColorClass = isUndervalued ? 'text-success' : 'text-danger';
    const sortOrder = isUndervalued ? 'asc' : 'desc';

    data.forEach(item => {
        const tr = document.createElement('tr');

        tr.innerHTML = `
            <td class="fw-bold">${safeValue(item.player)}</td>
            <td>${safeValue(item.team)}</td>
            <td>${safeValue(item.season)}</td>
            <td>${safeValue(item.position)}</td>
            <td>${safeValue(item.age)}</td>
            <td>${getClusterBadge(item.cluster_label)}</td>
            <td>${formatCompactEuro(item.actual_market_value)}</td>
            <td>${formatCompactEuro(item.expected_market_value)}</td>
            <td class="fw-bold ${gapColorClass}">${formatEuro(item.market_value_gap)}</td>
            <td>${formatNumber(item.goal_contribution_per90, 2)}</td>
            <td>${formatNumber(item.defensive_contribution, 2)}</td>
        `;

        tr.cells[6].setAttribute('data-order', item.actual_market_value || 0);
        tr.cells[7].setAttribute('data-order', item.expected_market_value || 0);
        tr.cells[8].setAttribute('data-order', item.market_value_gap || 0);

        tbody.appendChild(tr);
    });

    $(`#${tableId}`).DataTable({
        pageLength: 10,
        lengthMenu: [5, 10, 25],
        order: [[8, sortOrder]],
        language: {
            search: '_INPUT_',
            searchPlaceholder: 'Tìm cầu thủ...',
            emptyTable: 'Không có dữ liệu'
        }
    });
}
