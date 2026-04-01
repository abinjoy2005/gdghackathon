const API_URL = 'http://localhost:8000';
let map;
let markers = {};
let polylines = [];
let currentUser = null;
let currentRole = 'sailor';
let isRegisterMode = false;
let weatherLayer = null;
let heatmapLayer = null;

// Initialize Map with Tactical Theme
function initMap() {
    if (map) return;
    map = L.map('map', {
        zoomControl: false,
        attributionControl: false
    }).setView([20, 10], 3);

    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        maxZoom: 19
    }).addTo(map);

    L.control.zoom({ position: 'bottomright' }).addTo(map);
}

// LOGGING SYSTEM
function logEvent(msg, type = 'info') {
    const log = document.getElementById('op-log');
    const entry = document.createElement('div');
    entry.className = `log-entry ${type}`;
    const time = new Date().toLocaleTimeString();
    entry.innerHTML = `<span style="opacity:0.5;">[${time}]</span> ${msg}`;
    log.prepend(entry);
    
    // Auto-scroll logic if needed, but prepend works better for visibility
}

// AUTHENTICATION
function setRole(role) {
    currentRole = role;
    document.querySelectorAll('.role-btn').forEach(btn => btn.classList.remove('active'));
    document.getElementById(`role-${role}`).classList.add('active');

    const voyageSetup = document.getElementById('voyage-setup');
    if (isRegisterMode && role === 'sailor') {
        voyageSetup.style.display = 'block';
        populateHubDropdowns();
    } else {
        voyageSetup.style.display = 'none';
    }

    if (isRegisterMode) {
        document.getElementById('reg-id').placeholder = role === 'sailor' ? 'IMO SHIP NUMBER' : 'PORT AUTHORITY ID';
    }
}

async function populateHubDropdowns() {
    try {
        const res = await fetch(`${API_URL}/hubs`);
        const hubs = await res.json();
        const options = hubs.map(h => `<option value="${h.id}">${h.name}</option>`).join('');
        
        document.getElementById('reg-source').innerHTML = options;
        document.getElementById('reg-dest').innerHTML = options;
        document.getElementById('reg-current').innerHTML = options;
    } catch (err) {
        logEvent('Failed to populate hub directories.', 'alert');
    }
}

function toggleAuthMode() {
    isRegisterMode = !isRegisterMode;
    const fields = document.getElementById('register-fields');
    const submitBtn = document.getElementById('btn-auth-submit');
    const toggleText = document.getElementById('auth-toggle-text');
    const voyageSetup = document.getElementById('voyage-setup');

    if (isRegisterMode) {
        fields.style.display = 'block';
        submitBtn.innerText = 'INITIALIZE COMMAND CENTER';
        toggleText.innerHTML = 'System Access Granted? <span onclick="toggleAuthMode()">Login</span>';
        if (currentRole === 'sailor') {
            voyageSetup.style.display = 'block';
            populateHubDropdowns();
        }
    } else {
        fields.style.display = 'none';
        submitBtn.innerText = 'ACCESS TACTICAL DASHBOARD';
        toggleText.innerHTML = 'New Sector Personnel? <span onclick="toggleAuthMode()">Initialize Access</span>';
        voyageSetup.style.display = 'none';
    }
}

