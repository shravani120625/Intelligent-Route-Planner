import os
import time
from src.dsa_engine import Graph, bfs, dfs, dijkstra, astar
from src.graph_loader import time_cost, distance_cost, money_cost, eco_cost

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def print_header(title):
    print("=" * 60)
    print(f" {title:^58} ")
    print("=" * 60)

def print_route_summary(path, cost, cost_unit, execution_time):
    if not path:
        print("\n[!] No path found between the selected locations.")
        return
        
    print("\n" + "-" * 40)
    print(" OPTIMIZED ROUTE SUMMARY ")
    print("-" * 40)
    print(f"Route: {' -> '.join(path)}")
    print(f"Total Cost: {cost:.2f} {cost_unit}")
    print(f"Total Nodes: {len(path)}")
    print(f"Algorithm Executed In: {execution_time * 1000:.4f} ms")
    print("-" * 40)

def display_adjacency_list(graph):
    print_header("GRAPH REPRESENTATION: ADJACENCY LIST")
    nodes = sorted(graph.get_nodes())
    for node in nodes:
        print(f"\nNode {node} ({graph.node_coordinates[node]['lat']:.4f}, {graph.node_coordinates[node]['lon']:.4f})")
        neighbors = graph.get_neighbors(node)
        if not neighbors:
            print("  -> (No outgoing roads / Dead end)")
        for neighbor, attrs in neighbors:
            print(f"  -> Connected to {neighbor:5s} | Distance: {attrs['distance_m']:4.0f}m | Speed: {int(attrs['speed_kph']):2d}km/h | Toll: {attrs['toll']:.0f}")
    input("\nPress Enter to return to menu...")

def run_traversal_menu(graph, mode="BFS"):
    print_header(f"RUNNING {mode} TRAVERSAL")
    src = input("Enter Source Node (e.g. N0_0): ").strip()
    dst = input("Enter Destination Node (e.g. N4_4): ").strip()
    
    if src not in graph.adjacency_list or dst not in graph.adjacency_list:
        print("[!] Invalid source or destination node ID.")
        time.sleep(2)
        return
        
    t_start = time.perf_counter()
    if mode == "BFS":
        path, traversal = bfs(graph, src, dst)
    else:
        path, traversal = dfs(graph, src, dst)
    t_end = time.perf_counter()
    
    print("\n" + "-" * 40)
    print(f"{mode} Search Completed")
    print("-" * 40)
    print(f"Traversal Visit Order:\n{' -> '.join(traversal)}")
    print(f"\nResult Path:\n{' -> '.join(path) if path else 'NO PATH FOUND'}")
    print(f"Number of hops: {len(path)-1 if path else 0}")
    print(f"Algorithm Execution Time: {(t_end - t_start) * 1000:.4f} ms")
    print("-" * 40)
    input("\nPress Enter to return to menu...")

def run_dijkstra_menu(graph):
    print_header("DIJKSTRA'S SHORTEST PATH (CUSTOM ENGINE)")
    src = input("Enter Source Node (e.g. N0_0): ").strip()
    dst = input("Enter Destination Node (e.g. N4_4): ").strip()
    
    if src not in graph.adjacency_list or dst not in graph.adjacency_list:
        print("[!] Invalid source or destination node ID.")
        time.sleep(2)
        return
        
    print("\nSelect Routing Objective:")
    print("1. Fastest Route (Minimize Travel Time)")
    print("2. Shortest Route (Minimize Physical Distance)")
    print("3. Cheapest Route (Minimize Toll Gates)")
    print("4. Eco-friendly Route (Minimize Carbon Footprint)")
    choice = input("Enter option (1-4): ").strip()
    
    cost_maps = {
        "1": (time_cost, "seconds", "Fastest (Time-Optimized)"),
        "2": (distance_cost, "meters", "Shortest (Distance-Optimized)"),
        "3": (money_cost, "toll units", "Cheapest (Toll-Optimized)"),
        "4": (eco_cost, "eco units (ml fuel)", "Eco-friendly (Carbon-Optimized)")
    }
    
    if choice not in cost_maps:
        print("[!] Invalid choice. Defaulting to Fastest Route.")
        choice = "1"
        
    cost_fn, unit, desc = cost_maps[choice]
    
    t_start = time.perf_counter()
    path, cost = dijkstra(graph, src, dst, cost_fn)
    t_end = time.perf_counter()
    
    print(f"\n[Dijkstra Search: {desc}]")
    print_route_summary(path, cost, unit, t_end - t_start)
    input("\nPress Enter to return to menu...")

def run_astar_menu(graph):
    print_header("A* SEARCH ROUTING (CUSTOM SPATIAL ENGINE)")
    src = input("Enter Source Node (e.g. N0_0): ").strip()
    dst = input("Enter Destination Node (e.g. N4_4): ").strip()
    
    if src not in graph.adjacency_list or dst not in graph.adjacency_list:
        print("[!] Invalid source or destination node ID.")
        time.sleep(2)
        return
        
    # A* makes sense for geographic distances and times where straight-line distance acts as heuristic
    print("\nSelect Routing Objective:")
    print("1. Fastest Route (Minimize Time with Heuristic)")
    print("2. Shortest Route (Minimize Distance with Heuristic)")
    choice = input("Enter option (1-2): ").strip()
    
    if choice == "2":
        cost_fn, mode_str, unit, desc = distance_cost, "distance", "meters", "Shortest (Distance-Optimized)"
    else:
        cost_fn, mode_str, unit, desc = time_cost, "time", "seconds", "Fastest (Time-Optimized)"
        
    t_start = time.perf_counter()
    path, cost = astar(graph, src, dst, cost_fn, mode_str)
    t_end = time.perf_counter()
    
    print(f"\n[A* Search: {desc}]")
    print_route_summary(path, cost, unit, t_end - t_start)
    input("\nPress Enter to return to menu...")

