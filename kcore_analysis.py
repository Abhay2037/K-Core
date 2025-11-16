#!/usr/bin/env python3
"""
kcore_analysis.py
Download SNAP Twitter dataset (or use Pokec), compute k-core decomposition,
run influence and resilience experiments, and save visualizations.

Usage:
    python3 kcore_analysis.py --dataset twitter
    python3 kcore_analysis.py --dataset pokec
"""

import os
import argparse
import gzip
import shutil
import csv
import random
from collections import Counter
from tqdm import tqdm

import networkx as nx
import pandas as pd
import matplotlib.pyplot as plt

# Do not use seaborn per instructions; matplotlib only.
# For performance on Pokec, use igraph if available:
try:
    import igraph as ig
    HAS_IGRAPH = True
except Exception:
    HAS_IGRAPH = False

import requests

SNAP_URLS = {
    "twitter": "https://snap.stanford.edu/data/twitter_combined.txt.gz",
    # Pokec relationships file (if you want to use Pokec):
    "pokec": "https://snap.stanford.edu/data/soc-pokec-relationships.txt.gz"
}

def download_file(url, out_path):
    if os.path.exists(out_path):
        print(f"[+] Already downloaded: {out_path}")
        return out_path
    print("[*] Downloading:", url)
    r = requests.get(url, stream=True)
    r.raise_for_status()
    tmp = out_path + ".part"
    with open(tmp, "wb") as f:
        for chunk in r.iter_content(chunk_size=1024*1024):
            if chunk:
                f.write(chunk)
    os.rename(tmp, out_path)
    print("[+] Download complete:", out_path)
    return out_path

def gunzip_if_needed(gz_path, out_path=None):
    if not gz_path.endswith(".gz"):
        return gz_path
    if out_path is None:
        out_path = gz_path[:-3]
    if os.path.exists(out_path):
        print("[+] Already extracted:", out_path)
        return out_path
    print("[*] Extracting:", gz_path)
    with gzip.open(gz_path, "rb") as f_in:
        with open(out_path, "wb") as f_out:
            shutil.copyfileobj(f_in, f_out)
    print("[+] Extracted to:", out_path)
    return out_path

def load_graph_networkx(edgefile_path, directed=False, nodetype=int, verbose=True):
    """Load an edge-list into NetworkX; remove self-loops, isolate nodes optionally"""
    if verbose:
        print("[*] Loading edge list into NetworkX:", edgefile_path)
    if directed:
        G = nx.read_edgelist(edgefile_path, create_using=nx.DiGraph(), nodetype=nodetype)
    else:
        G = nx.read_edgelist(edgefile_path, create_using=nx.Graph(), nodetype=nodetype)
    # Clean
    selfloops = list(nx.selfloop_edges(G))
    if selfloops:
        G.remove_edges_from(selfloops)
    if verbose:
        print(f"[+] Loaded graph: nodes={G.number_of_nodes()}, edges={G.number_of_edges()}")
    return G

def compute_k_core(G):
    print("[*] Computing core_number (k-core decomposition)...")
    core_numbers = nx.core_number(G)
    max_core = max(core_numbers.values())
    print(f"[+] Max coreness (k_max) = {max_core}")
    return core_numbers, max_core

def compute_pagerank(G, alpha=0.85, max_iter=100):
    print("[*] Computing PageRank (power iteration)...")
    pr = nx.pagerank(G, alpha=alpha, max_iter=max_iter)
    return pr

def save_node_table(core_numbers, pr, G, out_csv="node_coreness.csv"):
    print(f"[*] Saving node coreness+pagerank to {out_csv}")
    rows = []
    for n, c in core_numbers.items():
        rows.append((n, c, G.degree(n), pr.get(n, 0.0)))
    df = pd.DataFrame(rows, columns=["node", "coreness", "degree", "pagerank"])
    df.sort_values(["coreness", "pagerank"], ascending=[False, False], inplace=True)
    df.to_csv(out_csv, index=False)
    print("[+] Saved nodes:", out_csv)
    return df

def extract_kcore_subgraph(G, k):
    print(f"[*] Extracting k-core subgraph for k={k}")
    return nx.k_core(G, k=k)

