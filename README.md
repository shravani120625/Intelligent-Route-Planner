# Intelligent Route Planner

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Node Version](https://img.shields.io/badge/node-%3E%3D20.13-green.svg)](https://nodejs.org/)
[![Vite Version](https://img.shields.io/badge/vite-5.x-purple.svg)](https://vite.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110.0%2B-009688.svg?style=flat&logo=FastAPI)](https://fastapi.tiangolo.com/)
[![Tests](https://img.shields.io/badge/tests-6%20passed-brightgreen.svg)](#verification--test-suite)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](#license)

An enterprise-ready, dual-engine route optimization system that models urban road networks as weighted directed graphs. It features a custom **Academic DSA Engine** implemented from scratch (Graph Adjacency List, Binary Min-Heap, BFS, DFS, Dijkstra, A*) and a **Production-Grade Engine** supporting multi-criteria Pareto optimization, real-time traffic adjustments, road closures, and turn-penalty aware routing, complete with a high-performance FastAPI backend and an interactive Leaflet map dashboard.

---

## 📖 Table of Contents
*   [1. Industry Relevance & Problem Statement](#1-industry-relevance--problem-statement)
*   [2. System Architecture & Design Decisions](#2-system-architecture--design-decisions)
*   [3. Algorithmic Core Specifications](#3-algorithmic-core-specifications)
*   [4. Interactive Web & CLI Features](#4-interactive-web--cli-features)
*   [5. Project Directory Structure](#5-project-directory-structure)
*   [6. Installation & Deployment Guide](#6-installation--deployment-guide)
*   [7. API Contract & Developer Reference](#7-api-contract--developer-reference)
*   [8. Verification & Test Suite](#8-verification--test-suite)
*   [9. Production Scalability Roadmap](#9-production-scalability-roadmap)
*   [10. Key Technical Concepts & Design Insights](#10-Key Technical Concepts & Design Insights)

---

## 1. Industry Relevance & Problem Statement

Modern navigation, logistics, and on-demand delivery services (e.g., Google Maps, Uber, Swiggy, Amazon) depend on high-performance routing engines capable of evaluating millions of alternative routes in milliseconds.

The challenges in real-world spatial routing are:
1.  **Multiple Optimization Criteria:** Users rarely optimize for physical distance alone; routes must balance travel time, tolls, fuel efficiency (eco-friendly routing), and road comfort.
2.  **Dynamic Network Topology:** Urban traffic patterns change minute-by-minute, road accidents cause temporary closures, and one-way streets restrict valid maneuvers.
3.  **Turn Constraints:** In real-world intersections, left/right turns or U-turns incur physical delays (turn penalties) and restrictions that standard shortest path algorithms ignore.

This project addresses these challenges by implementing mathematical edge cost functions and modifying the traversal state space, bridging the gap between textbook graph algorithms and real-world maps.

---

## 2. System Architecture & Design Decisions

The application is structured following a decoupled three-tier architecture:

```
                       +---------------------------------------+
                       |       React + Leaflet Frontend        |
                       |  (Vite 5, Glassmorphism Dashboard UI) |
                       +-------------------+---^---------------+
                                           |   | (JSON Stats & GeoJSON Coordinates)
                         POST /route       |   | GET /alternatives
                         GET /nodes        v   |
                       +-------------------+---+---------------+
                       |         FastAPI Routing API           |
                       |      (Uvicorn, Pydantic Schema)       |
                       +-------------------+-------------------+
                                           |
                                           v
                       +---------------------------------------+
                       |        Routing Algorithms Engine      |
                       |                                       |
                       |   [Mode A: Custom Academic DSA]       |
                       |   - Custom Min-Heap / Queue           |
                       |   - Custom Graph & BFS/DFS            |
                       |   - Custom Dijkstra & A* Search       |
                       |                                       |
                       |   [Mode B: Industry Engine]           |
                       |   - NetworkX representations          |
                       |   - Dynamic Traffic & Road Closures   |
                       |   - Turn Penalty state-trackers       |
                       |   - Pareto Alternatives               |
                       +-------------------+-------------------+
                                           |
                                           v
                                   [roads.csv Grid]
```

### Key Design Decisions:
*   **Dual Engine Architecture:** We decouple the core routing logic. [dsa_engine.py](file:///c:/DSA%20EDC/Route%20Planner/src/dsa_engine.py) implements data structures (MinHeap, Graph) from scratch for academic evaluation and coding interview proof. [router.py](file:///c:/DSA%20EDC/Route%20Planner/src/router.py) and [multicriteria.py](file:///c:/DSA%20EDC/Route%20Planner/src/multicriteria.py) integrate library helpers (NetworkX) for fast multi-criteria routing, alternatives generation, and dynamic adjustments.
*   **Thread-Safe Dynamic Graph Modification:** API requests include lists of closed edges or heavy traffic edges. Modifying a shared graph object in place creates race conditions. We resolve this by cloning the master graph (`G.copy()`) in memory for each incoming query, applying dynamic updates, and running the routing calculation in isolation.
*   **Decoupled Frontend-Backend Proxy:** The React frontend uses a Vite proxy config to forward API requests to the FastAPI server, avoiding complex CORS setups in production deployment and simplifying local service configuration.

---

## 3. Algorithmic Core Specifications

### Graph Definition
The road network is represented as a directed graph $G(V, E)$ where:
*   $V$ is the set of intersection nodes containing coordinates (Latitude, Longitude).
*   $E$ is the set of directed edges (roads). Each edge has attributes: $d$ (distance), $s$ (speed limit), $t$ (toll fee), and $road\_class$.

### Cost Metrics
Edge costs are evaluated dynamically based on pluggable functions:
1.  **Travel Time (Seconds):** $C_{time}(e) = \frac{d(e)}{s(e) \cdot (1000/3600)} \cdot traffic\_factor(e)$
2.  **Distance (Meters):** $C_{dist}(e) = d(e)$
3.  **Tolls (Gates count):** $C_{toll}(e) = t(e)$
4.  **Eco-Footprint (ml fuel consumption):** $C_{eco}(e) = d(e) \cdot \text{fuel\_rate} \cdot \text{speed\_factor} \cdot \text{road\_class\_factor}$
5.  **Weighted Sum:** $C_{weighted}(e) = \alpha \cdot C_{time}(e) + \beta \cdot \frac{d(e)}{1000} + \gamma \cdot C_{toll}(e)$

### Search Algorithms
*   **BFS (Breadth-First Search):** Finds unweighted paths (minimum number of hops/junctions) in $O(|V| + |E|)$.
*   **DFS (Depth-First Search):** Explores path branches deeply; useful for topological sort or cycle checking.
*   **Dijkstra:** Standard greedy shortest-path algorithm using our custom binary `MinHeap` in $O((|V| + |E|) \log |V|)$ time.
*   **A\* Search:** Enhances search speed by combining actual cost with an optimistic Haversine straight-line distance heuristic to the destination: $f(n) = g(n) + h(n)$. Guaranteed to be optimal since the heuristic is admissible.
*   **Turn-Penalty Dijkstra:** Computes paths while incorporating intersection delays (e.g., left/right turns). To preserve optimal substructure, search states are modeled as `(current_node, previous_node)`.
*   **Pareto-Optimal Routing:** Generates alternative paths using Yen's algorithm and applies a non-dominated filter to eliminate routes that are strictly inferior in both time and cost.

---

## 4. Interactive Web & CLI Features

The project offers two user interfaces:

### A. Terminal CLI Menu (`python main.py --cli`)
*   Provides a clean ASCII interactive terminal environment.
*   Allows printing the graph's raw Adjacency List representation.
*   Runs BFS, DFS, Dijkstra, and A* on selected nodes, printing visited traversal logs and path hops.
*   Includes a benchmark comparison script detailing exact execution time in milliseconds and resulting paths for each search algorithm.

### B. Interactive Glassmorphic Web Dashboard
*   **OpenStreetMap Integration:** Uses Leaflet maps configured with a custom sleek dark-mode tile layout.
*   **Visual Controls:** Dropdowns to set start/end nodes, pick objectives, and slide alpha/beta/gamma weight parameters.
*   **Simulation Toggles:** Buttons to dynamically apply traffic congestion (drawn in bright red) or road closures (drawn as dashed orange lines) on major routes.
*   **Alternatives Panel:** Compares Pareto-optimal path options dynamically at the bottom, letting the user toggle between alternative routes on the fly.

---

## 5. Project Directory Structure

```
Intelligent-Route-Planner/
│
├── data/                       # Config directory for geographic datasets
│   └── roads.csv               # 5x5 city grid intersection dataset
│
├── src/                        # Routing core and API implementation
│   ├── app.py                  # FastAPI REST endpoints & GeoJSON serializers
│   ├── cli_menu.py             # Interactive terminal interface and benchmarking
│   ├── dsa_engine.py           # Custom MinHeap, Graph representation, BFS, DFS, Dijkstra, A*
│   ├── dynamics.py             # Custom Dijkstra with Turn Penalties, Road Closures, and Traffic
│   ├── graph_loader.py         # CSV parser and edge cost metrics
│   ├── multicriteria.py        # Weighted routing and Pareto-optimal selection
│   ├── router.py               # Spatial calculations wrapper around NetworkX
│   └── test_routing.py         # Automated pytest suites
│
├── frontend/                   # React web application (Vite 5)
│   ├── src/
│   │   ├── App.jsx             # Sidebar dashboard and Leaflet Map interface
│   │   ├── index.css           # Premium glassmorphism dark-theme styles
│   │   └── main.jsx            # React root mount script
│   ├── package.json            # Node project configuration
│   └── vite.config.js          # Port proxy settings for backend communication
│
├── README.md                   # System design and documentation handbook
├── requirements.txt            # Python dependencies (FastAPI, NetworkX, Pytest, Uvicorn)
├── data_builder.py             # Data builder script generating the 5x5 roads.csv
└── main.py                     # Project runner (REST API server or CLI launcher)
```

---

## 6. Installation & Deployment Guide

### Prerequisites
Ensure you have the following installed:
*   Python (version 3.8 or above)
*   Node.js (version 20.13 or above) and npm

### Local Environment Setup

1.  **Clone the Repository:**
    ```bash
    git clone https://github.com/<your-username>/Intelligent-Route-Planner.git
    cd Intelligent-Route-Planner
    ```

2.  **Initialize Python Virtual Environment:**
    ```bash
    # Windows
    python -m venv venv
    venv\Scripts\activate

    # Mac/Linux
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Install Backend Dependencies & Generate Dataset:**
    ```bash
    pip install -r requirements.txt
    python data_builder.py
    ```

4.  **Install Frontend Dependencies:**
    ```bash
    cd frontend
    npm install
    cd ..
    ```

### Launching the Application

*   **Option 1: Start Terminal CLI Menu:**
    ```bash
    python main.py --cli
    ```

*   **Option 2: Run Full-Stack Web App:**
    1.  Start the FastAPI backend:
        ```bash
        python main.py
        ```
        *Backend server starts at `http://localhost:8000`. Swagger API docs can be accessed at `http://localhost:8000/docs`.*
    
    2.  In a separate terminal, start the frontend development server:
        ```bash
        cd frontend
        npm run dev
        ```
        *Vite serves the client dashboard at `http://localhost:5173`.*

---

## 7. API Contract & Developer Reference

FastAPI automatically documents our REST interface. Below are key endpoints:

### 1. Route Optimization Endpoint
*   **Path:** `POST /route`
*   **Request Schema (`RouteReq`):**
    ```json
    {
      "src": "N0_0",
      "dst": "N4_4",
      "objective": "time",
      "alpha": 1.0,
      "beta": 0.2,
      "gamma": 5.0,
      "traffic_edges": [["N2_0", "N2_1"]],
      "close_edges": [["N0_0", "N2_2"]],
      "turn_penalty_sec": 10.0
    }
    ```
*   **Response Schema (GeoJSON compatible):**
    ```json
    {
      "success": true,
      "path": ["N0_0", "N1_0", "N2_0", "N2_1", "N2_2", "N3_2", "N4_2", "N4_3", "N4_4"],
      "eta_sec": 79.5,
      "distance_m": 2400.0,
      "tolls": 0,
      "eco_score": 194.2,
      "geojson": {
        "type": "Feature",
        "geometry": {
          "type": "LineString",
          "coordinates": [[77.5946, 12.9716], [77.5946, 12.9743], ...]
        }
      }
    }
    ```

### 2. Multi-Criteria Alternatives Endpoint
*   **Path:** `GET /alternatives?src=N0_0&dst=N4_4&k=5`
*   **Response Schema:** Returns list of Pareto-optimal routes containing path nodes list, ETA, distance, tolls, and GeoJSON coordinate shapes.

---

## 8. Verification & Test Suite

Correctness is guaranteed using a comprehensive unit testing suite written in `pytest`.
Tests cover graph parser integrity, BFS/DFS traversal bounds, custom Dijkstra vs. A* optimality parity, weighted sum toll avoidance, road closures, and turn penalty delays.

Run automated tests using:
```bash
python -m pytest
```

Output:
```text
============================= test session starts =============================
platform win32 -- Python 3.14.4, pytest-9.0.3, pluggy-1.6.0
rootdir: C:\DSA EDC\Route Planner
plugins: anyio-4.13.0
collected 6 items

src\test_routing.py ......                                               [100%]

============================== 6 passed in 0.33s ==============================
```

---

## 9. Production Scalability Roadmap

Running simple Dijkstra across massive maps (like the entire OpenStreetMap of India, containing over 50 million intersections) is computationally expensive. For enterprise deployment, the following optimizations are required:

1.  **Contraction Hierarchies (CH):** A precomputation phase that orders nodes by importance (e.g. major highways vs. residential alleys) and creates "shortcuts." This reduces routing queries to a bidirectional search on hierarchical levels, achieving sub-millisecond lookups.
2.  **Hub Labeling:** For highly dense metropolitan regions, hub labeling precomputes distances from all nodes to a minimal subset of regional hubs (e.g., highway entry ramps). Routing query is reduced to a set intersection and addition, executing in microseconds.
3.  **Transit Routing (RAPTOR):** In public transportation routing (trains, buses), schedule times make graphs time-dependent. The **Round-Based Public Transit Routing (RAPTOR)** algorithm computes non-dominated arrival times without using traditional graph Dijkstra.
4.  **Turn-Expanded Graphs:** Instead of dynamically evaluating turn penalties on a standard node graph (which is memory-heavy due to custom search states), production systems transform the graph into a *Turn-Expanded Graph* where nodes represent the directed road segments themselves and edges represent intersections. This allows using standard fast Dijkstra search implementations directly.

---

## 10. Key Technical Concepts & Design Insights

This section provides a deep dive into the primary computer science concepts and architectural choices behind the Intelligent Route Planner, serving as a comprehensive technical knowledge base.

### 💡 Concept 1: Spatial Graph Representation (Sparse Networks)
Road networks are mathematically modeled as **directed, sparse graphs**. 
*   **Adjacency List vs. Adjacency Matrix:** In a matrix, memory scales quadratically at $O(|V|^2)$, meaning a network with 10,000 intersections would require storing 100 million entries—mostly zeros. Our engine implements an **Adjacency List** scaling at $O(|V| + |E|)$, which is memory-efficient and optimal for urban grids where the average node degree (connecting edges) is typically $\le 4$.
*   **Neighbor Lookups:** Finding outgoing edges in our adjacency list is $O(\text{deg}(u))$ where $\text{deg}(u) \le 4$, compared to a mandatory row scan of $O(|V|)$ in a matrix.

### 💡 Concept 2: Dijkstra's Greedy Relaxation & Complexity Bounds
Dijkstra's algorithm solves the single-source shortest path problem by iteratively exploring the most cost-efficient unvisited vertex.
*   **Greedy Choice Property:** The engine maintains a set of finalized minimum-distance nodes. In each iteration, it greedily selects the node with the minimum tentative distance.
*   **Time Complexity:** By utilizing our custom binary `MinHeap` to index tentative paths, the lookup and extraction times are restricted to $O(\log |V|)$. Edge relaxations take $O(1)$ amortized updates. The resulting global complexity is bounded at $O((|V| + |E|) \log |V|)$, which easily handles larger networks.

### 💡 Concept 3: Geometric Heuristics & A* Search Admissibility
A* Search optimizes the search space of Dijkstra's algorithm by integrating a geographic heuristic function $h(n)$ indicating the estimated remaining cost to the target.
*   **Heuristic Definition:** We compute $h(n)$ using the **Haversine formula** to measure the straight-line distance between the coordinates of node $n$ and the destination.
*   **Admissibility & Consistency:** For the A* search to guarantee mathematical optimality, the heuristic must be **admissible** (it never overestimates the true remaining cost) and **consistent** ($h(u) \le \text{cost}(u, v) + h(v)$). By dividing the straight-line distance by the maximum speed limit in the network, we obtain an optimistic travel time estimate, ensuring A* expands far fewer nodes than Dijkstra while yielding the exact same optimal route.

### 💡 Concept 4: State-Space Expansions for Turn Constraints
Standard shortest path algorithms evaluate costs based on node states (`distance[v]`). However, real-world turn penalties (e.g. slowing down by 10s to turn left/right at an intersection) violate the optimal substructure assumption if nodes are treated as simple states.
*   **Predecessor State Tracking:** To resolve this, our engine performs a **State-Space Expansion**, redefining search states as a tuple `(current_node, previous_node)`.
*   **Dynamic Bearings:** During edge relaxation, the algorithm parses the coordinate vectors of the incoming transition and outgoing transition. If the direction vectors differ (indicating a turn), the algorithm dynamically injects a turn penalty into the cumulative cost.

### 💡 Concept 5: Thread-Safe Dynamic Constraints
In production-level SaaS web routing, multiple clients request routes concurrently. Mutating a single global graph instance to simulate localized traffic or road closures causes race conditions and data corruption.
*   **Request Isolation:** The backend loads a read-only Master Graph on startup. For every API call, we create a lightweight clone (`G.copy()`), apply traffic scaling factors (multiplying travel times on selected edges), and close blocked streets (removing edges) on the local copy in isolation. This keeps calculations thread-safe.

### 💡 Concept 6: Pareto frontiers & Multi-Objective Trade-offs
In real-world logistics, drivers often trade off speed against cost. A single shortest path under a single metric is rarely sufficient.
*   **Non-Domination Definition:** A route $P_1$ dominates $P_2$ if it is no worse than $P_2$ on all criteria (travel time, distance, tolls) and strictly better on at least one.
*   **Pareto Efficiency:** The engine runs Yen's algorithm to generate the top $k$-shortest simple paths under a base objective. It then filters these candidates, removing dominated paths. The resulting set represents the **Pareto Frontier** of alternative routes, allowing users to choose their preferred trade-off.

### 💡 Concept 7: Binary Heap Structures & Heapify Mechanics
Priority queues are crucial for sorting tentative distances in Dijkstra and A*. Rather than relying on simple linear arrays (which require $O(|V|)$ extraction times), we build a binary **Min-Heap**.
*   **Heap Properties:** A complete binary tree where the key of the parent node is smaller than or equal to its children.
*   **Array Representation:** Indexes are mapped as: Parent $= (i - 1) // 2$, Left child $= 2i + 1$, Right child $= 2i + 2$.
*   **Restoration:** `insert` inserts at the end of the array and bubble ups ($O(\log |V|)$). `extract_min` swaps the root with the last element, pops it, and heapifies down from the root ($O(\log |V|)$).

### 💡 Concept 8: Negative Edge Weights & The Greedy Limitation
Dijkstra's algorithm fails when edge weights are negative.
*   **Greedy Failure:** Dijkstra assumes that once a node is popped from the priority queue, its shortest path is finalized. If negative weights exist, a longer route containing a large negative edge could later reduce the path cost of a finalized node, violating the greedy assumption.
*   **Alternative:** When negative weights are present, the **Bellman-Ford algorithm** (complexity $O(|V| \cdot |E|)$) must be used. Our engine enforces non-negative constraints (distance, travel time, tolls, eco-footprint) to ensure Dijkstra's correctness.

### 💡 Concept 9: Hierarchical Graph Partitioning & Scaling Limits
While $O(|E| \log |V|)$ is fast, running search algorithms on nationwide graphs (e.g. all of India with 50+ million roads) would exhaust CPU cycles and memory.
*   **Contraction Hierarchies (CH):** Precomputes shortcuts between major highway exits, allowing search queries to skip minor residential streets for long-distance routes.
*   **Hub Labeling:** Precomputes node distances to strategic regional hubs, reducing route lookups to rapid database queries.
*   **Multi-Level Dijkstra (MLD):** Partitions maps into regional clusters, using exact search parameters inside a cluster and simplified border-to-border shortcuts between clusters.

### 💡 Concept 10: Eco-Friendly Metric Modeling
Green routing aims to reduce fuel usage and CO2 output. In our graph loader, eco-routing is not modeled as a simple distance function:
*   **Speed Efficiency Curve:** Internal combustion engines are most efficient around 60-80 km/h. Lower speeds (stop-and-go city streets) or high speeds (air resistance) increase fuel consumption.
*   **Road Class Factors:** Primary avenues encourage smooth, continuous travel, while link roads and residential streets require frequent braking. The eco cost dynamically scales edge weights using these speed and class metrics.

---

## License
Distributed under the MIT License. See `LICENSE` for more information.

---

## 👨‍💻 Author
SHRAVANI HANDE 

LINKEDIN LINK : https://www.linkedin.com/in/shravani-hande-a443ab331?utm_source=share_via&utm_content=profile&utm_medium=member_android

GITHUB LINK : https://github.com/shravani120625/Intelligent-Route-Planner.git

