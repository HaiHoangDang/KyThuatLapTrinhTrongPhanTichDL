/**
 * common.js
 * Shared utility functions for the PL Analytics Dashboard
 */

// Global color palette matching CSS variables for Plotly charts
const PL_COLORS = {
    blue: '#3b82f6',
    green: '#10b981',
    purple: '#8b5cf6',
    gold: '#fbbf24',
    red: '#ef4444',
    navy: '#0a1128',
    slate: '#64748b',
    gray: '#e2e8f0'
};

const CLUSTER_COLORS = {
    0: PL_COLORS.blue,    // Rotation Players
    1: PL_COLORS.green,   // Elite Attackers
    2: PL_COLORS.purple,  // Defensive Players
    3: PL_COLORS.red,     // Outliers
    4: PL_COLORS.gold     // Creative Attackers
};

/**
 * Fetch JSON data from the API
 * @param {string} url - The API endpoint URL
 * @returns {Promise<any>} - The JSON response
 */
async function fetchJSON(url) {
    try {
        const response = await fetch(url);
        if (!response.ok) {
            const body = await response.text();
            console.error(`API Error - URL: ${url}, Status: ${response.status}, Body: ${body}`);
            throw new Error(`API Error (${response.status}): Failed to fetch data`);
        }
        return await response.json();
    } catch (error) {
        console.error("fetchJSON error:", error);
        throw error;
    }
}

/**
 * Format a number as a Euro currency string (e.g. €50,000,000)
 * @param {number} value - The value to format
 * @returns {string} - Formatted currency string
 */
function formatEuro(value) {
    if (value === null || value === undefined || isNaN(value)) return "N/A";
    return new Intl.NumberFormat('en-IE', {
        style: 'currency',
        currency: 'EUR',
        maximumFractionDigits: 0
    }).format(value);
}

/**
 * Format a number as a compact Euro currency string (e.g. €50M, €500K)
 * @param {number} value - The value to format
 * @returns {string} - Compact formatted currency string
 */
function formatCompactEuro(value) {
    if (value === null || value === undefined || isNaN(value)) return "N/A";
    return new Intl.NumberFormat('en-IE', {
        style: 'currency',
        currency: 'EUR',
        notation: 'compact',
        maximumFractionDigits: 1
    }).format(value);
}

/**
 * Format a number with specific fraction digits
 * @param {number} value - The value to format
 * @param {number} digits - Number of fraction digits (default: 2)
 * @returns {string} - Formatted number string
 */
function formatNumber(value, digits = 2) {
    if (value === null || value === undefined || isNaN(value)) return "N/A";
    return Number(value).toLocaleString('en-US', {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits
    });
}

/**
 * Return a safe value or fallback if null/undefined
 * @param {any} value - The value to check
 * @param {any} fallback - The fallback value (default: 'N/A')
 * @returns {any} - The safe value
 */
function safeValue(value, fallback = 'N/A') {
    return (value !== null && value !== undefined && value !== '') ? value : fallback;
}

/**
 * Common layout configuration for Plotly charts
 */
const plotLayoutBase = {
    font: {
        family: "'Inter', sans-serif",
        color: '#2d3748'
    },
    paper_bgcolor: 'rgba(0,0,0,0)',
    plot_bgcolor: 'rgba(0,0,0,0)',
    margin: { t: 40, r: 20, b: 60, l: 60 },
    hovermode: 'closest',
    colorway: [PL_COLORS.blue, PL_COLORS.green, PL_COLORS.purple, PL_COLORS.gold, PL_COLORS.red],
    xaxis: {
        gridcolor: '#e2e8f0',
        zerolinecolor: '#cbd5e1'
    },
    yaxis: {
        gridcolor: '#e2e8f0',
        zerolinecolor: '#cbd5e1'
    },
    legend: {
        orientation: 'h',
        yanchor: 'bottom',
        y: 1.02,
        xanchor: 'right',
        x: 1
    }
};

/**
 * Common configuration options for Plotly charts
 */
const plotConfig = {
    responsive: true,
    displayModeBar: false
};

