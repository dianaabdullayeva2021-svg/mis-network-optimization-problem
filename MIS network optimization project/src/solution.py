"""
MIS Network Optimization Project
================================
Problem: Maximum Flow Optimization in a Cloud Computing Data Center Network

Context:
A cloud service provider operates a Main Data Center (MainDC) and a Backup
Data Center (BackupDC). User traffic must be delivered to a CustomerZone
through a chain of Edge Nodes and Aggregators. Each network link has a
maximum bandwidth (capacity in Gbps). Management wants to know the highest
possible data throughput from the cloud infrastructure to the end customers
in order to plan capacity, identify bottlenecks, and make investment
decisions.

This script:
    1) Loads the network from a CSV file.
    2) Builds a directed graph with NetworkX.
    3) Computes the maximum flow from a virtual super-source (representing
       both data centers) to the CustomerZone using the
       Edmonds-Karp algorithm.
    4) Identifies the bottleneck (minimum cut) edges.
    5) Saves a network visualization and a textual results report.
"""

import os
import csv
import networkx as nx
import matplotlib.pyplot as plt
import pandas as pd

# -------------------------------------------------------------------
# 1. Paths
# -------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_FILE = os.path.join(BASE_DIR, "data", "network_data.csv")
RESULTS_DIR = os.path.join(BASE_DIR, "results")
VIZ_FILE = os.path.join(RESULTS_DIR, "network_visualization.png")
OUTPUT_FILE = os.path.join(RESULTS_DIR, "solution_output.txt")

os.makedirs(RESULTS_DIR, exist_ok=True)


# -------------------------------------------------------------------
# 2. Load data and build graph
# -------------------------------------------------------------------
def load_network(csv_path: str) -> nx.DiGraph:
    """Load edges from CSV and build a directed graph with capacities."""
    G = nx.DiGraph()
    df = pd.read_csv(csv_path)
    for _, row in df.iterrows():
        G.add_edge(
            row["source"],
            row["target"],
            capacity=float(row["capacity_gbps"]),
            link_type=row["link_type"],
            description=row["description"],
        )
    return G


# -------------------------------------------------------------------
# 3. Solve the maximum flow problem
# -------------------------------------------------------------------
def solve_max_flow(G: nx.DiGraph, sources, sink: str):
    """
    Add a virtual super-source connected to the real sources with
    infinite capacity, then run Edmonds-Karp from super-source to sink.
    """
    G_aug = G.copy()
    SUPER_SRC = "SuperSource"
    for s in sources:
        # 'infinite' capacity = sum of outgoing capacities of s
        cap = sum(d["capacity"] for _, _, d in G.out_edges(s, data=True))
        G_aug.add_edge(SUPER_SRC, s, capacity=cap, link_type="virtual",
                       description="Virtual aggregation link")

    flow_value, flow_dict = nx.maximum_flow(
        G_aug, SUPER_SRC, sink, flow_func=nx.algorithms.flow.edmonds_karp
    )

    cut_value, partition = nx.minimum_cut(
        G_aug, SUPER_SRC, sink, flow_func=nx.algorithms.flow.edmonds_karp
    )
    reachable, non_reachable = partition

    # Bottleneck edges = saturated edges crossing the min-cut
    bottleneck_edges = []
    for u in reachable:
        for v in G_aug.successors(u):
            if v in non_reachable:
                if u != SUPER_SRC:  # ignore virtual edges
                    bottleneck_edges.append(
                        (u, v, G_aug[u][v]["capacity"])
                    )

    return flow_value, flow_dict, bottleneck_edges


