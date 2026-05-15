# Data Storm 7.0 - Team Syndicate

This repository contains the Data Storm 7.0 competition work by Team Syndicate.

## 1. Environment Setup

Create or activate your Conda environment, then install dependencies:

```bash
conda env update -f environment.yml --prune
```

If Kaggle is not available in your current channels, install it from `conda-forge`:

```bash
conda install -y -c conda-forge kaggle
```

### Exporting the Conda environment

To create a portable environment file for sharing or reproducing this setup, export the active Conda environment without build strings:

```bash
conda env export --no-builds > environment.yml
```

Using `--no-builds` helps make the exported `environment.yml` more portable across platforms and different Conda setups. Commit the file to the repository so collaborators can recreate the same package list.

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

This downloads the competition files and datasets into `datasets/download` directory automatically.

```bash
conda env export --no-builds > environment.yml`
```
