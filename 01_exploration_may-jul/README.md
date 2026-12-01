# Phase 1: first plant-separation experiments (May to July 2026)

Goal: split a ground-removed maize cloud into single plants, tested on a 3-plant crop.

| Step | Script | Idea | Outcome |
|---|---|---|---|
| 1 | `scripts/01_load_visualize.py` | load and inspect the cloud | sanity check |
| 2 | `scripts/02_euclidean_clustering.py` | DBSCAN on distance | touching leaves merge plants |
| 3 | `scripts/03_seed_based_segmentation.py` | one seed per plant, region growing | straight cuts through overlapping leaves |
| 4 | `scripts/04_density_voted_stem_growing.py` | neighbours vote for a stem | leaves follow the stem they connect to |

<p align="center">
  <img src="results/sarg_v3/sarg_v3_overview.png" width="85%" alt="Density-voted stem growing on the three test plants">
</p>
<p align="center">
  <img src="results/sarg_v3/sarg_v3_front_view.png" width="48%" alt="Front view of the three separated plants">
  <img src="results/seed_based/03_seed_filled_overview.png" width="48%" alt="Seed-based result">
</p>

## Run

```bash
cd 01_exploration_may-jul
pip install -r requirements.txt
python scripts/04_density_voted_stem_growing.py
```

`data/` holds the 3-plant test cloud and notes on it. `results/` holds the saved
outputs (`cloudcompare/` sub-folders are ready to open in CloudCompare).