def plot_kcore_histogram(core_numbers, out="kcore_hist.png"):
    print("[*] Plotting k-core distribution...")
    vals = list(core_numbers.values())
    max_k = max(vals)
    plt.figure(figsize=(8,5))
    plt.hist(vals, bins=range(1, max_k+2))
    plt.title("K-core (coreness) distribution")
    plt.xlabel("k (coreness)")
    plt.ylabel("Number of nodes")
    plt.tight_layout()
    plt.savefig(out, dpi=200)
    plt.close()
    print("[+] Saved k-core histogram:", out)

def resilience_simulation(G, core_numbers, fractions=[0.01, 0.02, 0.05, 0.1, 0.2], target_method="by_coreness", runs=5, out="resilience_plot.png"):
    """
    Simulate node removals and plot size of largest connected component vs fraction removed.
    target_method: 'random', 'by_degree', 'by_coreness', 'by_pagerank' (pagerank optional)
    """
    n = G.number_of_nodes()
    initial_nodes = list(G.nodes())
    results = {"fraction": [], "random": [], "targeted": []}

    # Precompute ordered lists
    deg_sorted = sorted(G.degree(), key=lambda x: x[1], reverse=True)
    deg_nodes = [u for u,_ in deg_sorted]
    coreness_sorted = sorted(core_numbers.items(), key=lambda x: x[1], reverse=True)
    coreness_nodes = [u for u,_ in coreness_sorted]

    for frac in fractions:
        k = int(frac * n)
        # random
        lc_random = []
        for _ in range(runs):
            sample = random.sample(initial_nodes, k)
            H = G.copy()
            H.remove_nodes_from(sample)
            if H.number_of_nodes() == 0:
                lc_random.append(0)
            else:
                lc_random.append(len(max(nx.connected_components(H), key=len)))
        # targeted (coreness)
        sample_t = coreness_nodes[:k] if target_method=="by_coreness" else deg_nodes[:k]
        Ht = G.copy()
        Ht.remove_nodes_from(sample_t)
        if Ht.number_of_nodes() == 0:
            lc_targeted = 0
        else:
            lc_targeted = len(max(nx.connected_components(Ht), key=len))

        results["fraction"].append(frac)
        results["random"].append(sum(lc_random)/len(lc_random))
        results["targeted"].append(lc_targeted)

    # Plot
    print("[*] Plotting resilience results...")
    plt.figure(figsize=(8,5))
    plt.plot(results["fraction"], [x/n for x in results["random"]], marker='o', label='Random removal (avg LCC fraction)')
    plt.plot(results["fraction"], [x/n for x in results["targeted"]], marker='o', label='Targeted removal (coreness)')
    plt.xlabel("Fraction of nodes removed")
    plt.ylabel("Largest Connected Component (fraction)")
    plt.title("Resilience: random vs targeted removal")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(out, dpi=200)
    plt.close()
    print("[+] Saved resilience plot:", out)
    return results

def visualize_influential_subgraph(G, core_numbers, pagerank, topk=50, out="influential_nodes.png"):
    """
    Visualize top-K influential nodes (by coreness + pagerank) as a subgraph.
    We will collect topk nodes from coreness and pagerank union, take induced subgraph, layout and draw.
    """
    print(f"[*] Visualizing top {topk} influential nodes (coreness U pagerank)")
    top_cor = sorted(core_numbers.items(), key=lambda x: x[1], reverse=True)[:topk]
    top_pr = sorted(pagerank.items(), key=lambda x: x[1], reverse=True)[:topk]
    top_nodes = set([u for u,_ in top_cor] + [u for u,_ in top_pr])
    sub = G.subgraph(top_nodes).copy()
    # Use spring layout for small subgraph
    print(f"[+] Subgraph nodes: {sub.number_of_nodes()}, edges: {sub.number_of_edges()}")
    if sub.number_of_nodes() == 0:
        print("[!] Subgraph empty. Nothing to draw.")
        return
    # compute sizes and color mapping
    sizes = []
    colors = []
    max_core = max(core_numbers.values())
    for n in sub.nodes():
        sizes.append(100 + 400 * core_numbers.get(n, 0) / (max_core if max_core>0 else 1))
        colors.append(core_numbers.get(n, 0))
    pos = nx.spring_layout(sub, seed=42, k=0.5)
    plt.figure(figsize=(10,8))
    nodes = nx.draw_networkx_nodes(sub, pos, node_size=sizes, cmap=plt.cm.viridis, node_color=colors)
    nx.draw_networkx_edges(sub, pos, alpha=0.6)
    labels = {n: str(n) for n in sub.nodes()}
    nx.draw_networkx_labels(sub, pos, labels, font_size=8)
    plt.title("Influential Nodes (top by coreness & PageRank) — node size ~ coreness")
    plt.colorbar(nodes, label='coreness (k)')
    plt.axis('off')
    plt.tight_layout()
    plt.savefig(out, dpi=200)
    plt.close()
    print("[+] Saved influential nodes visualization:", out)

