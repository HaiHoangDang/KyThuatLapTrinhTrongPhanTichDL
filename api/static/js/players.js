/**
 * players.js
 * Logic for the Player Explorer page
 */

let dataTableInstance = null;

document.addEventListener('DOMContentLoaded', () => {
    // Initialize filters
    populateFilters().then(() => {
        // Load initial data
        loadPlayersData();
    });
    
    // Bind apply button
    document.getElementById('btn-apply-filter').addEventListener('click', loadPlayersData);
    document.getElementById('filter-player').addEventListener('keydown', event => {
        if (event.key === 'Enter') {
            loadPlayersData();
        }
    });
});

async function loadPlayersData() {
    try {
        // Add a loading indicator on the button
        const btn = document.getElementById('btn-apply-filter');
        const origHtml = btn.innerHTML;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Loading...';
        btn.disabled = true;
        
        // Build query string (fetch up to 2000 records for the table)
        const query = buildFilterQuery(2000);
        const url = `/api/dw/players${query}`;
        
        const data = await fetchJSON(url);
        
        document.getElementById('record-count').textContent = `${data ? data.length : 0} records`;
        
        renderTable(data || []);
        
        // Restore button
        btn.innerHTML = origHtml;
        btn.disabled = false;
        
    } catch (error) {
        console.error("Failed to load players data:", error);
        document.getElementById('btn-apply-filter').innerHTML = '<i class="fa-solid fa-search"></i> Query Database';
        document.getElementById('btn-apply-filter').disabled = false;
    }
}

function renderTable(data) {
    // Destroy existing instance if it exists
    if (dataTableInstance) {
        dataTableInstance.destroy();
    }
    
    const tbody = document.querySelector('#table-players tbody');
    tbody.innerHTML = '';
    
    data.forEach(item => {
        const tr = document.createElement('tr');
        
        // Handle nulls safely
        const mvHtml = item.market_value_eur !== null 
            ? `<span class="fw-bold text-success">${formatCompactEuro(item.market_value_eur)}</span>`
            : '<span class="text-muted">N/A</span>';
            
        const detailParams = new URLSearchParams();
        if (item.season_id) detailParams.append('season_id', item.season_id);
        if (item.team_id) detailParams.append('team_id', item.team_id);
        const detailQuery = detailParams.toString();
        const detailUrl = `/dashboard/player/${item.player_id}${detailQuery ? `?${detailQuery}` : ''}`;

        const playerNameHtml = item.player_id
    ? `
        <a href="${detailUrl}" class="player-detail-link">
            ${safeValue(item.player)}
        </a>
      `
    : `<span>${safeValue(item.player)}</span>`;

    tr.innerHTML = `
    <td class="fw-bold">${playerNameHtml}</td>
    <td>${safeValue(item.team)}</td>
    <td>${safeValue(item.season)}</td>
    <td>${safeValue(item.position)}</td>
    <td>${safeValue(item.age)}</td>
    <td>${safeValue(item.nationality)}</td>
    <td>${getClusterBadge(item.cluster_label)}</td>
    <td>${safeValue(item.performance_gls, 0)}</td>
    <td>${safeValue(item.performance_ast, 0)}</td>
    <td>${safeValue(item.performance_g_plus_a, 0)}</td>
    <td class="text-primary fw-bold">${formatNumber(item.goal_contribution_per90, 2)}</td>
    <td>${formatNumber(item.shot_efficiency, 2)}</td>
    <td>${formatNumber(item.defensive_contribution, 2)}</td>
    <td>${formatNumber(item.playing_time_90s, 1)}</td>
    <td>${mvHtml}</td>
`;
        
        // Add raw value as data attribute for sorting
        tr.cells[14].setAttribute('data-order', item.market_value_eur || -1);
        
        tbody.appendChild(tr);
    });
    
    // Initialize DataTables
    dataTableInstance = $('#table-players').DataTable({
        pageLength: 25,
        lengthMenu: [10, 25, 50, 100],
        order: [[14, 'desc']], // Sort by Market Value descending by default
        responsive: true,
        language: {
            search: "_INPUT_",
            searchPlaceholder: "Search players, teams..."
        }
    });
}
