# Data Storm 7.0 - Team Syndicate

This repository contains the Data Storm 7.0 competition work by Team Syndicate.

Large generated data files are intentionally excluded from git. The repo keeps small showcase samples under `*.sample.csv`, while the real pipeline outputs are generated locally and ignored by `.gitignore`.

## 1. Environment Setup

Create or activate your Conda environment, then install dependencies:

```bash
conda env update -f environment.yml --prune
```

If Kaggle is not available in your current channels, install it from `conda-forge`:

```bash
conda install -y -c conda-forge kaggle
```

## 2. Kaggle Authentication

You must authenticate before downloading competition files.

```bash
kaggle auth login
```

## 3. Download the Competition Data

Run:

```bash
python dataset_downloader.py
```

This downloads the competition files into `downloads/` and stages the required Bronze CSVs into `data/bronze/`.

## 4. Run the Pipeline

Build the Silver and Gold layers from the staged Bronze inputs:

```bash
python main.py --skip-download
```

If the Bronze files are missing, simply run:

```bash
python main.py
```

The pipeline rebuilds the Silver files in `data/silver/` and writes the final Gold file to `data/gold/gold_final_v1.csv`.

The committed sample for that output is `data/gold/gold_final_v1.sample.csv`. The same pattern applies to any large generated CSV that is kept out of git.

---

### _Exporting the Conda environment_

To create a portable environment file for sharing or reproducing this setup, export the active Conda environment without build strings:

```bash
conda env export --no-builds > environment.yml
```

Using `--no-builds` helps make the exported `environment.yml` more portable across platforms and different Conda setups.
