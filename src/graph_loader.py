import csv
import os
import networkx as nx

def load_graph(csv_path=None):
    if csv_path is None:
        csv_path = os.path.join("data", "roads.csv")
        
    G = nx.DiGraph()
    with open(csv_path, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        for row in r:
            u, v = row["u"], row["v"]
            attrs = {
                "lat_u": float(row["lat_u"]), "lon_u": float(row["lon_u"]),
                "lat_v": float(row["lat_v"]), "lon_v": float(row["lon_v"]),
                "distance_m": float(row["distance_m"]),
                "speed_kph": float(row["speed_kph"]),
                "toll": float(row["toll"]),
                "one_way": int(row["one_way"]),
                "road_class": row["road_class"],
                "traffic_factor": 1.0  # Dynamic traffic multiplier (1.0 = normal, >1.0 = heavy traffic)
            }
            # Calculate base travel time in seconds: time = distance / speed
            # speed in m/s = speed_kph * 1000 / 3600
            speed_mps = attrs["speed_kph"] * 1000.0 / 3600.0
            attrs["base_sec"] = attrs["distance_m"] / speed_mps
            G.add_edge(u, v, **attrs)
            
    return G

# --- Reusable Edge Cost Functions ---

def time_cost(e):
    """Travel time cost in seconds, incorporating live traffic_factor."""
    return e["base_sec"] * e.get("traffic_factor", 1.0)

def distance_cost(e):
    """Distance cost in meters."""
    return e["distance_m"]

def money_cost(e):
    """Financial cost representing toll fee gates."""
    return e["toll"]

def eco_cost(e):
    """
    Eco-friendly cost proxy (estimated carbon footprint).
    Eco footprint is modeled as fuel consumed (approximate ml of fuel).
    Higher speed in residential roads increases fuel consumption due to stop-and-go (factor 1.2).
    Primary avenues have smoother flow (factor 0.9).
    We use: fuel_ml = distance_m * fuel_consumption_rate * road_class_factor
    """
    cls = e["road_class"]
    road_class_factor = 0.9 if cls == "primary" else (1.1 if cls == "link" else 1.0)
    
    # Speed efficiency curve: optimum speed is ~60 km/h. Lower or higher speed is less efficient.
    speed = e["speed_kph"]
    if speed <= 40:
        speed_factor = 1.2
    elif speed >= 70:
        speed_factor = 1.1
    else:
        speed_factor = 1.0
        
    return e["distance_m"] * 0.08 * speed_factor * road_class_factor

if __name__ == "__main__":
    G = load_graph()
    print(f"Loaded graph with {G.number_of_nodes()} nodes and {G.number_of_edges()} edges.")
    # Show sample edge attributes
    sample_edge = list(G.edges(data=True))[0]
    print(f"Sample edge {sample_edge[0]} -> {sample_edge[1]}:")
    for k, v in sample_edge[2].items():
        print(f"  {k}: {v}")