/**
 * Populate standard filter dropdowns (Season, Team, Position, Cluster)
 */
async function populateFilters() {
    try {
        const [seasons, teams, positions, clusters] = await Promise.all([
            fetchJSON('/api/dw/seasons'),
            fetchJSON('/api/dw/teams'),
            fetchJSON('/api/dw/positions'),
            fetchJSON('/api/dw/clusters')
        ]);
        
        populateSelect('filter-season', seasons, 'season', 'season_id');
        const seasonSelect = document.getElementById('filter-season');
        if (seasonSelect && !seasonSelect.querySelector('option[value=""]') && seasonSelect.options.length > 0) {
            seasonSelect.value = seasonSelect.options[seasonSelect.options.length - 1].value;
        }

        populateSelect('filter-team', teams, 'team');
        populateSelect('filter-position', positions, 'position');
        
        // Special handling for clusters to format names
        const clusterSelect = document.getElementById('filter-cluster');
        if (clusterSelect && clusters) {
            clusters.forEach(c => {
                if (c.cluster_label !== null) {
                    const option = document.createElement('option');
                    option.value = c.cluster_label;
                    option.textContent = getClusterName(c.cluster_label);
                    clusterSelect.appendChild(option);
                }
            });
        }
    } catch (error) {
        console.error("Error populating filters:", error);
    }
}

/**
 * Helper to populate a select element
 */
function populateSelect(elementId, data, textField, valueField = null) {
    const select = document.getElementById(elementId);
    if (!select || !data) return;
    
    valueField = valueField || textField;
    
    data.forEach(item => {
        if (item[textField] !== null) {
            const option = document.createElement('option');
            option.value = item[valueField];
            option.textContent = item[textField];
            select.appendChild(option);
        }
    });
}

/**
 * Extract cluster ID robustly from either integer or string
 */
function getClusterId(label) {
    if (label === null || label === undefined) return null;
    
    // If it's already a number or numeric string
    if (typeof label === 'number' || !isNaN(parseInt(label))) {
        return parseInt(label);
    }
    
    // If it's a string name from the backend
    const str = String(label).toLowerCase();
    if (str.includes('rotation')) return 0;
    if (str.includes('elite')) return 1;
    if (str.includes('defensive')) return 2;
    if (str.includes('outlier')) return 3;
    if (str.includes('creative')) return 4;
    
    return 0; // Fallback
}

/**
 * Get unified cluster name
 */
function getClusterName(label) {
    const id = getClusterId(label);
    if (id === null) return 'Unknown';
    
    const names = {
        0: 'Rotation Players',
        1: 'Elite Attackers',
        2: 'Defensive Players',
        3: 'Outliers',
        4: 'Creative Attackers'
    };
    return names[id] || `Cluster ${id}`;
}

/**
 * Get badge HTML for a cluster
 */
function getClusterBadge(label) {
    if (label === null || label === undefined || label === '') {
        return '<span class="badge badge-custom bg-secondary" style="color:#fff;">N/A</span>';
    }
    const id = getClusterId(label);
    const name = getClusterName(label);
    return `<span class="badge badge-custom badge-cluster-${id}">${name}</span>`;
}

/**
 * Build query string from filter elements
 * @param {number} limit - Optional limit for records
 * @returns {string} - Query string starting with ?
 */
function buildFilterQuery(limit = null) {
    const params = new URLSearchParams();
    
    const seasonId = document.getElementById('filter-season')?.value;
    const player = document.getElementById('filter-player')?.value?.trim();
    const team = document.getElementById('filter-team')?.value;
    const position = document.getElementById('filter-position')?.value;
    const cluster = document.getElementById('filter-cluster')?.value;
    
    if (seasonId) params.append('season_id', seasonId);
    if (player) params.append('player', player);
    if (team) params.append('team', team);
    if (position) params.append('position', position);
    if (cluster) params.append('cluster', cluster);
    if (limit) params.append('limit', limit);
    
    const queryString = params.toString();
    return queryString ? `?${queryString}` : '';
}
