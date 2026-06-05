import networkx as nx
from src.graph_loader import time_cost, distance_cost, money_cost

def weighted_cost(attrs, a=1.0, b=0.2, c=5.0):
    """
    Weighted objective cost function.
    a = time weight (default: 1.0, scale = seconds)
    b = distance weight (default: 0.2, scale = kilometers)
    c = toll weight (default: 5.0, scale = currency units)
    """
    # Scale distance to kilometers so values are comparable to time/tolls
    dist_km = distance_cost(attrs) / 1000.0
    return a * time_cost(attrs) + b * dist_km + c * money_cost(attrs)

def route_weighted(G, src, dst, a=1.0, b=0.2, c=5.0):
    """Compute the shortest path under a weighted combination of criteria."""
    w = lambda u, v, attrs: weighted_cost(attrs, a, b, c)
    return nx.shortest_path(G, src, dst, weight=w)

def k_shortest_paths(G, src, dst, k=5, weight_fn=None):
    """Generate k-shortest paths from source to destination using simple paths."""
    if weight_fn is None:
        weight_fn = lambda u, v, attrs: time_cost(attrs)
    # nx.shortest_simple_paths enumerates simple paths in increasing order of cost
    try:
        generator = nx.shortest_simple_paths(G, src, dst, weight=weight_fn)
        paths = []
        for i, path in enumerate(generator):
            if i >= k:
                break
            paths.append(path)
        return paths
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return []

def pareto_routes(G, src, dst, k=8):
    """
    Enumerate up to k alternative paths and filter out dominated ones 
    to return a set of Pareto-optimal routes trade-offs.
    
    A route P1 dominates P2 if:
      - P1 is no worse than P2 on all objectives (time, distance, tolls).
      - P1 is strictly better than P2 on at least one objective.
    """
    # Generate candidate routes based on time_cost
    candidates = k_shortest_paths(G, src, dst, k=k, weight_fn=lambda u, v, attrs: time_cost(attrs))
    
    scored = []
    for path in candidates:
        t = sum(time_cost(G[u][v]) for u, v in zip(path[:-1], path[1:]))
        d = sum(distance_cost(G[u][v]) for u, v in zip(path[:-1], path[1:]))
        m = sum(money_cost(G[u][v]) for u, v in zip(path[:-1], path[1:]))
        scored.append((path, (t, d, m)))
        
    pareto = []
    for p, vec in scored:
        # A path is Pareto-optimal if no other path dominates it
        is_dominated = False
        for q, vecq in scored:
            if q == p:
                continue
            # Check if vecq dominates vec
            # vecq is better or equal in all criteria
            better_or_equal = all(vq <= v for vq, v in zip(vecq, vec))
            # vecq is strictly better in at least one criterion
            strictly_better = any(vq < v for vq, v in zip(vecq, vec))
            
            if better_or_equal and strictly_better:
                is_dominated = True
                break
        if not is_dominated:
            # Prevent adding duplicate paths (with slightly different costs due to floating point precision)
            if not any(pareto_path == p for pareto_path, _ in pareto):
                pareto.append((p, vec))
                
    return pareto
