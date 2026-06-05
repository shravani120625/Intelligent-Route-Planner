import csv
import math
from collections import deque

# =====================================================================
# 1. CUSTOM MIN-HEAP (PRIORITY QUEUE)
# =====================================================================
class MinHeap:
    """
    A custom binary min-heap implementation for the priority queue.
    Stores elements as (priority, item) tuples, sorting by priority.
    """
    def __init__(self):
        self.heap = []

    def is_empty(self):
        return len(self.heap) == 0

    def insert(self, priority, item):
        """Insert a new item with a given priority into the heap."""
        self.heap.append((priority, item))
        self._heapify_up(len(self.heap) - 1)

    def extract_min(self):
        """Remove and return the (priority, item) tuple with the minimum priority."""
        if self.is_empty():
            raise IndexError("extract_min from an empty heap")
        
        if len(self.heap) == 1:
            return self.heap.pop()

        root = self.heap[0]
        self.heap[0] = self.heap.pop()
        self._heapify_down(0)
        return root

    def _heapify_up(self, index):
        parent = (index - 1) // 2
        while index > 0 and self.heap[index][0] < self.heap[parent][0]:
            self.heap[index], self.heap[parent] = self.heap[parent], self.heap[index]
            index = parent
            parent = (index - 1) // 2

    def _heapify_down(self, index):
        n = len(self.heap)
        smallest = index
        left = 2 * index + 1
        right = 2 * index + 2

        if left < n and self.heap[left][0] < self.heap[smallest][0]:
            smallest = left
        if right < n and self.heap[right][0] < self.heap[smallest][0]:
            smallest = right

        if smallest != index:
            self.heap[index], self.heap[smallest] = self.heap[smallest], self.heap[index]
            self._heapify_down(smallest)

    def __len__(self):
        return len(self.heap)


# =====================================================================
# 2. CUSTOM GRAPH REPRESENTATION (ADJACENCY LIST)
# =====================================================================
class Graph:
    """
    Custom Directed Graph represented using an Adjacency List.
    No external graph libraries are used.
    """
    def __init__(self):
        # Maps node_id -> list of tuples (neighbor_id, edge_attributes_dict)
        self.adjacency_list = {}
        # Maps node_id -> coordinates dict {'lat': float, 'lon': float}
        self.node_coordinates = {}

    def add_node(self, node_id, lat=0.0, lon=0.0):
        if node_id not in self.adjacency_list:
            self.adjacency_list[node_id] = []
            self.node_coordinates[node_id] = {"lat": lat, "lon": lon}

    def add_edge(self, u, v, attributes):
        # Ensure nodes exist
        self.add_node(u, attributes["lat_u"], attributes["lon_u"])
        self.add_node(v, attributes["lat_v"], attributes["lon_v"])
        self.adjacency_list[u].append((v, attributes))

    def get_neighbors(self, u):
        return self.adjacency_list.get(u, [])

    def get_nodes(self):
        return list(self.adjacency_list.keys())

    def load_from_csv(self, csv_path):
        """Load coordinates and edges directly from a CSV file."""
        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                u, v = row["u"], row["v"]
                attrs = {
                    "lat_u": float(row["lat_u"]), "lon_u": float(row["lon_u"]),
                    "lat_v": float(row["lat_v"]), "lon_v": float(row["lon_v"]),
                    "distance_m": float(row["distance_m"]),
                    "speed_kph": float(row["speed_kph"]),
                    "toll": float(row["toll"]),
                    "one_way": int(row["one_way"]),
                    "road_class": row["road_class"],
                    "traffic_factor": 1.0
                }
                # Calculate base travel time in seconds
                speed_mps = attrs["speed_kph"] * 1000.0 / 3600.0
                attrs["base_sec"] = attrs["distance_m"] / speed_mps
                self.add_edge(u, v, attrs)


# =====================================================================
# 3. BFS (BREADTH-FIRST SEARCH)
# =====================================================================
def bfs(graph, src, dst):
    """
    Finds the shortest path from src to dst based on the number of edges (unweighted).
    Useful for unweighted grids or finding routes with the fewest transfers/steps.
    """
    if src not in graph.adjacency_list or dst not in graph.adjacency_list:
        return None, []

    visited = {src}
    queue = deque([src])
    parent = {src: None}
    traversal_order = []

    while queue:
        curr = queue.popleft()
        traversal_order.append(curr)

        if curr == dst:
            break

        for neighbor, _ in graph.get_neighbors(curr):
            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = curr
                queue.append(neighbor)

    # Reconstruct path
    if dst not in parent:
        return None, traversal_order  # No path found

    path = []
    curr = dst
    while curr is not None:
        path.append(curr)
        curr = parent[curr]
    path.reverse()

    return path, traversal_order


# =====================================================================
# 4. DFS (DEPTH-FIRST SEARCH)
# =====================================================================
def dfs(graph, src, dst):
    """
    Traverses the graph using Depth-First Search.
    Does not guarantee the shortest path, but explores as deep as possible.
    """
    if src not in graph.adjacency_list or dst not in graph.adjacency_list:
        return None, []

    visited = set()
    parent = {src: None}
    traversal_order = []
    stack = [src]

    while stack:
        curr = stack.pop()
        
        if curr in visited:
            continue
            
        visited.add(curr)
        traversal_order.append(curr)

        if curr == dst:
            break

        # Push neighbors in reverse order so the first neighbor is popped first
        neighbors = graph.get_neighbors(curr)
        for neighbor, _ in reversed(neighbors):
            if neighbor not in visited:
                parent[neighbor] = curr
                stack.append(neighbor)

    # Reconstruct path
    if dst not in visited:
        return None, traversal_order  # No path found

    path = []
    curr = dst
    while curr is not None:
        path.append(curr)
        curr = parent[curr]
    path.reverse()

    return path, traversal_order


