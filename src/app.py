from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import networkx as nx

from src.graph_loader import load_graph, time_cost, distance_cost, money_cost, eco_cost
from src.router import shortest_path, path_cost
from src.multicriteria import route_weighted, pareto_routes
from src.dynamics import apply_traffic, close_road, route_with_turn_penalties

app = FastAPI(
    title="Intelligent Route Planner API",
    description="Routing engine with classical graph algorithms (Dijkstra, A*), multi-criteria optimization, and dynamic constraints.",
    version="1.0.0"
)

# Enable CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# Load base graph
G = load_graph()

class RouteReq(BaseModel):
    src: str
    dst: str
    objective: str = "time"  # time | distance | money | eco | weighted | turn_penalty
    alpha: float = 1.0      # Weight for time
    beta: float = 0.2       # Weight for distance (per km)
    gamma: float = 5.0      # Weight for tolls
    traffic_edges: list[list[str]] = []  # List of [u, v] pairs representing heavy traffic
    close_edges: list[list[str]] = []    # List of [u, v] pairs representing closed roads
    turn_penalty_sec: float = 10.0       # Penalty for turns in seconds

def path_to_geojson(G, path):
    """
    Convert a path sequence of nodes to a GeoJSON Feature 
    so the Leaflet map can draw it as a Polyline.
    """
    coords = []
    # Collect coordinates for each node transition in the path
    for u, v in zip(path[:-1], path[1:]):
        e = G[u][v]
        coords.append([e["lon_u"], e["lat_u"]])
    # Add coordinates of the final destination node
    last_edge = G[path[-2]][path[-1]]
    coords.append([last_edge["lon_v"], last_edge["lat_v"]])
    
    return {
        "type": "Feature",
        "geometry": {
            "type": "LineString",
            "coordinates": coords
        },
        "properties": {}
    }

@app.post("/route")
def compute_route(req: RouteReq):
    # Ensure source and destination exist in the base graph
    if req.src not in G or req.dst not in G:
        raise HTTPException(status_code=400, detail="Source or destination node does not exist in graph.")

    # Create a local copy of the graph to apply dynamic updates without affecting other requests
    H = G.copy()
    
    # 1. Apply road closures
    for uv_list in req.close_edges:
        if len(uv_list) == 2:
            u, v = uv_list[0], uv_list[1]
            try:
                close_road(H, (u, v))
            except ValueError:
                pass  # Ignore if edge does not exist
                
    # 2. Apply dynamic traffic
    for uv_list in req.traffic_edges:
        if len(uv_list) == 2:
            u, v = uv_list[0], uv_list[1]
            # Increase traffic_factor by 2.0 (representing 2x travel time)
            apply_traffic(H, where_fn=lambda u_edge, v_edge, attrs: u_edge == u and v_edge == v, factor=2.0)

    try:
        # 3. Apply appropriate algorithm based on objective
        if req.objective == "weighted":
            path = route_weighted(H, req.src, req.dst, req.alpha, req.beta, req.gamma)
            cost = path_cost(H, path, time_cost)
        elif req.objective == "turn_penalty":
            path, cost = route_with_turn_penalties(H, req.src, req.dst, time_cost, req.turn_penalty_sec)
        else:
            path = shortest_path(H, req.src, req.dst, req.objective)
            cost = path_cost(H, path, time_cost)
            
        # Compile response statistics
        total_time_sec = path_cost(H, path, time_cost)
        total_dist_m = path_cost(H, path, distance_cost)
        total_tolls = path_cost(H, path, money_cost)
        total_eco = path_cost(H, path, eco_cost)
        
        geojson_feat = path_to_geojson(H, path)
        
        return {
            "success": True,
            "path": path,
            "eta_sec": round(total_time_sec, 1),
            "distance_m": round(total_dist_m, 1),
            "tolls": int(total_tolls),
            "eco_score": round(total_eco, 1),
            "geojson": geojson_feat
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Routing calculation failed: {str(e)}")

@app.get("/alternatives")
def get_alternatives(src: str, dst: str, k: int = Query(5, ge=1, le=10)):
    if src not in G or dst not in G:
        raise HTTPException(status_code=400, detail="Source or destination node does not exist in graph.")
        
    try:
        pareto = pareto_routes(G, src, dst, k=k)
        response = []
        for p, (t, d, m) in pareto:
            response.append({
                "path": p,
                "time_sec": round(t, 1),
                "dist_m": round(d, 1),
                "tolls": int(m),
                "geojson": path_to_geojson(G, p)
            })
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Alternatives calculation failed: {str(e)}")

@app.get("/nodes")
def get_nodes():
    """Returns coordinates of all nodes in the graph to let the UI render them as markers."""
    nodes_coords = {}
    for node in G.nodes():
        # Get coordinates from incident edges
        out_edges = list(G.out_edges(node, data=True))
        if out_edges:
            nodes_coords[node] = {
                "lat": out_edges[0][2]["lat_u"],
                "lon": out_edges[0][2]["lon_u"]
            }
        else:
            in_edges = list(G.in_edges(node, data=True))
            if in_edges:
                nodes_coords[node] = {
                    "lat": in_edges[0][2]["lat_v"],
                    "lon": in_edges[0][2]["lon_v"]
                }
    return nodes_coords

@app.get("/edges")
def get_edges():
    """Returns a list of all edges in the graph for network visualization."""
    edges_list = []
    for u, v, attrs in G.edges(data=True):
        edges_list.append({
            "u": u,
            "v": v,
            "lat_u": attrs["lat_u"],
            "lon_u": attrs["lon_u"],
            "lat_v": attrs["lat_v"],
            "lon_v": attrs["lon_v"],
            "distance_m": attrs["distance_m"],
            "speed_kph": attrs["speed_kph"],
            "toll": attrs["toll"],
            "road_class": attrs["road_class"]
        })
    return edges_list
