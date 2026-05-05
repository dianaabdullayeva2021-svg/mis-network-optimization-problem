# MIS Network Optimization Project — Cloud Data Center Maximum Flow

## 1. Real-World Problem Context

This project addresses a **Management Information Systems (MIS)** problem in the **Cloud Computing & Data Center Networks** domain.

A cloud service provider operates a **Main Data Center (MainDC)** and a **Backup Data Center (BackupDC)** that together must deliver online services (streaming, SaaS APIs, file storage, etc.) to a regional **Customer Zone**. The traffic does not go directly from a data center to the customer — it has to pass through several **Edge Nodes** (responsible for caching/CDN) and **Aggregators** (regional traffic concentrators). Each physical link in this network has a finite **bandwidth capacity** (in Gbps).

The MIS / IT-management question is:

> *What is the maximum amount of data traffic per second that our cloud infrastructure can deliver to the Customer Zone, and which links are the bottlenecks limiting it?*

It represents a typical capacity-planning decision faced by IT operations and network architects in a real cloud provider, where investment in the right links is what increases service quality.

## 2. Problem Definition

We model the infrastructure as a **directed, capacitated network** and solve the **Maximum Flow Problem**:

- **Sources:** `MainDC`, `BackupDC` (combined via a virtual super-source)
- **Sink:** `CustomerZone`
- **Edge attribute:** `capacity_gbps` — maximum bandwidth of the link
- **Objective:** maximize total flow (Gbps) from the data centers to the Customer Zone, subject to capacity and flow-conservation constraints.

The min-cut of the resulting flow identifies the **bottleneck links**.

## 3. Network Model

Mathematically:

- Let `G = (V, E)` be a directed graph.
- Each edge `(u, v) ∈ E` has capacity `c(u, v) ≥ 0`.
- For every node `v ∈ V \ {s, t}`: `Σ flow(u, v) = Σ flow(v, w)` (flow conservation).
- For every edge: `0 ≤ flow(u, v) ≤ c(u, v)` (capacity constraint).
- Maximize total flow into the sink `t`.

## 4. Nodes and Edges

**Nodes (7 — exceeds the minimum of 6):**

| Node | Role |
|---|---|
| `MainDC` | Primary data center (source) |
| `BackupDC` | Backup data center (source) |
| `EdgeNode_East` | Eastern edge / CDN node |
| `EdgeNode_West` | Western edge / CDN node |
| `Aggregator_North` | Northern regional aggregator |
| `Aggregator_South` | Southern regional aggregator |
| `CustomerZone` | End-customer access zone (sink) |

**Edges (11 — exceeds the minimum of 8):**
Stored in [`data/network_data.csv`](data/network_data.csv). Columns:

| Column | Unit | Meaning |
|---|---|---|
| `source` | — | Origin node of the link |
| `target` | — | Destination node of the link |
| `capacity_gbps` | Gbps | Maximum bandwidth of the physical link |
| `link_type` | — | Technology (e.g. fiber) |
| `description` | — | Human-readable description |

**Assumptions**

1. Traffic is unidirectional from data centers towards customers.
2. Capacities are stable (no link failure during the analyzed window).
3. The CustomerZone can absorb all delivered traffic (no demand cap).
4. Both data centers are equally capable of serving the workload.

## 5. Selected Algorithm

**Maximum Flow** computed with the **Edmonds–Karp** algorithm — a BFS-based variant of Ford–Fulkerson — implemented in `networkx.maximum_flow` and `networkx.minimum_cut`. Time complexity: `O(V · E²)`, which is more than sufficient for networks with tens to hundreds of nodes typical in MIS capacity planning.

A **virtual super-source** is added with infinite-capacity edges to `MainDC` and `BackupDC` so that the multi-source problem is reduced to the standard single-source / single-sink case.

## 6. Python Implementation

The solution is implemented in [`src/solution.py`](src/solution.py) using:

- **NetworkX** — graph modeling and Edmonds-Karp max-flow / min-cut.
- **Pandas** — CSV loading.
- **Matplotlib** — network visualization with utilization labels and bottleneck highlighting.

The graph is created using NetworkX. Nodes represent **data centers, edge nodes, aggregators, and customer zones**. Edges represent **network links**. The capacity value on each edge represents the **maximum bandwidth that can be transmitted through that link**. The maximum-flow algorithm calculates the **highest possible data traffic from the data centers to the customer zone**.

## 7. Results

After running `python src/solution.py`:

- The solver computes the maximum end-to-end throughput from `{MainDC, BackupDC}` to `CustomerZone`.
- A network diagram is saved to [`results/network_visualization.png`](results/network_visualization.png) — each edge is labeled `used / capacity (Gbps)` and bottleneck (saturated min-cut) edges are drawn in **red**.
- A detailed report is saved to [`results/solution_output.txt`](results/solution_output.txt), including the per-link utilization and the list of bottleneck edges.

## 8. Managerial Interpretation

The maximum flow represents the **practical service capacity ceiling** of the current cloud topology. The min-cut edges are the **investment priority list**:

- Upgrading any non-bottleneck link **does not** improve the maximum throughput delivered to customers.
- Upgrading the bottleneck links **directly raises** the cap on customer-facing throughput, improving SLAs and enabling onboarding of new customers without service degradation.
- Links operating well below 100% utilization are healthy redundancy that supports **fail-over scenarios** (e.g. if `MainDC` becomes unavailable, `BackupDC` paths take over).

This converts an abstract graph algorithm into a concrete, money-saving **capital-expenditure recommendation** for the IT department.

## 9. How to Run the Code

```bash
# 1. Clone the repo
git clone https://github.com/<your-username>/mis-network-optimization-project.git
cd mis-network-optimization-project

# 2. (Optional) create a virtual environment
python -m venv venv
source venv/bin/activate     # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the solver
python src/solution.py

# 5. (Optional) explore interactively
jupyter notebook notebooks/analysis.ipynb
```

Outputs are written to the `results/` directory.

## 10. References

See [`references/references.md`](references/references.md) for the full bibliography (NetworkX docs, Ahuja–Magnanti–Orlin *Network Flows*, Cormen et al. *Introduction to Algorithms*, etc.).
