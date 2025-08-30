#!/usr/bin/env python3

import argparse
import networkx as nx
import matplotlib.pyplot as plt
import numpy as np

def annotate_and_draw(graphml_path, figsize=(12,12), font_size=8):
    # 1. Load graph
    G = nx.read_graphml(graphml_path)
    # Ensure directedness
    if not G.is_directed():
        G = G.to_directed()

    # 2. Compute positions (try Graphviz's dot for DAGs)
    try:
        pos = nx.nx_agraph.graphviz_layout(G, prog='dot')
    except (ImportError, nx.NetworkXException):
        pos = nx.spring_layout(G, seed=42)

    # 3. Build labels: "node_id\nkey1:val1\nkey2:val2\n..."
    labels = {}
    for node, attrs in G.nodes(data=True):
        lines = [str(node)]
        for k, v in attrs.items():
            # unwrap numpy scalar if needed
            if isinstance(v, np.generic):
                v = v.item()
            lines.append(f"{k}:{v}")
        labels[node] = "\n".join(lines)

    # 4. Draw
    plt.figure(figsize=figsize)
    nx.draw(
        G,
        pos,
        with_labels=False,
        arrows=True,
        node_size=3000,
        node_color='lightblue',
        linewidths=1,
        arrowstyle='->',
        arrowsize=12
    )
    nx.draw_networkx_labels(
        G,
        pos,
        labels=labels,
        font_size=font_size,
        verticalalignment='center',
        horizontalalignment='center'
    )
    plt.axis('off')
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Visualize a GraphML as a DAG with full node annotations."
    )
    parser.add_argument(
        "graphml_file",
        help="Path to your .graphml file"
    )
    parser.add_argument(
        "--figsize",
        nargs=2,
        type=float,
        default=(12,12),
        help="Figure size (width height)"
    )
    parser.add_argument(
        "--fontsize",
        type=int,
        default=8,
        help="Font size for node labels"
    )
    args = parser.parse_args()

    annotate_and_draw(
        args.graphml_file,
        figsize=tuple(args.figsize),
        font_size=args.fontsize
    )
