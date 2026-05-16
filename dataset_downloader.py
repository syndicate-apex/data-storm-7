"""Download the Data Storm 7.0 Kaggle competition files into downloads/ and stage Bronze inputs."""

from __future__ import annotations

import shutil
from pathlib import Path
from zipfile import ZipFile


BASE_DIR = Path(__file__).resolve().parent
DOWNLOAD_DIR = BASE_DIR / "downloads"
BRONZE_DIR = BASE_DIR / "data" / "bronze"
COMPETITION_URL = "https://www.kaggle.com/competitions/datastorm-7-0-rotaract/data"
COMPETITION_SLUG = "datastorm-7-0-rotaract"
UNZIP_DOWNLOAD = True
BRONZE_FILES = [
	"distributor_seasonality_details.csv",
	"holiday_list.csv",
	"outlet_coordinates.csv",
	"outlet_master.csv",
	"transactions_history_final.csv",
]


def extract_zip_archives(directory: Path) -> None:
	for archive_path in directory.glob("*.zip"):
		print(f"Extracting: {archive_path.name}")
		with ZipFile(archive_path, "r") as archive:
			archive.extractall(directory)


def stage_bronze_files(source_directory: Path, target_directory: Path) -> None:
	target_directory.mkdir(parents=True, exist_ok=True)

	for file_name in BRONZE_FILES:
		matches = list(source_directory.rglob(file_name))
		if not matches:
			raise FileNotFoundError(f"Could not find required Bronze file: {file_name}")

		source_file = matches[0]
		target_file = target_directory / file_name
		shutil.copy2(source_file, target_file)
		print(f"Staged Bronze file: {target_file.relative_to(BASE_DIR)}")


def download_from_kaggle(slug: str, unzip: bool = True) -> None:
	try:
		from kaggle.api.kaggle_api_extended import KaggleApi
	except ImportError as exc:
		raise SystemExit(
			"Kaggle package is not installed. Install it with: pip install kaggle"
		) from exc

	DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

	api = KaggleApi()
	api.authenticate()

	api.competition_download_files(
		slug,
		path=str(DOWNLOAD_DIR),
		quiet=False,
		force=False,
	)

	if unzip:
		extract_zip_archives(DOWNLOAD_DIR)

	stage_bronze_files(DOWNLOAD_DIR, BRONZE_DIR)


def main() -> None:
	print(f"Downloading from: {COMPETITION_URL}")
	download_from_kaggle(COMPETITION_SLUG, unzip=UNZIP_DOWNLOAD)


if __name__ == "__main__":
	main()