async function handleAuth() {
    const email = document.getElementById('auth-email').value;
    const password = document.getElementById('auth-pass').value;
    const endpoint = isRegisterMode ? '/register' : '/login';

    const payload = isRegisterMode ? {
        email, password,
        full_name: document.getElementById('reg-name').value,
        employee_id: document.getElementById('reg-id').value,
        role: currentRole,
        source_hub_id: currentRole === 'sailor' ? parseInt(document.getElementById('reg-source').value) : null,
        destination_hub_id: currentRole === 'sailor' ? parseInt(document.getElementById('reg-dest').value) : null,
        current_hub_id: currentRole === 'sailor' ? parseInt(document.getElementById('reg-current').value) : null
    } : { email, password };

    try {
        const res = await fetch(`${API_URL}${endpoint}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (!res.ok) throw new Error('Authentication Rejected');

        currentUser = await res.json();
        launchDashboard();
        logEvent(`Personnel ${currentUser.full_name} authenticated. Sector: ${currentUser.role.toUpperCase()}`, 'cmd');
    } catch (err) {
        alert(err.message);
    }
}

function launchDashboard() {
    document.getElementById('gateway-container').style.display = 'none';
    document.getElementById('dashboard-container').style.display = 'flex';
    document.getElementById('user-display').innerText = `| ${currentUser.full_name} (${currentUser.role.toUpperCase()})`;

    document.getElementById('bridge-panel').classList.remove('active-view');
    document.getElementById('tower-panel').classList.remove('active-view');

    initMap();

    if (currentUser.role === 'sailor') {
        document.getElementById('bridge-panel').classList.add('active-view');
    } else {
        document.getElementById('tower-panel').classList.add('active-view');
    }

    refreshWorldState();
    startPolling();
}

function logout() {
    location.reload();
}

// WORLD STATE SYNC
async function refreshWorldState() {
    try {
        const hubs = await updateHubs();
        await updateShipments(hubs);
        updateRiskHeatmap(hubs);
        if (currentUser.role === 'port_officer') {
            updateArrivalQueue();
            updateResourceAllocation();
        }
    } catch (err) {
        console.error('State sync interrupted:', err);
    }
}

async function updateHubs() {
    const res = await fetch(`${API_URL}/hubs`);
    const hubs = await res.json();

    // Markers already on map should stay, let's just update colors/risks
    hubs.forEach(h => {
        const isAtRisk = h.current_risk > 0.4;
        if (!markers[h.id]) {
            const marker = L.circleMarker([h.lat, h.lng], {
                radius: 6,
                fillColor: isAtRisk ? 'var(--danger)' : 'var(--accent)',
                color: '#000',
                weight: 1,
                fillOpacity: 0.8
            }).addTo(map);
            markers[h.id] = marker;
        } else {
            markers[h.id].setStyle({
                fillColor: isAtRisk ? 'var(--danger)' : 'var(--accent)'
            });
        }
        
        markers[h.id].bindPopup(`<strong>HUB: ${h.name}</strong><br>Risk Factor: ${Math.round(h.current_risk * 100)}%`);
    });

    return hubs;
}

function updateRiskHeatmap(hubs) {
    if (heatmapLayer) map.removeLayer(heatmapLayer);
    
    // Manual Heatmap implementation via glowing circles
    heatmapLayer = L.layerGroup();
    hubs.forEach(h => {
        if (h.current_risk > 0.1) {
            L.circle([h.lat, h.lng], {
                radius: 200000 * h.current_risk,
                color: 'var(--danger)',
                weight: 0,
                fillOpacity: 0.1 * h.current_risk,
                interactive: false
            }).addTo(heatmapLayer);
        }
    });
    heatmapLayer.addTo(map);
}

async function updateShipments(hubs) {
    const res = await fetch(`${API_URL}/shipments`);
    const shipments = await res.json();

    polylines.forEach(p => map.removeLayer(p));
    polylines = [];

    if (currentUser.role === 'sailor') {
        const myShip = shipments.find(s => s.id === currentUser.assigned_shipment_id);
        if (myShip) updateSailorTelemetryUI(myShip);
    }

    shipments.forEach(s => {
        const startHub = hubs.find(h => h.id === s.current_location_id);
        const destHub = hubs.find(h => h.id === s.destination_id);
        let startCoord = startHub ? [startHub.lat, startHub.lng] : null;

        if (s.current_lat && s.current_lng) {
            startCoord = [s.current_lat, s.current_lng];
            const isEmergency = s.status === 'EMERGENCY';
            const vIcon = L.divIcon({
                className: isEmergency ? 'emergency-marker' : 'vessel-marker',
                html: `<div style="width: 10px; height: 10px; border-radius: 50%;"></div>`,
                iconSize: [12, 12],
                iconAnchor: [6, 6]
            });
            const vMarker = L.marker(startCoord, { icon: vIcon }).addTo(map);
            vMarker.bindPopup(`<strong>RS-${s.id}</strong><br>Status: ${s.status}`);
            polylines.push(vMarker);

            // MCTS Suggested Path Visualization
            if (s.mcts_suggestion && (s.id === currentUser.assigned_shipment_id || currentUser.role === 'port_officer')) {
                const suggestion = JSON.parse(s.mcts_suggestion);
                const nextHub = hubs.find(h => h.id === suggestion.next_hub_id);
                if (nextHub) {
                    const sugPoly = L.polyline([startCoord, [nextHub.lat, nextHub.lng]], {
                        color: 'var(--accent)',
                        weight: 3,
                        dashArray: '10, 8',
                        className: 'reroute-path'
                    }).addTo(map);
                    polylines.push(sugPoly);
                }
            }
        }

        if (startCoord && destHub) {
            const poly = L.polyline([startCoord, [destHub.lat, destHub.lng]], {
                color: 'rgba(255,255,255,0.1)',
                weight: 1,
                dashArray: '4, 8'
            }).addTo(map);
            polylines.push(poly);
        }
    });
}

function updateSailorTelemetryUI(ship) {
    const fuelVal = ship.fuel_level || 88;
    const provVal = ship.provisions_level || 92;
    const crewVal = ship.crew_count || 18;

    document.getElementById('vital-fuel').innerText = `${Math.round(fuelVal)}%`;
    document.getElementById('bar-fuel').style.width = `${fuelVal}%`;
    document.getElementById('bar-fuel').className = `progress-bar ${fuelVal < 20 ? 'danger' : fuelVal < 50 ? 'warning' : ''}`;

    document.getElementById('vital-provisions').innerText = `${Math.round(provVal)}%`;
    document.getElementById('bar-provisions').style.width = `${provVal}%`;
    document.getElementById('bar-provisions').className = `progress-bar ${provVal < 20 ? 'danger' : provVal < 50 ? 'warning' : ''}`;

    document.getElementById('vital-crew').innerText = crewVal;

    const info = document.getElementById('vessel-info');
    info.innerHTML = `
        <div style="font-family: var(--font-mono); font-size: 0.7rem; line-height: 1.8;">
            <div><span style="color: var(--text-muted)">STATUS:</span> <span class="badge ${ship.status === 'EMERGENCY' ? 'badge-emergency' : ship.status === 'Delayed' ? 'badge-warning' : 'badge-success'}">${ship.status}</span></div>
            <div><span style="color: var(--text-muted)">MMSI:</span> ${ship.mmsi}</div>
            <div><span style="color: var(--text-muted)">CARGO:</span> ${ship.cargo_type}</div>
            <div><span style="color: var(--text-muted)">COORDS:</span> ${ship.current_lat?.toFixed(4)}, ${ship.current_lng?.toFixed(4)}</div>
        </div>
    `;

    const suggestBox = document.getElementById('reroute-suggestion');
    if (ship.status === 'Awaiting Approval' && ship.mcts_suggestion) {
        const suggestion = JSON.parse(ship.mcts_suggestion);
        document.getElementById('suggestion-text').innerHTML = `
            Recommendation: Divert to ${suggestion.next_hub_name}.<br>
            Impact: ${suggestion.delay}<br>
            <span style="color:#10b981;">Advantages: ${suggestion.advantages}</span>
        `;
        suggestBox.style.display = 'block';
    } else {
        suggestBox.style.display = 'none';
    }
}

// MASTER COMMAND FUNCTIONS
async function triggerSOS() {
    if (!currentUser.assigned_shipment_id) return;
    const msg = prompt("URGENT: Specify Emergency Nature:");
    if (!msg) return;

    try {
        await fetch(`${API_URL}/api/v1/sos`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                shipment_id: currentUser.assigned_shipment_id,
                message: msg
            })
        });
        logEvent(`CRITICAL: SOS Broadcasted for Ship RS-${currentUser.assigned_shipment_id}`, 'alert');
        refreshWorldState();
    } catch (err) {
        logEvent(`ERROR: SOS Signal Interrupted.`, 'alert');
    }
}

function toggleWeather() {
    const active = document.getElementById('weather-toggle').checked;
    if (active) {
        weatherLayer = L.layerGroup([
            L.circle([15, 110], { radius: 600000, color: 'cyan', fillOpacity: 0.1, weight: 1 }),
            L.circle([10, 105], { radius: 400000, color: 'blue', fillOpacity: 0.2, weight: 1 }),
            L.circle([25, 125], { radius: 800000, color: 'rgba(255,0,0,0.2)', fillOpacity: 0.1, weight: 0 })
        ]).addTo(map);
        logEvent('Tactical Weather Radar Layer Synchronized.', 'info');
    } else {
        if (weatherLayer) map.removeLayer(weatherLayer);
    }
}

let autopilotInterval = null;
function toggleAutopilot() {
    const active = document.getElementById('autopilot-toggle').checked;
    if (active) {
        logEvent('AI Autopilot System Engaged. MCTS Optimization Active.', 'cmd');
        autopilotInterval = setInterval(async () => {
             await fetch(`${API_URL}/api/v1/shipments/${currentUser.assigned_shipment_id}/update-resources?fuel=-0.1&provisions=-0.05`, {method: 'POST'});
        }, 3000); 
    } else {
        logEvent('Manual Navigation Restored.', 'info');
        clearInterval(autopilotInterval);
    }
}

async function reportIncident() {
    const cat = document.getElementById('incident-category').value;
    const msg = document.getElementById('incident-msg').value;
    try {
        await fetch(`${API_URL}/api/v1/incidents`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                reporter_id: currentUser.id,
                hub_id: 1, // HK Demo
                category: cat,
                message: msg,
                severity: 0.4
            })
        });
        logEvent(`COMM_INT: ${cat} reported at hub. Data synced to fleet.`, 'cmd');
        document.getElementById('incident-msg').value = '';
        refreshWorldState();
    } catch (err) {
        logEvent('Intel broadcast failed.', 'alert');
    }
}

async function acceptReroute() {
    if (!currentUser.assigned_shipment_id) return;
    try {
        await fetch(`${API_URL}/reroute/${currentUser.assigned_shipment_id}?user_role=sailor`, { method: 'POST' });
        logEvent('Voyage Optimization Plan Accepted. Updating Nav-Com.', 'cmd');
        refreshWorldState();
    } catch (err) {
        console.error(err);
    }
}

// OFFICER DASHBOARD
async function updateArrivalQueue() {
    try {
        const res = await fetch(`${API_URL}/shipments`);
        const shipments = await res.json();
        const queue = document.getElementById('vessel-queue');
        const awaiting = shipments.filter(s => s.status === 'Awaiting Approval');
        
        if (awaiting.length === 0) {
            queue.innerHTML = '<div style="opacity:0.3; font-style:italic;">No pending diversions.</div>';
            return;
        }

        queue.innerHTML = awaiting.map(s => `
            <div style="border-bottom: 1px solid var(--border); padding: 10px 0; display:flex; justify-content:space-between; align-items:center;">
                <div>
                    <div>Vessel ID: RS-${s.id}</div>
                    <div style="color:var(--danger); font-size:0.6rem;">REDIRECT REQUESTED</div>
                </div>
                <button onclick="approveBerth(${s.id})" class="btn-action" style="width:auto; padding:4px 8px; font-size:0.6rem;">Approve</button>
            </div>
        `).join('');
    } catch (err) {}
}

async function approveBerth(id) {
    try {
        await fetch(`${API_URL}/shipments/${id}/approve?user_id=${currentUser.id}`, { method: 'POST' });
        logEvent(`Officer Action: Diversion approved for RS-${id}`, 'cmd');
        refreshWorldState();
    } catch (err) {}
}

async function updateResourceAllocation() {
    try {
        const res = await fetch(`${API_URL}/optimize/fleet`);
        const data = await res.json();
        const container = document.getElementById('truck-slots');
        container.innerHTML = data.optimized_truck_routes.map((route, i) => `
            <div style="margin-bottom:6px;">
                <span style="color:var(--accent)">UNITS_${i + 1}:</span> ${route.join(' > ')}
            </div>
        `).join('');
    } catch (err) {}
}

function startPolling() {
    setInterval(refreshWorldState, 5000);
}

document.addEventListener('DOMContentLoaded', () => {
    // Initial state setup if needed
});
