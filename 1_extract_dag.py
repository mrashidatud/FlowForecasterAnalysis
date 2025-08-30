#!/usr/bin/env python3
# flow_dag_tools/1_extract_dag.py
"""
Load a FlowForecaster GraphML, verify fan-in/out metadata,
and (optionally) dump an adjacency-list JSON for inspection.
"""
import json, argparse
from pathlib import Path
import networkx as nx
from dag_utils import load_graph, check_fan_semantics

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("graphml", type=Path)
    ap.add_argument("-o", "--out-json", type=Path,
                    help="write adjacency list of TASK+FILE vertices")
    args = ap.parse_args()

    G = load_graph(args.graphml)
    print(f"Loaded graph with {G.number_of_nodes()} vertices "
          f"and {G.number_of_edges()} edges.")
    check_fan_semantics(G)          # prints warnings, keeps the graph

    # quick human view – first 10 edges
    print("\nSample edges (u → v [type]):")
    for i,(u,v,d) in enumerate(G.edges(data=True)):
        if i==10: break
        print(f"  {u:25} → {v:25} ({d.get('type','?')})")

    if args.out_json:
        with args.out_json.open("w") as fp:
            json.dump(nx.to_dict_of_lists(G), fp, indent=2)
        print(f"Adjacency list saved to {args.out_json}")
