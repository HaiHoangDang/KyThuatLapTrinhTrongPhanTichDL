/**
 * data_quality.js
 * Logic for the Data Quality page
 */

document.addEventListener('DOMContentLoaded', () => {
    loadDQData();
});

async function loadDQData() {
    try {
        // Fetch raw player data (limit enough to sample, though the API might just return all or limited)
        // If the backend has a specific endpoint for counts, we'd use it, but since we only have players endpoint:
        // Note: the prompt says "Use endpoint: /api/dw/players?limit=500" for this page to show reliability.
        // We will calculate KPIs based on this sample as requested.
        
        const data = await fetchJSON('/api/dw/players?limit=500');
        
        if (data && data.length > 0) {
            calculateAndRenderKPIs(data);
        }
        
    } catch (error) {
        console.error("Failed to load data quality info:", error);
    }
}

function calculateAndRenderKPIs(data) {
    const total = data.length;
    let hasMv = 0;
    let hasCluster = 0;
    let missingCluster = 0;
    
    data.forEach(d => {
        if (d.market_value_eur !== null && d.market_value_eur !== undefined) {
            hasMv++;
        }
        if (d.cluster_label !== null && d.cluster_label !== undefined) {
            hasCluster++;
        } else {
            missingCluster++;
        }
    });
    
    // Update DOM
    document.getElementById('dq-total').textContent = formatNumber(total, 0);
    document.getElementById('dq-mv').textContent = formatNumber(hasMv, 0);
    document.getElementById('dq-cluster').textContent = formatNumber(hasCluster, 0);
    document.getElementById('dq-missing-cluster').textContent = formatNumber(missingCluster, 0);
    
    // Render donut chart
    renderDonutChart(hasCluster, missingCluster);
}

function renderDonutChart(hasCluster, missingCluster) {
    const data = [{
        values: [hasCluster, missingCluster],
        labels: ['With Cluster', 'Missing Cluster'],
        type: 'pie',
        hole: .6,
        marker: {
            colors: [PL_COLORS.green, PL_COLORS.gray]
        },
        textinfo: 'label+percent',
        hoverinfo: 'label+value'
    }];
    
    const layout = {
        ...plotLayoutBase,
        showlegend: false,
        margin: { t: 20, r: 20, b: 20, l: 20 },
        annotations: [
            {
                font: { size: 20, weight: 'bold' },
                showarrow: false,
                text: 'Clusters'
            }
        ]
    };
    
    Plotly.newPlot('chart-completeness', data, layout, plotConfig);
}
