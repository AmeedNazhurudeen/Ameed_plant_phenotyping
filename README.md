# 🌽 Plant-Scale Phenotyping from 3D Field Point Clouds

**From a laser scan of a maize row to soil, stems, plants and single leaves.**
University of Bonn · PhenoRob research project RP-02 · May to November 2026

<p align="center">
  <img src="media/hero_pipeline.gif" width="100%" alt="One maize row passing through the five pipeline stages: raw scan, soil removal, stem and leaf, individual plants, individual leaves">
</p>
<p align="center"><sub>Real data, 29 June 2023 scan. <a href="media/hero_pipeline.mp4">Download the full-resolution video</a></sub></p>

## At a glance

| 📡 Scan dates | ✋ Hand-labelled points | 🌿 Stem IoU, unseen stage | 🎯 Mean IoU, unseen stage | 🍃 Leaf IoU, synthetic |
|:---:|:---:|:---:|:---:|:---:|
| **5** | **151,152** | **70.1 %** | **82.0 %** | **95.1 %** |

> IoU (intersection over union) is the overlap between the answer and the truth; 100 % is perfect.
> The leaf score comes from computer-generated maize with known leaves. It is **not** real-field accuracy.

**Contents:** [Pipeline](#-the-pipeline) · [Timeline](#-timeline) · [Results](#-results) · [Growth](#-growth-over-five-dates) · [Videos](#-videos) · [Repository map](#-repository-map) · [Run it](#-run-it) · [Limitations](#-limitations) · [Credits](#-credits)

---

## 🔬 The pipeline

```mermaid
flowchart LR
    A["📡 Raw LAS scans<br/>about 7 GB"] --> B["Step 1<br/>4 mm voxel<br/>downsample"]
    B --> C["Step 2<br/>Soil removal<br/>CSF + height above ground"]
    C --> D["Step 3<br/>Stem / leaf<br/>random forest"]
    D --> E["Step 4<br/>Single plants<br/>stem-seeded growth"]
    E --> F["Step 5<br/>Single leaves<br/>tip tracing"]
    F --> G["📏 Leaf tables<br/>length, insertion height"]
```

<p align="center">
  <img src="media/pipeline_stages.png" width="100%" alt="The same stretch of maize row after each of the five stages">
</p>

### One plant, all round

<p align="center">
  <img src="media/plant_turntable.gif" width="100%" alt="A single maize plant rotating: coloured by height, by stem and leaf, and by individual leaf">
</p>
<p align="center"><sub><a href="media/plant_turntable.mp4">Download video</a></sub></p>

---

## 🗓 Timeline

```mermaid
timeline
    title 2026
    May : Plant separation experiments : DBSCAN and seed-based growing
    July : Group talk RP-02 (2 Jul) : Findings and proposal (28 Jul)
    August : Hand labels and random forest : Soil removal rebuilt
    October : Team presentation (28 Oct)
    November : Leaf tip tracing and improved forest : Group presentation (16 Nov) : Junction labels and learned leaf model
```

| When | What happened | Where to look |
|---|---|---|
| May – Jul | Four ways to split plants: DBSCAN, seed-based, density-voted stem growing | [`01_exploration_may-jul/`](01_exploration_may-jul) |
| 2 Jul | Group talk: soil removal, plant instances, plant structure | [group talk PDF](03_presentations/semester-2_summer-2026/2026-07-02_group_talk_RP02.pdf) |
| Aug – Sep | Stem/leaf forest, soil removal with cloth simulation | [`02_pipeline_aug-nov/`](02_pipeline_aug-nov) |
| 28 Oct | Team presentation | [slides](03_presentations/semester-3_winter-2026/2026-10-28_team_presentation.pptx) |
| 2 Nov | Leaf method D; forest improved | [pipeline notes](02_pipeline_aug-nov/README.md) |
| 16 Nov | Group presentation | [final slides](03_presentations/semester-3_winter-2026/2026-11-16_first_presentation_FINAL.pptx) |
| Late Nov | Junction labels, retrained forest, learned leaf model (experimental) | [section 13](02_pipeline_aug-nov/README.md#13-late-november-additions) |

---

## 📊 Results

### 1 · Soil removal

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="media/chart_soil_dark.png">
  <img src="media/chart_soil_light.png" width="100%" alt="Share of points removed as soil falls from 99 percent to 41 percent as the canopy grows; plant points kept per date">
</picture>

| Scan date | Points in | Soil removed | Plant points kept |
|---|---:|---:|---:|
| 1 June | 714,421 | 99.3 % | 5,129 |
| 21 June | 1,675,830 | 87.6 % | 207,301 |
| 29 June | 1,269,882 | 65.6 % | 436,221 |
| 5 July | 531,763 | 52.6 % | 252,121 |
| 11 July | 522,295 | 41.4 % | 306,007 |

The group's separate soil evaluation, as reported in the 16 November slides:

| Scan | Plant precision | Plant recall |
|---|---:|---:|
| Large maize, 21 June | 96.14 % | 99.85 % |
| Small maize, 1 June | 65.36 % | 91.76 % |

### 2 · Stem or leaf

Each point is described by **46 numbers**: 14 shape measures at three neighbourhood sizes, plus 4 column features. A **random forest of 500 trees** votes, and neighbouring points smooth the vote.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="media/chart_tuning_dark.png">
  <img src="media/chart_tuning_light.png" width="100%" alt="Stem IoU on an unseen growth stage rises from 53.6 to 70.4 percent over nine changes">
</picture>

<sub>Values from the tuning logs. The first five steps come from the round-1 search, the last four from round 2.</sub>

| Test | Accuracy | Stem IoU | Leaf IoU | Mean IoU |
|---|---:|---:|---:|---:|
| **Unseen growth stage** (use this one) | **94.7 %** | **70.1 %** | – | **82.0 %** |
| Random 30 % of points (optimistic) | 97.6 % | 85.8 % | 97.2 % | 91.5 % |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="media/chart_per_stage_dark.png">
  <img src="media/chart_per_stage_light.png" width="100%" alt="Stem IoU and mean IoU for each held-out growth stage">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="media/chart_model_dark.png">
  <img src="media/chart_model_light.png" width="100%" alt="Confusion matrix on the random hold-out, and the ten most useful features">
</picture>

<sub>All scores above: model trained on hand labels only (<a href="02_pipeline_aug-nov/results/reports/train_report.txt">training report</a>). The tuning log records 70.4 % stem IoU for the same settings.</sub>

### 3 · Single plants

Stem points are clustered into one seed per plant, then every other point joins the stem it can reach **along the plant surface**, so overlapping leaves stay with their own plant. The saved results hold **15 plants** on 21 June and **19** on 29 June.

<p align="center">
  <img src="02_pipeline_aug-nov/results/instances/G-DRD03-230629/_montage.png" width="90%" alt="Every plant isolated from the 29 June scan">
</p>

### 4 · Single leaves

Method **D** finds each leaf at its **tip**, traces the midrib back to the stalk, then fills the blade with a random walker.

<p align="center">
  <img src="02_pipeline_aug-nov/results/leaves/figures/fig5_A_C_D_real.png" width="90%" alt="Methods A, C and D on the same five real plants; each colour is one leaf">
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="media/chart_leaf_methods_dark.png">
  <img src="media/chart_leaf_methods_light.png" width="100%" alt="Method D has the highest leaf IoU on synthetic maize and the fewest stray points on real plants">
</picture>

| Check | A | B | C | **D** |
|---|---:|---:|---:|---:|
| Synthetic (hard): mean leaf IoU | 69.6 % | 30.4 % | 70.2 % | **95.1 %** |
| Synthetic (hard): precision / recall at IoU 0.5 | 67 / 63 % | 27 / 5 % | 69 / 65 % | **99.5 / 98.2 %** |
| Real: leaf points far from own midrib (lower is better) | 20.4 % | 36.1 % | 17.7 % | **4.6 %** |
| Real: mature plants with a plausible 6–12 leaves | 77 % | 42 % | **89 %** | 77 % |

D does not win every check: on the real-plant leaf count, method C is ahead.

---

## 🌱 Growth over five dates

<p align="center">
  <img src="media/growth_timelapse.gif" width="100%" alt="Time-lapse of the maize row over five scan dates">
</p>
<p align="center"><sub><a href="media/growth_timelapse.mp4">Download video</a></sub></p>

<p align="center">
  <img src="media/growth_five_dates.png" width="100%" alt="The maize row on five dates, every point coloured as stem, leaf or unsure">
</p>

---

## 🎬 Videos

| Clip | Shows | Files |
|---|---|---|
| Pipeline | five stages on one row, camera swaying | [MP4](media/hero_pipeline.mp4) · [GIF](media/hero_pipeline.gif) |
| Plant turntable | scan, stem/leaf and single leaves, 360° | [MP4](media/plant_turntable.mp4) · [GIF](media/plant_turntable.gif) |
| Growth time-lapse | 1 June to 11 July | [MP4](media/growth_timelapse.mp4) · [GIF](media/growth_timelapse.gif) |

All clips and charts are built from files in this repository: `python tools/make_readme_media.py`.

---

## 🗂 Repository map

```
├── 01_exploration_may-jul/   first plant-separation scripts, test crop, results
├── 02_pipeline_aug-nov/      the main pipeline
│   ├── pipeline/             steps 1-5, shared library, evaluation tools
│   ├── data/                 downsampled, ground-removed and labelled clouds
│   └── results/              models, predictions, plants, leaves, reports
├── 03_presentations/         slides by semester and date, drafts, study guides
├── 04_notes_and_figures/     talk scripts, study notes, diagrams
├── 05_references/            project brief and papers
├── media/                    images and videos used on this page
└── tools/                    script that builds media/
```

| Not in the repository | Why |
|---|---|
| Five raw `.las` scans (about 7 GB) | too large for GitHub ([details](02_pipeline_aug-nov/data/1_raw_las/README.md)) |
| Feature and evaluation caches | rebuilt automatically |
| Old backups, shared zip copies | duplicates |

---

## 🚀 Run it

```bash
git clone https://github.com/AmeedNazhurudeen/Ameed_plant_phenotyping.git
cd Ameed_plant_phenotyping
pip install -r requirements.txt

cd 02_pipeline_aug-nov
python pipeline/step3_train_predict.py     # train the forest, label every cloud
python pipeline/step4_plant_instances.py   # split the row into plants
python pipeline/step5_leaf_instances.py    # split plants into leaves (method D)
```

* Steps 3–5 **overwrite** the saved results, and step 3 also replaces the saved model.
* Step 1 needs the raw scans. Step 2 needs the downsampled clouds unzipped (`gunzip data/2_downsampled/*.gz`).
* Open any `.ply` in [CloudCompare](https://www.cloudcompare.org/). In pipeline files, **brown** is stem, **green** leaf, **black** unsure.

---

## ⚠ Limitations

* **No complete real leaf ground truth.** Leaf quality is measured on synthetic plants and with sanity checks.
* **Stem is the hard class:** it is rare and often hidden by leaves.
* **Outputs come from two model versions.** Stem/leaf predictions come from the late-November model, which also learned from self-made junction labels; its unseen-stage score has not been measured. Saved plant and leaf results (and the leaf method table) date from 2 November, so re-running steps 4–5 today gives somewhat different counts.
* The young upper whorl, scan gaps and fragmentary plants still cause merged or split leaves.
* Growth tracking and trait accuracy are not yet validated.

---

## 🙏 Credits

### Project team

Group project by the authors below. Contributions are summarised from the group's own project-plan slides.

| Author | Contribution |
|---|---|
| **Ameed Nazhurudeen Sheik Ali** | plant-instance methods and geodesic seed assignment, PointNet++ exploration, random-forest stem/leaf segmentation; maintainer of this repository |
| **Abdulla Fadly** | soil/plant classification tuning, ground truth and evaluation, plant structure pipeline |
| **Deniston Antony** | ground truth from MuST-C, CSF + height-above-ground soil pipeline, plant structure analysis |
| **Abirami Selvakumar** | supervoxel and graph-based segmentation, evaluation and refinement |
| **Varun Teja** | plant-instance pipeline, plant base detection, occlusion handling |

### Supervisors

**Annika Tobies** and **Meltem Cantürk**

### Data and platform

* Field scans: [PhenoRob](https://www.phenorob.de/), University of Bonn.
* Y. L. Chong *et al.*, "The Multi-Sensor and Multi-Temporal Dataset of Multiple Crops for In-Field Phenotyping and Monitoring" (MuST-C), *Scientific Data* 13:17, 2026. [doi:10.1038/s41597-025-06462-y](https://doi.org/10.1038/s41597-025-06462-y)
* F. Esser, R. A. Rosu, A. Cornelißen, L. Klingbeil, H. Kuhlmann, S. Behnke, "Field Robot for High-Throughput and High-Resolution 3D Plant Phenotyping", *IEEE Robotics & Automation Magazine* 30(4), 2023. [doi:10.1109/MRA.2023.3321402](https://doi.org/10.1109/MRA.2023.3321402)

### Methods

* W. Zhang *et al.*, "An Easy-to-Use Airborne LiDAR Data Filtering Method Based on Cloth Simulation", *Remote Sensing* 8(6):501, 2016.
* L. Breiman, "Random Forests", *Machine Learning* 45, 2001.
* P. Geurts, D. Ernst, L. Wehenkel, "Extremely Randomized Trees", *Machine Learning* 63, 2006.
* M. Weinmann *et al.*, "Semantic Point Cloud Interpretation Based on Optimal Neighborhoods, Relevant Features and Efficient Classifiers", *ISPRS Journal* 105, 2015.
* H. Edelsbrunner, D. Letscher, A. Zomorodian, "Topological Persistence and Simplification", *Discrete & Computational Geometry* 28, 2002.
* L. Grady, "Random Walks for Image Segmentation", *IEEE TPAMI* 28(11), 2006.

### Software

[CloudCompare](https://www.cloudcompare.org/) · [Cloth Simulation Filter](https://github.com/jianboqi/CSF) · [scikit-learn](https://scikit-learn.org/) · [Open3D](https://www.open3d.org/) · [laspy](https://github.com/laspy/laspy) · [NumPy](https://numpy.org/) · [SciPy](https://scipy.org/) · [Matplotlib](https://matplotlib.org/)

### Notes on reuse

* Photographs, stock images and figures from other sources that appear inside the presentations remain the property of their owners.
* AI assistance (Claude) was used for parts of the code, the junction labels and the documentation, including this page.
* This repository has no licence file. Please ask the authors before reusing their work.
