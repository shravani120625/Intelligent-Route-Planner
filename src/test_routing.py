import os
import pytest
import networkx as nx

from src.graph_loader import load_graph, time_cost, distance_cost, money_cost
from src.dsa_engine import Graph, bfs, dfs, dijkstra, astar
from src.router import shortest_path, path_cost
from src.multicriteria import route_weighted
from src.dynamics import close_road, apply_traffic, route_with_turn_penalties

# --- Setup Fixtures ---

@pytest.fixture
def base_graph_path():
    # Make sure dataset exists
    path = os.path.join("data", "roads.csv")
    if not os.path.exists(path):
        from data_builder import write_grid
        write_grid()
    return path

@pytest.fixture
def nx_graph(base_graph_path):
    return load_graph(base_graph_path)

@pytest.fixture
def custom_graph(base_graph_path):
    g = Graph()
    g.load_from_csv(base_graph_path)
    return g

# --- Test Cases ---

def test_graph_loading(nx_graph, custom_graph):
    # Check that both graphs have loaded the same nodes
    nx_nodes = set(nx_graph.nodes())
    custom_nodes = set(custom_graph.get_nodes())
    assert nx_nodes == custom_nodes
    assert len(nx_nodes) == 25  # 5x5 grid = 25 intersections
    
    # Check that custom graph has adjacency lists populated
    for node in custom_nodes:
        assert len(custom_graph.get_neighbors(node)) >= 1

def test_bfs_dfs_paths(custom_graph):
    src, dst = "N0_0", "N4_4"
    bfs_path, bfs_traversal = bfs(custom_graph, src, dst)
    dfs_path, dfs_traversal = dfs(custom_graph, src, dst)
    
    assert bfs_path is not None
    assert dfs_path is not None
    
    assert bfs_path[0] == src
    assert bfs_path[-1] == dst
    assert dfs_path[0] == src
    assert dfs_path[-1] == dst
    
    # BFS should find the shortest hop path (minimum edges)
    # The diagonal shortcut (N0_0 -> N2_2 -> N4_4) is 2 hops
    assert len(bfs_path) - 1 == 2  

def test_dijkstra_vs_astar_optimality(custom_graph):
    src, dst = "N0_0", "N4_4"
    
    # Run custom Dijkstra (Fastest - Time Cost)
    dij_path, dij_cost = dijkstra(custom_graph, src, dst, time_cost)
    
    # Run custom A* (Fastest - Time Cost)
    ast_path, ast_cost = astar(custom_graph, src, dst, time_cost, "time")
    
    assert dij_path == ast_path
    assert dij_cost == pytest.approx(ast_cost, abs=1e-2)
    assert dij_cost > 0.0

def test_weighted_routing(nx_graph):
    src, dst = "N0_0", "N4_4"
    
    # Case A: Heavy weight on time (alpha=1.0, beta=0.0, gamma=0.0) -> should prefer the toll avenue if fast
    path_fast = route_weighted(nx_graph, src, dst, a=1.0, b=0.0, c=0.0)
    
    # Case B: Heavy penalty on tolls (alpha=1.0, beta=0.0, gamma=50.0) -> should avoid the toll avenue
    path_no_toll = route_weighted(nx_graph, src, dst, a=1.0, b=0.0, c=50.0)
    
    toll_cost_fast = sum(nx_graph[u][v]["toll"] for u, v in zip(path_fast[:-1], path_fast[1:]))
    toll_cost_no_toll = sum(nx_graph[u][v]["toll"] for u, v in zip(path_no_toll[:-1], path_no_toll[1:]))
    
    # Path B should have fewer toll gates than Path A
    assert toll_cost_no_toll <= toll_cost_fast

def test_road_closures(nx_graph):
    src, dst = "N0_0", "N2_2"
    
    # Get original shortest path
    original_path = nx.shortest_path(nx_graph, src, dst, weight=lambda u,v,a: time_cost(a))
    
    # Simulate closing a road segment on the original path
    closing_edge = (original_path[0], original_path[1])
    H = nx_graph.copy()
    close_road(H, closing_edge)
    
    # Recalculate path
    new_path = nx.shortest_path(H, src, dst, weight=lambda u,v,a: time_cost(a))
    
    assert closing_edge not in list(zip(new_path[:-1], new_path[1:]))
    assert new_path != original_path

def test_turn_penalties(nx_graph):
    src, dst = "N0_0", "N2_2"
    
    # Find route with turn penalty = 0.0
    path_no_penalty, cost_no_penalty = route_with_turn_penalties(nx_graph, src, dst, time_cost, turn_penalty_sec=0.0)
    
    # Find route with heavy turn penalty = 60.0s (encourages staying straight on primary avenue or highways)
    path_with_penalty, cost_with_penalty = route_with_turn_penalties(nx_graph, src, dst, time_cost, turn_penalty_sec=60.0)
    
    assert cost_with_penalty >= cost_no_penalty