# =====================================================================
# 5. DIJKSTRA'S SHORTEST PATH (CUSTOM MIN-HEAP)
# =====================================================================
def dijkstra(graph, src, dst, cost_fn):
    """
    Computes the shortest path from src to dst using Dijkstra's algorithm.
    Uses our custom MinHeap class for priority queue operations.
    cost_fn is a function that maps edge attributes to a scalar cost.
    """
    if src not in graph.adjacency_list or dst not in graph.adjacency_list:
        return None, float('inf')

    # Distance map: maps node_id -> float('inf')
    distances = {node: float('inf') for node in graph.get_nodes()}
    distances[src] = 0.0

    # Parent map for route reconstruction
    parent = {src: None}
    
    # Priority Queue: stores tuples of (current_shortest_distance, node_id)
    pq = MinHeap()
    pq.insert(0.0, src)
    
    visited = set()

    while not pq.is_empty():
        curr_dist, curr_node = pq.extract_min()
        
        # If we have already visited this node with a shorter path, skip it
        if curr_node in visited:
            continue
        visited.add(curr_node)

        # Early termination
        if curr_node == dst:
            break

        for neighbor, attrs in graph.get_neighbors(curr_node):
            if neighbor in visited:
                continue
                
            edge_cost = cost_fn(attrs)
            new_dist = curr_dist + edge_cost
            
            if new_dist < distances[neighbor]:
                distances[neighbor] = new_dist
                parent[neighbor] = curr_node
                pq.insert(new_dist, neighbor)

    # Reconstruct path
    if distances[dst] == float('inf'):
        return None, float('inf')

    path = []
    curr = dst
    while curr is not None:
        path.append(curr)
        curr = parent[curr]
    path.reverse()

    return path, distances[dst]


# =====================================================================
# 6. A* SEARCH (SPATIAL HEURISTIC)
# =====================================================================
def haversine_distance(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees) in meters.
    """
    # Convert decimal degrees to radians
    r_lat1, r_lon1, r_lat2, r_lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    
    # Haversine formula
    dlat = r_lat2 - r_lat1
    dlon = r_lon2 - r_lon1
    a = math.sin(dlat/2)**2 + math.cos(r_lat1) * math.cos(r_lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    R = 6371000.0  # Radius of earth in meters
    return c * R

def astar_heuristic(graph, n, dst, cost_mode="time"):
    """
    Admissible and consistent spatial heuristic for A* Search.
    Estimates distance/time from node n to dst in a straight line.
    """
    coords_n = graph.node_coordinates.get(n)
    coords_dst = graph.node_coordinates.get(dst)
    
    if not coords_n or not coords_dst:
        return 0.0
        
    dist = haversine_distance(coords_n["lat"], coords_n["lon"], coords_dst["lat"], coords_dst["lon"])
    
    if cost_mode == "distance":
        return dist  # Straight line distance is the shortest possible physical route
    elif cost_mode == "time":
        # Optimistic travel time based on maximum possible speed on primary avenues (70 km/h = 19.44 m/s)
        max_speed_mps = 75.0 * 1000.0 / 3600.0 
        return dist / max_speed_mps
    elif cost_mode == "eco":
        # Eco cost is proportional to distance, we scale optimistically
        return dist * 0.08 * 0.9
    elif cost_mode == "money":
        return 0.0  # Money (tolls) does not correlate with geographic distance (0 is always safe/admissible)
    
    return 0.0

def astar(graph, src, dst, cost_fn, cost_mode="time"):
    """
    Computes the shortest path from src to dst using A* Search.
    Uses custom MinHeap and the Haversine spatial heuristic.
    """
    if src not in graph.adjacency_list or dst not in graph.adjacency_list:
        return None, float('inf')

    # g_score: actual cost from source to node
    g_score = {node: float('inf') for node in graph.get_nodes()}
    g_score[src] = 0.0

    # f_score: g_score + heuristic estimate of cost to destination
    f_score = {node: float('inf') for node in graph.get_nodes()}
    f_score[src] = astar_heuristic(graph, src, dst, cost_mode)

    parent = {src: None}
    pq = MinHeap()
    
    # We store (f_score, node_id) in the priority queue
    pq.insert(f_score[src], src)
    
    visited = set()

    while not pq.is_empty():
        curr_f, curr_node = pq.extract_min()
        
        if curr_node in visited:
            continue
        visited.add(curr_node)

        # Early termination when destination is reached
        if curr_node == dst:
            break

        for neighbor, attrs in graph.get_neighbors(curr_node):
            if neighbor in visited:
                continue
                
            edge_cost = cost_fn(attrs)
            tentative_g = g_score[curr_node] + edge_cost
            
            if tentative_g < g_score[neighbor]:
                parent[neighbor] = curr_node
                g_score[neighbor] = tentative_g
                f_score[neighbor] = tentative_g + astar_heuristic(graph, neighbor, dst, cost_mode)
                pq.insert(f_score[neighbor], neighbor)

    if g_score[dst] == float('inf'):
        return None, float('inf')

    # Reconstruct path
    path = []
    curr = dst
    while curr is not None:
        path.append(curr)
        curr = parent[curr]
    path.reverse()

    return path, g_score[dst]
