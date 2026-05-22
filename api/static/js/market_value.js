/**
 * market_value.js
 * Logic for the Market Value Analysis page
 */

document.addEventListener('DOMContentLoaded', () => {
    // Initialize filters
    populateFilters().then(() => {
        // Load initial data
        loadData();
    });
    
    // Bind apply button
    document.getElementById('btn-apply-filter').addEventListener('click', loadData);
});

async function loadData() {
    try {
        // Show loading state (optional, could add spinners)
        
        const query = buildFilterQuery(500); // Limit to 500 for better chart performance
        const url = `/api/dw/players${query}`;
        
        const data = await fetchJSON(url);
        
        if (!data || data.length === 0) {
            console.warn("No data returned for given filters");
            // clear charts or show message
            return;
        }
        
        // Render charts with the fetched data
        renderScatter(data);
        renderTopPlayers(data);
        renderBubble(data);
        renderDistribution(data);
        
    } catch (error) {
        console.error("Failed to load market value data:", error);
    }
}

function renderScatter(data) {
    // Filter out rows without necessary metrics
    const validData = data.filter(d => 
        d.goal_contribution_per90 !== null && 
        d.market_value_log !== null &&
        d.age !== null
    );
    
    const trace = {
        x: validData.map(d => d.goal_contribution_per90),
        y: validData.map(d => d.market_value_log),
        mode: 'markers',
        type: 'scatter',
        marker: {
            size: 8,
            color: validData.map(d => d.age),
            colorscale: 'Viridis',
            showscale: true,
            colorbar: { title: 'Age' },
            opacity: 0.7,
            line: { width: 1, color: 'white' }
        },
        text: validData.map(d => 
            `<b>${d.player}</b><br>` +
            `Team: ${d.team}<br>` +
            `Position: ${d.position}<br>` +
            `Cluster: ${getClusterName(d.cluster_label)}<br>` +
            `Value: ${formatEuro(d.market_value_eur)}`
        ),
        hoverinfo: 'text'
    };
    
    const layout = {
        ...plotLayoutBase,
        xaxis: {
            ...plotLayoutBase.xaxis,
            title: 'Goal Contribution per 90 (G+A/90)'
        },
        yaxis: {
            ...plotLayoutBase.yaxis,
            title: 'Log Market Value'
        },
        margin: { t: 20, r: 20, b: 50, l: 60 }
    };
    
    Plotly.newPlot('chart-scatter', [trace], layout, plotConfig);
}

function renderTopPlayers(data) {
    // Sort by market value descending and take top 15
    const sortedData = [...data]
        .filter(d => d.market_value_eur !== null)
        .sort((a, b) => b.market_value_eur - a.market_value_eur)
        .slice(0, 15)
        .reverse(); // Reverse for horizontal bar chart (bottom to top)
        
    const trace = {
        x: sortedData.map(d => d.market_value_eur),
        y: sortedData.map(d => `${d.player} (${d.season})  `),
        type: 'bar',
        orientation: 'h',
        marker: {
            color: PL_COLORS.blue,
            opacity: 0.8
        },
        text: sortedData.map(d => formatCompactEuro(d.market_value_eur)),
        textposition: 'auto',
        hoverinfo: 'none'
    };
    
    const layout = {
        ...plotLayoutBase,
        xaxis: {
            ...plotLayoutBase.xaxis,
            title: 'Market Value (€)'
        },
        yaxis: {
            ...plotLayoutBase.yaxis,
            tickangle: 0,
            automargin: true
        },
        margin: { t: 20, r: 20, b: 50, l: 150 }
    };
    
    Plotly.newPlot('chart-top-players', [trace], layout, plotConfig);
}

function renderBubble(data) {
    // Filter data
    const validData = data.filter(d => 
        d.age !== null && 
        d.market_value_log !== null && 
        d.goal_contribution_per90 !== null &&
        d.market_value_eur !== null
    );
    
    const trace = {
        x: validData.map(d => d.age),
        y: validData.map(d => d.market_value_log),
        mode: 'markers',
        marker: {
            // Scale bubble size based on G+A/90 (ensure min size)
            size: validData.map(d => Math.max(d.goal_contribution_per90 * 20, 5)),
            color: validData.map(d => d.market_value_eur),
            colorscale: 'Portland',
            showscale: true,
            colorbar: { 
                title: 'Market Value (€)',
                tickformat: 's'
            },
            opacity: 0.6,
            line: { width: 1, color: 'white' }
        },
        text: validData.map(d => 
            `<b>${d.player}</b><br>` +
            `Age: ${d.age}<br>` +
            `G+A/90: ${formatNumber(d.goal_contribution_per90, 2)}<br>` +
            `Value: ${formatEuro(d.market_value_eur)}`
        ),
        hoverinfo: 'text'
    };
    
    const layout = {
        ...plotLayoutBase,
        xaxis: {
            ...plotLayoutBase.xaxis,
            title: 'Age'
        },
        yaxis: {
            ...plotLayoutBase.yaxis,
            title: 'Log Market Value'
        },
        margin: { t: 20, r: 20, b: 50, l: 60 }
    };
    
    Plotly.newPlot('chart-bubble', [trace], layout, plotConfig);
}

function renderDistribution(data) {
    const validValues = data
        .filter(d => d.market_value_log !== null)
        .map(d => d.market_value_log);
        
    const trace = {
        x: validValues,
        type: 'histogram',
        marker: {
            color: PL_COLORS.purple,
            opacity: 0.7,
            line: { width: 1, color: 'white' }
        },
        nbinsx: 30
    };
    
    const layout = {
        ...plotLayoutBase,
        xaxis: {
            ...plotLayoutBase.xaxis,
            title: 'Log Market Value'
        },
        yaxis: {
            ...plotLayoutBase.yaxis,
            title: 'Count'
        },
        margin: { t: 20, r: 20, b: 50, l: 50 }
    };
    
    Plotly.newPlot('chart-dist', [trace], layout, plotConfig);
}