def main(args):
    dataset = args.dataset.lower()
    assert dataset in ("twitter", "pokec"), "dataset must be 'twitter' or 'pokec'"

    # paths
    data_dir = "data"
    os.makedirs(data_dir, exist_ok=True)

    gz_path = os.path.join(data_dir, f"{dataset}.txt.gz")
    raw_path = os.path.join(data_dir, f"{dataset}.txt")

    if dataset not in SNAP_URLS:
        raise ValueError("No URL for dataset")
    url = SNAP_URLS[dataset]

    # Download (if absent)
    if not os.path.exists(gz_path):
        download_file(url, gz_path)
    else:
        print("[+] Found dataset gz:", gz_path)

    # Extract
    if gz_path.endswith(".gz"):
        if not os.path.exists(raw_path):
            gunzip_if_needed(gz_path, raw_path)
        else:
            print("[+] Raw edge file already present:", raw_path)
    else:
        raw_path = gz_path

    # For Pokec (very large), recommend using igraph
    if dataset == "pokec" and HAS_IGRAPH:
        print("[*] Loading Pokec using igraph for performance...")
        # igraph will be faster and use less memory
        graph = ig.Graph.Read_Ncol(raw_path, directed=False)
        print("[+] igraph loaded:", graph.vcount(), "nodes,", graph.ecount(), "edges")
        # convert to networkx for smaller tasks or compute coreness via igraph
        print("[*] Computing coreness via igraph (k-core)..")
        core_vec = graph.coreness()
        # igraph's coreness yields list indexed by vertex id. Save results to CSV.
        nodes = [v.index for v in graph.vs]
        df = pd.DataFrame({"node": nodes, "coreness": core_vec})
        csv_out = os.path.join(data_dir, f"{dataset}_node_coreness.csv")
        df.to_csv(csv_out, index=False)
        print("[+] Saved coreness CSV:", csv_out)
        print("[!] NOTE: igraph used for Pokec — switch to networkx on a sampled graph for visualizations.")
        return

    # Load into networkx (suitable for Twitter; Pokec may be too big)
    G = load_graph_networkx(raw_path, directed=False, nodetype=int)
    # Optionally drop isolates:
    isolates = list(nx.isolates(G))
    if isolates:
        print(f"[*] Dropping {len(isolates)} isolated nodes to speed things up.")
        G.remove_nodes_from(isolates)

    # Compute k-core
    core_numbers, max_core = compute_k_core(G)

    # Compute pagerank
    pr = compute_pagerank(G)

    # Save node table
    node_df = save_node_table(core_numbers, pr, G, out_csv=os.path.join(data_dir, f"{dataset}_node_coreness.csv"))

    # Histogram of k-core
    plot_kcore_histogram(core_numbers, out=os.path.join(data_dir, f"{dataset}_kcore_hist.png"))

    # Extract deepest k-core subgraph
    kcore_sub = extract_kcore_subgraph(G, max_core)
    nx.write_edgelist(kcore_sub, os.path.join(data_dir, f"{dataset}_kcore_{max_core}.edgelist"))
    print("[+] Saved deepest k-core edgelist.")

    # Resilience simulation
    res = resilience_simulation(G, core_numbers, fractions=[0.005, 0.01, 0.02, 0.05, 0.1], runs=3, out=os.path.join(data_dir, f"{dataset}_resilience.png"))

    # Visualize influential nodes
    visualize_influential_subgraph(G, core_numbers, pr, topk=50, out=os.path.join(data_dir, f"{dataset}_influential_nodes.png"))

    print("\n--- DONE ---")
    print(f"Artifacts saved under folder: {os.path.abspath(data_dir)}")
    print("Check the CSV, PNG files. Use them in your report.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="K-core analysis on large social graphs (Twitter/Pokec).")
    parser.add_argument("--dataset", type=str, default="twitter", help="twitter or pokec")
    args = parser.parse_args()
    main(args)
