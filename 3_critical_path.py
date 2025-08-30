#!/usr/bin/env python3
# flow_dag_tools/3_critical_path.py
"""
Compute the workflow’s critical path (node-+-edge weights).
By default expects the GraphML already annotated by step 2.
"""
import argparse
from pathlib import Path
from dag_utils import load_graph, critical_path

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("annot_graphml", type=Path,
                    help="GraphML that already has exec_time/io_time")
    ap.add_argument("--collapse-files", action="store_true",
                    help="show a task-only view (after semantic checks)")
    args = ap.parse_args()

    G = load_graph(args.annot_graphml)
    # if you really want a task-only DAG:  from dag_utils import collapse_files
    if args.collapse_files:
        from dag_utils import collapse_files;  G = collapse_files(G)

    total, path = critical_path(G)
    print("\nCritical path:")
    for step in path: print("   ", step)
    print(f"\nEnd-to-end time (dummy data): {total:.2f} s")
