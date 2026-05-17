from __future__ import annotations

import argparse
from pathlib import Path

from dataset_downloader import BRONZE_FILES, BRONZE_DIR, download_from_kaggle
from scripts.gold_pipeline import run_gold_pipeline
from scripts.model_pipeline import run_model_pipeline
from scripts.silver_pipeline import run_silver_pipeline


BASE_DIR = Path(__file__).resolve().parent


def _bronze_ready() -> bool:
	return all((BRONZE_DIR / file_name).exists() for file_name in BRONZE_FILES)


def parse_args() -> argparse.Namespace:
	parser = argparse.ArgumentParser(description="Run the Data Storm 7 pipeline.")
	parser.add_argument("--skip-download", action="store_true", help="Skip Kaggle download and use the staged Bronze files.")
	parser.add_argument("--skip-silver", action="store_true", help="Skip rebuilding the Silver layer.")
	parser.add_argument("--skip-gold", action="store_true", help="Skip rebuilding the Gold layer.")
	parser.add_argument("--skip-model", action="store_true", help="Skip training the model and writing the prediction file.")
	return parser.parse_args()


def main() -> None:
	args = parse_args()

	if not args.skip_download:
		if _bronze_ready():
			print("Bronze files already staged; skipping download.")
		else:
			print("Downloading and staging Bronze files...")
			download_from_kaggle("datastorm-7-0-rotaract", unzip=True)
	else:
		print("Skipping download step.")

	if not args.skip_silver:
		print("Building Silver layer...")
		silver_outputs = run_silver_pipeline()
		for name, path in silver_outputs.items():
			print(f"  {name}: {path.relative_to(BASE_DIR)}")
	else:
		print("Skipping Silver layer.")

	if not args.skip_gold:
		print("Building Gold layer...")
		gold_path = run_gold_pipeline()
		print(f"  gold_final_v1.csv: {gold_path.relative_to(BASE_DIR)}")
	else:
		print("Skipping Gold layer.")

	if not args.skip_model:
		print("Training model and exporting submission...")
		submission_path = run_model_pipeline()
		print(f"  team_syndicate_predictions.csv: {submission_path.relative_to(BASE_DIR)}")
	else:
		print("Skipping model and submission export.")


if __name__ == "__main__":
	main()