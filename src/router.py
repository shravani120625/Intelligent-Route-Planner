import math
import networkx as nx
from src.graph_loader import time_cost, distance_cost, money_cost, eco_cost

def path_cost(G, path, cost_fn):
    """Calculate the total cost of a path given an edge cost function."""
    if not path or len(path) < 2:
        return 0.0
    return sum(cost_fn(G[u][v]) for u, v in zip(path[:-1], path[1:]))

def weight_factory(cost_fn):
    """Helper to convert our attribute-based cost functions to NetworkX weight callbacks."""
    def w(u, v, attrs):
        return cost_fn(attrs)
    return w

def haversine_m(lat1, lon1, lat2, lon2):
    """Calculate the great circle distance in meters using Haversine formula."""
    R = 6371000.0
    from math import radians, sin, cos, asin, sqrt
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
    return 2 * R * asin(sqrt(a))

def get_node_coords(G, node):
    """
    Helper to extract coordinates for a node from the incident edges.
    In our CSV load, coords are stored on edges as lat_u, lon_u, etc.
    """
    # Try out-edges first
    out_edges = list(G.out_edges(node, data=True))
    if out_edges:
        return out_edges[0][2]["lat_u"], out_edges[0][2]["lon_u"]
    
    # Try in-edges
    in_edges = list(G.in_edges(node, data=True))
    if in_edges:
        return in_edges[0][2]["lat_v"], in_edges[0][2]["lon_v"]
    
    # Fallback to default Bangalore coordinates
    return 12.9716, 77.5946

def astar_heuristic(G, n1, n2):
    """Optimistic time heuristic (in seconds) based on straight-line distance at 75 km/h."""
    lat1, lon1 = get_node_coords(G, n1)
    lat2, lon2 = get_node_coords(G, n2)
    d = haversine_m(lat1, lon1, lat2, lon2)
    # 75 km/h is the max speed in our network
    best_mps = 75.0 * 1000.0 / 3600.0
    return d / best_mps

def shortest_path(G, src, dst, objective="time"):
    """
    Shortest path routing wrapper for single objectives.
    Uses NetworkX's A* for time/fastest routing, and standard Dijkstra for other objectives.
    """
    cost_map = {
        "time": time_cost,
        "distance": distance_cost,
        "money": money_cost,
        "eco": eco_cost
    }
    
    if objective not in cost_map:
        raise ValueError(f"Unknown objective: {objective}. Use 'time', 'distance', 'money', or 'eco'.")
        
    cfn = cost_map[objective]
    
    if objective == "time":
        # Apply A* search with geographic heuristic for travel time optimization
        return nx.astar_path(
            G, 
            src, 
            dst, 
            heuristic=lambda n1, n2: astar_heuristic(G, n1, n2), 
            weight=weight_factory(cfn)
        )
    else:
        # Standard Dijkstra for distance, money, eco
        return nx.shortest_path(G, src, dst, weight=weight_factory(cfn))