def run_comparison(graph):
    print_header("ROUTING ALGORITHMS BENCHMARK COMPARISON")
    src = input("Enter Source Node (e.g. N0_0): ").strip()
    dst = input("Enter Destination Node (e.g. N4_4): ").strip()
    
    if src not in graph.adjacency_list or dst not in graph.adjacency_list:
        print("[!] Invalid source or destination node ID.")
        time.sleep(2)
        return
        
    print(f"\nRouting from {src} to {dst} (Objective: Travel Time)...\n")
    print(f"{'Algorithm':<20} | {'Time (ms)':<10} | {'ETA (sec)':<10} | {'Route Hops':<10} | {'Path Result':<20}")
    print("-" * 75)
    
    # 1. BFS
    t_start = time.perf_counter()
    bfs_path, _ = bfs(graph, src, dst)
    t_end = time.perf_counter()
    bfs_exec = (t_end - t_start) * 1000
    if bfs_path:
        bfs_eta = sum(time_cost(graph.adjacency_list[u][i][1]) for u, v in zip(bfs_path[:-1], bfs_path[1:]) 
                      for i, neighbor in enumerate([n for n, _ in graph.adjacency_list[u]]) if neighbor == v)
        bfs_str = f"{bfs_exec:.4f}"
        bfs_eta_str = f"{bfs_eta:.1f}s"
        bfs_hops = str(len(bfs_path) - 1)
        bfs_route = " -> ".join(bfs_path[:3]) + ("..." if len(bfs_path) > 3 else "")
    else:
        bfs_str, bfs_eta_str, bfs_hops, bfs_route = "N/A", "N/A", "N/A", "No path"
        
    # 2. Dijkstra (Time Cost)
    t_start = time.perf_counter()
    dij_path, dij_cost = dijkstra(graph, src, dst, time_cost)
    t_end = time.perf_counter()
    dij_exec = (t_end - t_start) * 1000
    if dij_path:
        dij_eta_str = f"{dij_cost:.1f}s"
        dij_hops = str(len(dij_path) - 1)
        dij_route = " -> ".join(dij_path[:3]) + ("..." if len(dij_path) > 3 else "")
    else:
        dij_str, dij_eta_str, dij_hops, dij_route = "N/A", "N/A", "N/A", "No path"
        
    # 3. A* (Time Cost)
    t_start = time.perf_counter()
    ast_path, ast_cost = astar(graph, src, dst, time_cost, "time")
    t_end = time.perf_counter()
    ast_exec = (t_end - t_start) * 1000
    if ast_path:
        ast_eta_str = f"{ast_cost:.1f}s"
        ast_hops = str(len(ast_path) - 1)
        ast_route = " -> ".join(ast_path[:3]) + ("..." if len(ast_path) > 3 else "")
    else:
        ast_str, ast_eta_str, ast_hops, ast_route = "N/A", "N/A", "N/A", "No path"
        
    print(f"{'BFS (Fewest Hops)':<20} | {bfs_str:<10} | {bfs_eta_str:<10} | {bfs_hops:<10} | {bfs_route:<20}")
    print(f"{'Dijkstra (Time)':<20} | {dij_exec:<10.4f} | {dij_eta_str:<10} | {dij_hops:<10} | {dij_route:<20}")
    print(f"{'A* Search (Time)':<20} | {ast_exec:<10.4f} | {ast_eta_str:<10} | {ast_hops:<10} | {ast_route:<20}")
    
    print("\n* Observe how BFS finds the route with the fewest road segments (hops) but might be slower in ETA.")
    print("* Dijkstra guarantees the absolute fastest travel time path.")
    print("* A* search achieves the same optimal travel time as Dijkstra but explores fewer nodes via geometric heuristics.")
    input("\nPress Enter to return to menu...")

def run_cli():
    # Load graph data
    csv_path = os.path.join("data", "roads.csv")
    if not os.path.exists(csv_path):
        print(f"[!] Error: {csv_path} not found. Run 'python data_builder.py' first.")
        return

    graph = Graph()
    graph.load_from_csv(csv_path)

    while True:
        clear_screen()
        print_header("INTELLIGENT ROUTE PLANNER CLI MENU")
        print("1. View Graph Adjacency List")
        print("2. Run BFS Traversal (Fewest Hops)")
        print("3. Run DFS Traversal (Deep Exploration)")
        print("4. Run Dijkstra Shortest Path (Fastest, Shortest, Cheapest, Eco)")
        print("5. Run A* Search Shortest Path")
        print("6. Run Algorithm Benchmarks & Cost Comparison")
        print("7. Exit")
        
        choice = input("\nEnter option (1-7): ").strip()
        
        if choice == "1":
            display_adjacency_list(graph)
        elif choice == "2":
            run_traversal_menu(graph, "BFS")
        elif choice == "3":
            run_traversal_menu(graph, "DFS")
        elif choice == "4":
            run_dijkstra_menu(graph)
        elif choice == "5":
            run_astar_menu(graph)
        elif choice == "6":
            run_comparison(graph)
        elif choice == "7":
            print("\nExiting. Thank you for using the Intelligent Route Planner!")
            break
        else:
            print("[!] Invalid selection. Try again.")
            time.sleep(1)

if __name__ == "__main__":
    run_cli()