# -------------------------------------------------------------------
# 4. Visualization
# -------------------------------------------------------------------
def visualize(G: nx.DiGraph, flow_dict: dict, bottleneck_edges, save_path: str):
    """Draw the network with capacities and used flow, highlight bottlenecks."""
    plt.figure(figsize=(13, 8))

    # Manual layered layout for clarity
    pos = {
        "MainDC":           (0, 2),
        "BackupDC":         (0, 0),
        "EdgeNode_East":    (2, 2.5),
        "EdgeNode_West":    (2, -0.5),
        "Aggregator_North": (4, 2),
        "Aggregator_South": (4, 0),
        "CustomerZone":     (6, 1),
    }

    # Node colors per role
    node_colors = []
    for n in G.nodes():
        if "DC" in n:
            node_colors.append("#E76F51")           # data centers
        elif "Edge" in n:
            node_colors.append("#F4A261")           # edge nodes
        elif "Aggregator" in n:
            node_colors.append("#2A9D8F")           # aggregators
        elif "Customer" in n:
            node_colors.append("#264653")           # customer zone
        else:
            node_colors.append("#999999")

    nx.draw_networkx_nodes(G, pos, node_size=2400,
                           node_color=node_colors, edgecolors="black")
    nx.draw_networkx_labels(G, pos, font_size=9,
                            font_color="white", font_weight="bold")

    bottleneck_set = {(u, v) for u, v, _ in bottleneck_edges}

    edge_colors, widths, labels = [], [], {}
    for u, v, d in G.edges(data=True):
        used = flow_dict.get(u, {}).get(v, 0)
        cap = d["capacity"]
        labels[(u, v)] = f"{used:.0f}/{cap:.0f}"
        if (u, v) in bottleneck_set:
            edge_colors.append("red")
            widths.append(3.0)
        elif used > 0:
            edge_colors.append("#1d3557")
            widths.append(2.0)
        else:
            edge_colors.append("#bbbbbb")
            widths.append(1.0)

    nx.draw_networkx_edges(G, pos, edge_color=edge_colors, width=widths,
                           arrows=True, arrowsize=18,
                           connectionstyle="arc3,rad=0.05")
    nx.draw_networkx_edge_labels(G, pos, edge_labels=labels, font_size=8)

    plt.title(
        "Cloud Data Center Network – Maximum Flow Solution\n"
        "Edge labels = used / capacity (Gbps). Red = bottleneck (min-cut).",
        fontsize=12,
    )
    plt.axis("off")
    plt.tight_layout()
    plt.savefig(save_path, dpi=160, bbox_inches="tight")
    plt.close()


# -------------------------------------------------------------------
# 5. Save textual report
# -------------------------------------------------------------------
def write_report(G, flow_value, flow_dict, bottleneck_edges, path):
    lines = []
    lines.append("=" * 70)
    lines.append("MIS NETWORK OPTIMIZATION – SOLUTION REPORT")
    lines.append("Problem type: MAXIMUM FLOW")
    lines.append("Context     : Cloud Data Center -> CustomerZone bandwidth")
    lines.append("Algorithm   : Edmonds-Karp (NetworkX)")
    lines.append("=" * 70)
    lines.append("")
    lines.append(f"Number of nodes : {G.number_of_nodes()}")
    lines.append(f"Number of edges : {G.number_of_edges()}")
    lines.append("")
    lines.append(f"MAXIMUM FLOW from {{MainDC, BackupDC}} to CustomerZone "
                 f"= {flow_value:.2f} Gbps")
    lines.append("")
    lines.append("Flow on each link (used / capacity, Gbps):")
    lines.append("-" * 70)
    for u, v, d in G.edges(data=True):
        used = flow_dict.get(u, {}).get(v, 0)
        utilization = (used / d["capacity"]) * 100 if d["capacity"] else 0
        lines.append(f"  {u:>18s} -> {v:<18s}  "
                     f"{used:6.2f} / {d['capacity']:6.2f}  "
                     f"({utilization:5.1f}% used)")
    lines.append("")
    lines.append("Bottleneck (saturated min-cut) edges:")
    lines.append("-" * 70)
    if bottleneck_edges:
        for u, v, cap in bottleneck_edges:
            lines.append(f"  {u} -> {v}  (capacity {cap:.2f} Gbps)")
    else:
        lines.append("  No bottleneck edges identified.")
    lines.append("")
    lines.append("MANAGERIAL INTERPRETATION")
    lines.append("-" * 70)
    lines.append(
        "The total maximum bandwidth that the cloud infrastructure can\n"
        "deliver to the CustomerZone is limited by the saturated links\n"
        "highlighted above. Investing in upgrading these specific links\n"
        "will yield the largest improvement in end-to-end throughput.\n"
        "Non-saturated links indicate spare capacity that can be reserved\n"
        "for failover, traffic spikes, or future customer growth."
    )
    with open(path, "w") as f:
        f.write("\n".join(lines))


# -------------------------------------------------------------------
# 6. Main
# -------------------------------------------------------------------
def main():
    G = load_network(DATA_FILE)
    sources = ["MainDC", "BackupDC"]
    sink = "CustomerZone"

    flow_value, flow_dict, bottlenecks = solve_max_flow(G, sources, sink)

    visualize(G, flow_dict, bottlenecks, VIZ_FILE)
    write_report(G, flow_value, flow_dict, bottlenecks, OUTPUT_FILE)

    print(f"Maximum flow from data centers to CustomerZone: "
          f"{flow_value:.2f} Gbps")
    print(f"Visualization saved to : {VIZ_FILE}")
    print(f"Text report saved to   : {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
