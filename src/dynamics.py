import heapq

def apply_traffic(G, where_fn=lambda u, v, attrs: True, factor=1.5):
    """
    Apply a traffic congestion factor to a subset of edges.
    factor = 1.5 means travel times are increased by 50%.
    """
    for u, v, attrs in G.edges(data=True):
        if where_fn(u, v, attrs):
            attrs["traffic_factor"] = factor

def close_road(G, edge_uv):
    """
    Simulate a road closure by removing a directed edge from the graph.
    """
    u, v = edge_uv
    if G.has_edge(u, v):
        G.remove_edge(u, v)
    else:
        raise ValueError(f"Edge {u} -> {v} does not exist in the graph.")

def route_with_turn_penalties(G, src, dst, base_cost_fn, turn_penalty_sec=10.0):
    """
    Shortest path routing considering intersection turn penalties.
    To model turn penalties, the search state must track both the (node, prev_node).
    This prevents cheating by treating turns as zero-cost.
    
    A turn is detected when:
      - We transition from (prev_node -> curr_node) to (curr_node -> neighbor)
      - The direction/bearing changes or we transition between different road classes.
      - For simplicity: we apply a penalty if there is a direction shift (different street names or classes).
        In our grid, moving straight (e.g. N0_0 -> N0_1 -> N0_2) is zero turn penalty,
        but changing direction (e.g. N0_0 -> N0_1 -> N1_1) incurs a turn penalty.
    """
    # Priority queue stores: (cumulative_cost, curr_node, prev_node)
    pq = [(0.0, src, None)]
    
    # seen tracks the minimum cost to reach (curr_node, prev_node)
    seen = {}
    
    # parent tracks the optimal path: key = (curr_node, prev_node) -> value = (prev_node, grand_parent_node)
    parent = {}

    while pq:
        cost, node, prev = heapq.heappop(pq)
        
        state_key = (node, prev)
        if state_key in seen and cost >= seen[state_key]:
            continue
        seen[state_key] = cost
        
        # Target reached
        if node == dst:
            # Reconstruct the path from back to front
            path = [node]
            curr_state = (node, prev)
            while curr_state in parent:
                prev_node, grand_prev = parent[curr_state]
                path.append(prev_node)
                curr_state = (prev_node, grand_prev)
            path.reverse()
            return path, cost

        for _, neighbor, attrs in G.out_edges(node, data=True):
            edge_cost = base_cost_fn(attrs)
            
            # Check for a turn penalty
            turn_penalty = 0.0
            if prev is not None and prev != node:
                # In our synthetic grid, nodes are named N{row}_{col}.
                # We can detect a turn if the coordinate delta changes direction.
                # For example: moving horizontally then vertically, or vice versa.
                
                # Check horizontal/vertical alignment
                try:
                    # Parse rows and cols
                    # Format: N<row>_<col>
                    prev_parts = prev.replace("N", "").split("_")
                    node_parts = node.replace("N", "").split("_")
                    neigh_parts = neighbor.replace("N", "").split("_")
                    
                    prev_r, prev_c = int(prev_parts[0]), int(prev_parts[1])
                    curr_r, curr_c = int(node_parts[0]), int(node_parts[1])
                    neigh_r, neigh_c = int(neigh_parts[0]), int(neigh_parts[1])
                    
                    delta_r1, delta_c1 = curr_r - prev_r, curr_c - prev_c
                    delta_r2, delta_c2 = neigh_r - curr_r, neigh_c - curr_c
                    
                    # If direction vector changes, apply turn penalty (e.g., turning at intersection)
                    if (delta_r1 != delta_r2) or (delta_c1 != delta_c2):
                        turn_penalty = turn_penalty_sec
                except (ValueError, IndexError):
                    # Fallback in case node names don't match grid pattern
                    turn_penalty = turn_penalty_sec

            new_cost = cost + edge_cost + turn_penalty
            neighbor_state = (neighbor, node)
            
            if neighbor_state not in seen or new_cost < seen[neighbor_state]:
                heapq.heappush(pq, (new_cost, neighbor, node))
                parent[neighbor_state] = (node, prev)

    raise ValueError(f"No path found from {src} to {dst} with turn penalties.")
