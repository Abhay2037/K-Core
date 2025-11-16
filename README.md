K-Core Based Influence and Resilience Analysis (Twitter)

Abstract

Understanding the structural dynamics of social networks is crucial for analyzing user influence, community cohesion, and the resilience of online platforms. This project investigates the use of k-core decomposition, a graph-theoretic technique, to identify influential users and assess network resilience in large-scale social networks.

By applying k-core analysis on publicly available datasets such as the Twitter follower graph and the Pokec social network, we extract the core structure of these networks and evaluate how deeply embedded each user is. Users in higher-order cores tend to play central roles in information diffusion and community stability.

We further simulate node removal strategies — random failures, targeted removals (high-degree or high-coreness nodes) — to measure the robustness of the network's core structure under stress. The results reveal that networks with strong k-core centers demonstrate higher resistance to fragmentation, while those with shallow core distributions are vulnerable to cascading failures.

The study also explores how k-core metrics outperform traditional centrality measures (like degree or PageRank) in identifying real influencers. Our findings highlight the effectiveness of k-core decomposition as both a resilience assessment tool and an influence detector in large-scale, dynamic social networks.

Project Scope (This Repo)

- Dataset: Twitter combined follower graph from SNAP.
- Outputs: Node coreness CSV, k-core histogram, resilience plot, deepest k-core edgelist, and influential nodes visualization.
- Code: Reproducible Python script (`kcore_analysis.py`) and an explanatory Jupyter notebook (`kcore_twitter_analysis.ipynb`).

Quickstart

1. Create environment and install requirements:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

2. Run the full pipeline on Twitter:

```
python kcore_analysis.py --dataset twitter
```

What to do (clear steps)

- **Set up environment**: Create venv, install from `requirements.txt`.
- **Run the script**: Execute `python kcore_analysis.py --dataset twitter` to automatically download the dataset, compute k-core, run PageRank, simulate resilience, and save all visualizations/CSVs under `data/`.
- **Open the notebook**: Use `kcore_twitter_analysis.ipynb` to review results interactively and copy figures/tables into your report.
- **Use artifacts**: Reference images and CSVs from `data/` in your submission or paper.

Artifacts (Twitter)

Generated under `data/` after running the script:

- `twitter_node_coreness.csv`: Per-node coreness, degree, and PageRank.
- `twitter_kcore_hist.png`: Distribution of coreness values.
- `twitter_kcore_96.edgelist`: Edge list of the deepest k-core (k=96 for SNAP Twitter).
- `twitter_resilience.png`: Largest connected component fraction vs fraction of removed nodes (random vs targeted by coreness).
- `twitter_influential_nodes.png`: Subgraph visualization of top 50 influential nodes (union of top by coreness and PageRank).

Notebook

- `kcore_twitter_analysis.ipynb` mirrors the pipeline step-by-step with inline outputs suitable for reports.

Module Overview and Explanations

- **Data acquisition and loading** (`download_file`, `gunzip_if_needed`, `load_graph_networkx`)
  - Downloads SNAP Twitter file (`.gz`), extracts to `.txt`, loads undirected edge list into a NetworkX `Graph`, removes self-loops and isolates for cleanliness and performance.
- **K-Core and influence scoring** (`compute_k_core`, `compute_pagerank`, `save_node_table`, `visualize_influential_subgraph`)
  - Computes per-node coreness (k-core number) and PageRank; saves a consolidated CSV with `node, coreness, degree, pagerank`. Visualizes a subgraph induced by the union of top-k coreness and top-k PageRank nodes with node size/color proportional to coreness.
- **Resilience simulation** (`resilience_simulation`)
  - Compares network robustness under random failure vs targeted removal (by coreness or degree). Plots largest connected component fraction as nodes are removed.

Pseudocode (key modules)

1) Data ingestion and loading (Twitter)

```text
INPUT: dataset name ("twitter"), SNAP URL map
IF compressed file not present: download .gz
IF raw .txt not present: gunzip .gz -> .txt
LOAD edge list into undirected Graph G
REMOVE self-loops and isolated nodes
RETURN cleaned Graph G
```

2) K-Core and influence scoring

```text
INPUT: Graph G
COMPUTE coreness for each node via k-core decomposition
COMPUTE PageRank scores
WRITE CSV with columns [node, coreness, degree, pagerank]
PLOT histogram of coreness distribution
SELECT top-K nodes by coreness and top-K by PageRank; take union
INDUCE subgraph on union; draw spring layout
  node size/color ∝ coreness; save figure
```

3) Resilience simulation

```text
INPUT: Graph G, core_numbers, fractions F, runs R
PRECOMPUTE sorted lists by degree and by coreness
FOR each fraction f in F:
  k = floor(f * |V|)
  RANDOM: repeat R times → remove k random nodes; record LCC size
  TARGETED: remove top-k nodes by chosen metric (coreness by default)
  SAVE average random LCC and targeted LCC for fraction f
PLOT fraction removed vs (LCC size / |V|) for random and targeted
```

Notes

- For very large datasets like Pokec, the script supports `--dataset pokec` and will prefer igraph if available for faster coreness computation. Visualizations are recommended on sampled subgraphs due to size.
- Plots are saved using matplotlib to ensure portability.

License

This project uses the SNAP Twitter dataset; please follow SNAP’s usage guidelines. Code is provided for academic use.



