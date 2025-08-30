#!/usr/bin/env python3
# flow_dag_tools/2_add_dummy_times.py
"""
Attach dummy exec_time (nodes) and io_time (edges) so that
later scripts can do critical-path analysis without real traces.
"""
import argparse
from pathlib import Path
import networkx as nx
from dag_utils import (load_graph, add_dummy_exec_times,
                       add_dummy_edge_times, check_fan_semantics)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("graphml", type=Path)
    ap.add_argument("-o", "--out-graphml", type=Path,
                    default=Path("annotated.graphml"),
                    help="GraphML copy that now carries dummy times")
    args = ap.parse_args()

    G = load_graph(args.graphml)
    check_fan_semantics(G)

    add_dummy_exec_times(G, seed=42)
    add_dummy_edge_times(G, seed=99)

    # show a glimpse of what was added
    some_nodes = list(G.nodes)[:6]
    print("\nSample node exec_time:")
    for n in some_nodes:
        print(f"  {n:25}  {G.nodes[n]['exec_time']} s")

    some_edges = list(G.edges)[:6]
    print("\nSample edge io_time:")
    for u,v in some_edges:
        print(f"  {u:25} → {v:25}  {G.edges[u,v]['io_time']:.2f} s")

    nx.write_graphml(G, args.out_graphml)
    print(f"\nAnnotated file written to {args.out_graphml}")
