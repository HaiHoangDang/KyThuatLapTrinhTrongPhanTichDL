/**
 * overview.js
 * Logic for the Executive Overview page
 */

document.addEventListener('DOMContentLoaded', () => {
    loadOverviewData();
});

async function loadOverviewData() {
    try {
        // Load data in parallel
        const [kpiData, mvByPosition, mvByCluster] = await Promise.all([
            fetchJSON('/api/dw/overview-kpis'),
            fetchJSON('/api/dw/market-value-by-position'),
            fetchJSON('/api/dw/market-value-by-cluster')
        ]);
        
        // Update KPIs
        if (kpiData) {
            document.getElementById('kpi-total-records').textContent = formatNumber(kpiData.total_player_seasons, 0);
            document.getElementById('kpi-unique-players').textContent = formatNumber(kpiData.unique_players, 0);
            document.getElementById('kpi-avg-mv').textContent = formatCompactEuro(kpiData.avg_market_value_eur);
            document.getElementById('kpi-median-mv').textContent = formatCompactEuro(kpiData.median_market_value_eur);
        }
        
        // Render charts
        renderPositionChart(mvByPosition);
        renderClusterChart(mvByCluster);
        
    } catch (error) {
        console.error("Failed to load overview data:", error);
    }
}

function renderPositionChart(data) {
    if (!data || data.length === 0) return;
    
    // Sort by Average Market Value descending
    data.sort((a, b) => b.avg_market_value_eur - a.avg_market_value_eur);
    
    const positions = data.map(d => d.position);
    const avgValues = data.map(d => d.avg_market_value_eur);
    const medValues = data.map(d => d.median_market_value_eur);
    
    const trace1 = {
        x: positions,
        y: avgValues,
        name: 'Average',
        type: 'bar',
        marker: { color: PL_COLORS.blue }
    };
    
    const trace2 = {
        x: positions,
        y: medValues,
        name: 'Median',
        type: 'bar',
        marker: { color: PL_COLORS.purple }
    };
    
    const layout = {
        ...plotLayoutBase,
        barmode: 'group',
        yaxis: {
            ...plotLayoutBase.yaxis,
            title: 'Market Value (€)',
            tickprefix: '€',
        },
        margin: { t: 20, r: 20, b: 60, l: 60 }
    };
    
    Plotly.newPlot('chart-mv-position', [trace1, trace2], layout, plotConfig);
}

function renderClusterChart(data) {
    if (!data || data.length === 0) return;
    
    // Map cluster labels to names
    const mappedData = data.filter(d => d.cluster_label !== null).map(d => ({
        ...d,
        cluster_name: getClusterName(d.cluster_label)
    }));
    
    // Sort by Average Market Value descending
    mappedData.sort((a, b) => b.avg_market_value_eur - a.avg_market_value_eur);
    
    const clusters = mappedData.map(d => d.cluster_name);
    const avgValues = mappedData.map(d => d.avg_market_value_eur);
    const medValues = mappedData.map(d => d.median_market_value_eur);
    
    const trace1 = {
        x: clusters,
        y: avgValues,
        name: 'Average',
        type: 'bar',
        marker: { color: PL_COLORS.green }
    };
    
    const trace2 = {
        x: clusters,
        y: medValues,
        name: 'Median',
        type: 'bar',
        marker: { color: PL_COLORS.gold }
    };
    
    const layout = {
        ...plotLayoutBase,
        barmode: 'group',
        yaxis: {
            ...plotLayoutBase.yaxis,
            title: 'Market Value (€)',
            tickprefix: '€',
        },
        margin: { t: 20, r: 20, b: 60, l: 60 }
    };
    
    Plotly.newPlot('chart-mv-cluster', [trace1, trace2], layout, plotConfig);
}
