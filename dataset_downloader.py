"""Download the Data Storm 7.0 Kaggle competition files into datasets/download."""

from __future__ import annotations

from pathlib import Path
from zipfile import ZipFile


BASE_DIR = Path(__file__).resolve().parent
DOWNLOAD_DIR = BASE_DIR / "datasets" / "download"
COMPETITION_URL = "https://www.kaggle.com/competitions/datastorm-7-0-rotaract/data"
COMPETITION_SLUG = "datastorm-7-0-rotaract"
UNZIP_DOWNLOAD = True


def extract_zip_archives(directory: Path) -> None:
	for archive_path in directory.glob("*.zip"):
		print(f"Extracting: {archive_path.name}")
		with ZipFile(archive_path, "r") as archive:
			archive.extractall(directory)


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


def main() -> None:
	print(f"Downloading from: {COMPETITION_URL}")
	download_from_kaggle(COMPETITION_SLUG, unzip=UNZIP_DOWNLOAD)


if __name__ == "__main__":
	main()
