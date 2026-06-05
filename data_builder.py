import csv
import os

def write_grid(n=5, spacing_m=300):
    # Ensure data directory exists
    os.makedirs("data", exist_ok=True)
    
    rows = []
    node_id = lambda i, j: f"N{i}_{j}"
    coords = {}
    
    # Generate latitude and longitude coordinates for a 5x5 grid in Bangalore, India (around 12.97, 77.59)
    # This provides realistic distances when using the Haversine formula
    base_lat, base_lon = 12.9716, 77.5946
    for i in range(n):
        for j in range(n):
            # 0.0027 degrees is approx 300 meters
            lat = base_lat + i * 0.0027
            lon = base_lon + j * 0.0027
            coords[node_id(i, j)] = (lat, lon)
            
    def add_edge(u, v, dist, speed, toll, one_way, cls):
        lat_u, lon_u = coords[u]
        lat_v, lon_v = coords[v]
        rows.append([u, v, lat_u, lon_u, lat_v, lon_v, dist, speed, toll, one_way, cls])

    # Connect nodes in a grid structure
    for i in range(n):
        for j in range(n):
            # Horizontal connections
            if j + 1 < n:
                u = node_id(i, j)
                v = node_id(i, j + 1)
                # Two-way residential street
                add_edge(u, v, spacing_m, 40, 0, 0, "residential")
                add_edge(v, u, spacing_m, 40, 0, 0, "residential")
            # Vertical connections
            if i + 1 < n:
                u = node_id(i, j)
                v = node_id(i + 1, j)
                # Two-way residential street
                add_edge(u, v, spacing_m, 35, 0, 0, "residential")
                add_edge(v, u, spacing_m, 35, 0, 0, "residential")

    # Add a faster, primary avenue with toll across row 2 (east-west)
    # This creates a trade-off: it is faster (70 km/h) but costs toll money (1 unit per edge)
    for j in range(n - 1):
        u = node_id(2, j)
        v = node_id(2, j + 1)
        # We overwrite or add primary roads
        add_edge(u, v, spacing_m, 70, 1, 0, "primary")
        add_edge(v, u, spacing_m, 70, 1, 0, "primary")

    # A diagonal one-way fast shortcut (link road) from N0_0 to N2_2
    # Distance is approximately 300 * sqrt(2) * 2 = 848 meters
    add_edge(node_id(0, 0), node_id(2, 2), spacing_m * 2.8, 60, 0, 1, "link")

    # A diagonal one-way fast shortcut from N2_2 to N4_4
    add_edge(node_id(2, 2), node_id(4, 4), spacing_m * 2.8, 65, 0, 1, "link")

    csv_path = os.path.join("data", "roads.csv")
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("u,v,lat_u,lon_u,lat_v,lon_v,distance_m,speed_kph,toll,one_way,road_class".split(","))
        w.writerows(rows)
    print(f"{csv_path} successfully written with {len(rows)} roads.")

if __name__ == "__main__":
    write_grid()
