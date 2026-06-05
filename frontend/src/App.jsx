import React, { useState, useEffect } from "react";
import { MapContainer, TileLayer, Polyline, CircleMarker, Popup } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

// CSS variable colors for map polylines
const COLOR_PRIMARY = "#6366f1"; // Indigo
const COLOR_TRAFFIC = "#f43f5e"; // Rose
const COLOR_CLOSURE = "#f59e0b"; // Amber
const COLOR_NORMAL = "#4b5563";  // Gray

export default function App() {
  // State for network elements
  const [nodes, setNodes] = useState({});
  const [edges, setEdges] = useState([]);
  
  // State for user configuration
  const [src, setSrc] = useState("N0_0");
  const [dst, setDst] = useState("N4_4");
  const [objective, setObjective] = useState("time");
  
  // Weighted objective parameters
  const [alpha, setAlpha] = useState(1.0); // Time weight
  const [beta, setBeta] = useState(0.2);   // Distance weight
  const [gamma, setGamma] = useState(5.0);  // Toll weight
  
  // Turn penalty parameters
  const [turnPenaltySec, setTurnPenaltySec] = useState(10.0);

  // Dynamic constraints (lists of [u, v] edges)
  const [trafficEdges, setTrafficEdges] = useState([]);
  const [closedEdges, setClosedEdges] = useState([]);

  // Routing outputs
  const [route, setRoute] = useState(null);
  const [alternatives, setAlternatives] = useState([]);
  const [selectedAltIndex, setSelectedAltIndex] = useState(-1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Load graph structure (nodes & edges) on mount
  useEffect(() => {
    async function fetchGraphData() {
      try {
        const [nodesRes, edgesRes] = await Promise.all([
          fetch("/nodes"),
          fetch("/edges")
        ]);
        if (!nodesRes.ok || !edgesRes.ok) throw new Error("Failed to load map data.");
        
        const nodesData = await nodesRes.json();
        const edgesData = await edgesRes.json();
        
        setNodes(nodesData);
        setEdges(edgesData);
      } catch (err) {
        console.error("Error loading graph:", err);
        setError("Unable to connect to routing server. Make sure main.py is running.");
      }
    }
    fetchGraphData();
  }, []);

  // Compute optimized route
  async function computeRoute() {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch("/route", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          src,
          dst,
          objective,
          alpha: parseFloat(alpha),
          beta: parseFloat(beta),
          gamma: parseFloat(gamma),
          turn_penalty_sec: parseFloat(turnPenaltySec),
          traffic_edges: trafficEdges,
          close_edges: closedEdges
        })
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "Error calculating route.");
      }
      
      setRoute(data);
      setSelectedAltIndex(-1); // Reset selected alternative
    } catch (err) {
      console.error("Routing error:", err);
      setError(err.message || "Failed to calculate route.");
      setRoute(null);
    } finally {
      setLoading(false);
    }
  }

  // Fetch Pareto alternatives
  async function fetchAlternatives() {
    try {
      const response = await fetch(`/alternatives?src=${src}&dst=${dst}&k=6`);
      if (response.ok) {
        const data = await response.json();
        setAlternatives(data);
      } else {
        setAlternatives([]);
      }
    } catch (err) {
      console.error("Error fetching alternatives:", err);
      setAlternatives([]);
    }
  }

  // Trigger routing when endpoints, objective, parameters or constraints change
  useEffect(() => {
    if (Object.keys(nodes).length > 0) {
      computeRoute();
      // Only fetch alternatives for multi-criteria comparison
      if (objective === "time" || objective === "weighted") {
        fetchAlternatives();
      } else {
        setAlternatives([]);
      }
    }
  }, [src, dst, objective, alpha, beta, gamma, turnPenaltySec, trafficEdges, closedEdges, nodes]);

  // Toggle dynamic traffic on an edge
  const toggleTraffic = (u, v) => {
    const isTraffic = trafficEdges.some(edge => edge[0] === u && edge[1] === v);
    if (isTraffic) {
      setTrafficEdges(trafficEdges.filter(edge => !(edge[0] === u && edge[1] === v)));
    } else {
      setTrafficEdges([...trafficEdges, [u, v]]);
      // Remove from closed if it was closed
      setClosedEdges(closedEdges.filter(edge => !(edge[0] === u && edge[1] === v)));
    }
  };

  // Toggle road closure on an edge
  const toggleClosure = (u, v) => {
    const isClosed = closedEdges.some(edge => edge[0] === u && edge[1] === v);
    if (isClosed) {
      setClosedEdges(closedEdges.filter(edge => !(edge[0] === u && edge[1] === v)));
    } else {
      setClosedEdges([...closedEdges, [u, v]]);
      // Remove from traffic if it had traffic
      setTrafficEdges(trafficEdges.filter(edge => !(edge[0] === u && edge[1] === v)));
    }
  };

  // Coordinates helper for drawing lines
  const getEdgePositions = (edge) => {
    return [
      [edge.lat_u, edge.lon_u],
      [edge.lat_v, edge.lon_v]
    ];
  };

  // Determine color of an edge for the map render
  const getEdgeColor = (u, v) => {
    if (closedEdges.some(edge => edge[0] === u && edge[1] === v)) {
      return COLOR_CLOSURE;
    }
    if (trafficEdges.some(edge => edge[0] === u && edge[1] === v)) {
      return COLOR_TRAFFIC;
    }
    return COLOR_NORMAL;
  };

  // Selected route data to show (either main route or active alternative)
  const activeRoute = selectedAltIndex >= 0 ? alternatives[selectedAltIndex] : route;
  const showPolyline = activeRoute && activeRoute.geojson && activeRoute.geojson.geometry;

  // Key roads to toggle in the constraints sidebar
  const primaryAvenueEdges = [
    ["N2_0", "N2_1"], ["N2_1", "N2_2"], ["N2_2", "N2_3"], ["N2_3", "N2_4"]
  ];
  const shortcutEdges = [
    ["N0_0", "N2_2"], ["N2_2", "N4_4"]
  ];

  return (
    <div className="app-container">
      {/* 1. SIDEBAR CONTROLS */}
      <div className="sidebar glass-panel">
        <div className="brand-section">
          <div className="brand-icon">⚡</div>
          <div>
            <h1 className="brand-title">Intelligent Route</h1>
            <p className="brand-subtitle">Graph Optimization Engine</p>
          </div>
        </div>

        {error && (
          <div style={{ color: "#ef4444", background: "rgba(239, 68, 68, 0.1)", border: "1px solid rgba(239, 68, 68, 0.2)", borderRadius: "8px", padding: "10px", fontSize: "0.8rem", marginBottom: "16px" }}>
            {error}
          </div>
        )}

        {/* Start / End Node Selectors */}
        <div className="grid-params">
          <div className="form-group">
            <label>Source Node</label>
            <select className="select-control" value={src} onChange={(e) => setSrc(e.target.value)}>
              {Object.keys(nodes).sort().map(nodeId => (
                <option key={nodeId} value={nodeId}>{nodeId}</option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label>Destination Node</label>
            <select className="select-control" value={dst} onChange={(e) => setDst(e.target.value)}>
              {Object.keys(nodes).sort().map(nodeId => (
                <option key={nodeId} value={nodeId}>{nodeId}</option>
              ))}
            </select>
          </div>
        </div>

        {/* Objective Mode Selection */}
        <div className="form-group">
          <label>Routing Objective</label>
          <select className="select-control" value={objective} onChange={(e) => setObjective(e.target.value)}>
            <option value="time">⚡ Fastest (A* Time-Optimized)</option>
            <option value="distance">📍 Shortest (Distance-Optimized)</option>
            <option value="money">💰 Cheapest (Toll-Avoidance)</option>
            <option value="eco">🌿 Eco-Friendly (Fuel Consumption)</option>
            <option value="weighted">⚖️ Multi-Criteria (Weighted Sum)</option>
            <option value="turn_penalty">🔄 Intersection Turn Penalties</option>
          </select>
        </div>

        {/* Multi-Criteria Sliders */}
        {objective === "weighted" && (
          <div style={{ padding: "10px", background: "rgba(255,255,255,0.02)", borderRadius: "10px", marginBottom: "16px", border: "1px solid var(--border-glass)" }}>
            <p className="panel-title" style={{ fontSize: "0.75rem", marginBottom: "8px" }}>Weight Parameters</p>
            <div className="slider-container">
              <div className="slider-header">
                <span>Time Weight (α)</span>
                <span className="slider-value">{alpha}</span>
              </div>
              <input type="range" className="slider-input" min="0.0" max="2.0" step="0.1" value={alpha} onChange={(e) => setAlpha(e.target.value)} />
            </div>

            <div className="slider-container">
              <div className="slider-header">
                <span>Dist Weight (β per km)</span>
                <span className="slider-value">{beta}</span>
              </div>
              <input type="range" className="slider-input" min="0.0" max="1.0" step="0.05" value={beta} onChange={(e) => setBeta(e.target.value)} />
            </div>

            <div className="slider-container">
              <div className="slider-header">
                <span>Toll Weight (γ per gate)</span>
                <span className="slider-value">{gamma}</span>
              </div>
              <input type="range" className="slider-input" min="0.0" max="15.0" step="0.5" value={gamma} onChange={(e) => setGamma(e.target.value)} />
            </div>
          </div>
        )}

        {/* Turn Penalty Sliders */}
        {objective === "turn_penalty" && (
          <div style={{ padding: "10px", background: "rgba(255,255,255,0.02)", borderRadius: "10px", marginBottom: "16px", border: "1px solid var(--border-glass)" }}>
            <p className="panel-title" style={{ fontSize: "0.75rem", marginBottom: "8px" }}>Turn Parameter</p>
            <div className="slider-container">
              <div className="slider-header">
                <span>Turn Penalty</span>
                <span className="slider-value">{turnPenaltySec} sec</span>
              </div>
              <input type="range" className="slider-input" min="0" max="40" step="2" value={turnPenaltySec} onChange={(e) => setTurnPenaltySec(e.target.value)} />
            </div>
          </div>
        )}

        {/* Live constraints toggle */}
        <div className="constraints-panel">
          <p className="panel-title">Dynamic Constraints Simulation</p>
          
          <div style={{ marginBottom: "12px" }}>
            <p style={{ fontSize: "0.7rem", color: "var(--text-secondary)", marginBottom: "6px", fontWeight: "600" }}>PRIMARY TOLL AVENUE (N2_0 ↔ N2_4)</p>
            <div className="badge-container">
              {primaryAvenueEdges.map(([u, v]) => {
                const hasTraffic = trafficEdges.some(edge => edge[0] === u && edge[1] === v);
                const isClosed = closedEdges.some(edge => edge[0] === u && edge[1] === v);
                return (
                  <div key={`${u}-${v}`} style={{ display: "flex", gap: "4px" }}>
                    <button 
                      className={`badge badge-traffic ${hasTraffic ? "active" : ""}`}
                      onClick={() => toggleTraffic(u, v)}
                    >
                      ⚠️ Traffic {u.split("_")[1]}→{v.split("_")[1]}
                    </button>
                    <button 
                      className={`badge badge-closure ${isClosed ? "active" : ""}`}
                      onClick={() => toggleClosure(u, v)}
                    >
                      🚫 Close
                    </button>
                  </div>
                );
              })}
            </div>
          </div>

          <div>
            <p style={{ fontSize: "0.7rem", color: "var(--text-secondary)", marginBottom: "6px", fontWeight: "600" }}>DIAGONAL SHORTCUT LINKS</p>
            <div className="badge-container">
              {shortcutEdges.map(([u, v]) => {
                const isClosed = closedEdges.some(edge => edge[0] === u && edge[1] === v);
                return (
                  <button 
                    key={`${u}-${v}`}
                    className={`badge badge-closure ${isClosed ? "active" : ""}`}
                    onClick={() => toggleClosure(u, v)}
                  >
                    🚫 Block Link {u}→{v}
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        {/* Routing Summary Stats Card */}
        <div className="stats-container">
          <p className="panel-title">Active Route Metrics</p>
          <div className="stats-grid">
            <div className="stat-card">
              <p className="stat-label">Estimated ETA</p>
              <p className="stat-val purple">
                {loading ? "..." : activeRoute ? `${Math.round(activeRoute.eta_sec || activeRoute.time_sec)}s` : "N/A"}
              </p>
            </div>
            <div className="stat-card">
              <p className="stat-label">Distance</p>
              <p className="stat-val teal">
                {loading ? "..." : activeRoute ? `${Math.round(activeRoute.distance_m || activeRoute.dist_m)}m` : "N/A"}
              </p>
            </div>
            <div className="stat-card">
              <p className="stat-label">Toll Fees</p>
              <p className="stat-val amber">
                {loading ? "..." : activeRoute ? `${activeRoute.tolls} gates` : "N/A"}
              </p>
            </div>
            <div className="stat-card">
              <p className="stat-label">Eco Footprint</p>
              <p className="stat-val emerald">
                {loading ? "..." : route && route.eco_score ? `${Math.round(route.eco_score)} ml` : "N/A"}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* 2. MAP AREA & ALTERNATIVES PANEL */}
      <div className="map-area">
        {/* Map view wrapper */}
        <div className="map-wrapper glass-panel">
          {loading && (
            <div className="map-status-overlay glass-panel pulse-animation" style={{ color: "var(--accent-teal)" }}>
              🔄 Re-routing graph...
            </div>
          )}
          
          <MapContainer center={[12.977, 77.600]} zoom={14} style={{ height: "100%", width: "100%" }}>
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
              url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
            />
            
            {/* Draw base road network edges */}
            {edges.map((edge, idx) => {
              const color = getEdgeColor(edge.u, edge.v);
              const isClosed = closedEdges.some(e => e[0] === edge.u && e[1] === edge.v);
              return (
                <Polyline
                  key={`edge-${idx}`}
                  positions={getEdgePositions(edge)}
                  color={color}
                  weight={color !== COLOR_NORMAL ? 4 : 2}
                  opacity={color !== COLOR_NORMAL ? 0.9 : 0.25}
                  dashArray={isClosed ? "6, 6" : undefined}
                >
                  <Popup>
                    <div>
                      <p><b>Road:</b> {edge.u} → {edge.v}</p>
                      <p><b>Class:</b> {edge.road_class}</p>
                      <p><b>Distance:</b> {edge.distance_m}m</p>
                      <p><b>Speed:</b> {edge.speed_kph} km/h</p>
                      <p><b>Toll:</b> {edge.toll > 0 ? `Yes (${edge.toll})` : "Free"}</p>
                    </div>
                  </Popup>
                </Polyline>
              );
            })}

            {/* Draw active path polyline in bright indigo */}
            {showPolyline && (
              <Polyline
                positions={activeRoute.geojson.geometry.coordinates.map(([lon, lat]) => [lat, lon])}
                color={COLOR_PRIMARY}
                weight={6}
                opacity={0.95}
                lineCap="round"
                lineJoin="round"
                style={{ filter: "drop-shadow(0px 0px 8px #6366f1)" }}
              />
            )}

            {/* Draw network node markers */}
            {Object.entries(nodes).map(([nodeId, coord]) => {
              const isSrc = nodeId === src;
              const isDst = nodeId === dst;
              const isPartOfPath = activeRoute && activeRoute.path && activeRoute.path.includes(nodeId);
              
              let markerColor = "var(--text-muted)";
              let markerRadius = 6;
              
              if (isSrc) {
                markerColor = "var(--accent-teal)";
                markerRadius = 10;
              } else if (isDst) {
                markerColor = "var(--accent-purple)";
                markerRadius = 10;
              } else if (isPartOfPath) {
                markerColor = "var(--text-primary)";
                markerRadius = 7;
              }

              return (
                <CircleMarker
                  key={`node-${nodeId}`}
                  center={[coord.lat, coord.lon]}
                  pathOptions={{
                    color: markerColor,
                    fillColor: markerColor,
                    fillOpacity: isSrc || isDst ? 0.8 : 0.5,
                    weight: isSrc || isDst ? 3 : 1
                  }}
                  radius={markerRadius}
                >
                  <Popup>
                    <div>
                      <p><b>Intersection Node:</b> {nodeId}</p>
                      <p>Lat: {coord.lat.toFixed(5)}</p>
                      <p>Lon: {coord.lon.toFixed(5)}</p>
                      {isSrc && <p style={{color: "var(--accent-teal)"}}><b>[SOURCE START]</b></p>}
                      {isDst && <p style={{color: "var(--accent-purple)"}}><b>[DESTINATION END]</b></p>}
                    </div>
                  </Popup>
                </CircleMarker>
              );
            })}
          </MapContainer>
        </div>

        {/* 3. PARETO ALTERNATIVES PANEL */}
        {alternatives.length > 0 && (objective === "time" || objective === "weighted") && (
          <div className="alternatives-container glass-panel">
            <div className="alt-label">Alternatives</div>
            <div style={{ display: "flex", gap: "12px", overflowX: "auto", width: "100%", paddingBottom: "4px" }}>
              {/* Main computed route option */}
              <div 
                className={`alt-card ${selectedAltIndex === -1 ? "active" : ""}`}
                onClick={() => setSelectedAltIndex(-1)}
              >
                <div className="alt-card-header">
                  <span>Option 1 (Optimal)</span>
                  <span style={{ color: "var(--accent-teal)" }}>Selected</span>
                </div>
                <div className="alt-card-stats">
                  <span>⚡ {Math.round(route?.eta_sec)}s</span>
                  <span>📍 {Math.round(route?.distance_m)}m</span>
                  <span>💰 {route?.tolls}T</span>
                </div>
              </div>

              {/* Enumerated alternative routes */}
              {alternatives.map((alt, idx) => {
                // Skip if alternative is identical to the main route (based on ETA)
                if (Math.round(alt.time_sec) === Math.round(route?.eta_sec)) return null;
                
                return (
                  <div 
                    key={`alt-${idx}`}
                    className={`alt-card ${selectedAltIndex === idx ? "active" : ""}`}
                    onClick={() => setSelectedAltIndex(idx)}
                  >
                    <div className="alt-card-header">
                      <span>Alt Path {idx + 2}</span>
                      <span>Pareto Frontier</span>
                    </div>
                    <div className="alt-card-stats">
                      <span>⚡ {Math.round(alt.time_sec)}s</span>
                      <span>📍 {Math.round(alt.dist_m)}m</span>
                      <span>💰 {alt.tolls}T</span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
