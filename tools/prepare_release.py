"""Build a GitHub Release from reviewed, publication-ready country exports."""

import argparse
import csv
import hashlib
import json
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile


ROSTER_FIELDS = (
    "politician_id", "country", "chamber", "legislature", "term_start", "term_end",
    "name_original", "name_romanized", "party", "constituency", "gender", "birth_year",
    "profile_url", "source_accessed",
)
IMAGE_FIELDS = (
    "image_id", "politician_id", "source_page_url", "direct_image_url", "rights_url",
    "license", "attribution", "redistribution_status", "archive_path",
)


def read_rows(path, fields):
    with path.open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        if tuple(reader.fieldnames or ()) != fields:
            raise ValueError(f"Unexpected CSV columns in {path}.")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"Wrong number of fields in {path}, line {reader.line_num}.")
            yield row


def require_https(url, field):
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username is not None:
        raise ValueError(f"{field} requires a public HTTPS source URL.")


def build_country(source, out, country):
    roster = source / f"{country}-roster.csv"
    image_index = source / f"{country}-image-index.csv"
    people = set()
    for row in read_rows(roster, ROSTER_FIELDS):
        identity = row["politician_id"]
        if not identity.strip() or identity in people or row["country"] != country:
            raise ValueError(f"Missing/duplicate politician ID or country mismatch in {roster}.")
        if not row["name_original"].strip():
            raise ValueError(f"Missing original-language name for {identity}.")
        require_https(row["profile_url"], "profile_url")
        people.add(identity)
    if not people:
        raise ValueError(f"Roster is empty: {roster}.")

    images = set()
    archive_paths = {}
    for row in read_rows(image_index, IMAGE_FIELDS):
        image_id = row["image_id"]
        if not image_id.strip() or image_id in images or row["politician_id"] not in people:
            raise ValueError(f"Missing/duplicate image ID or unknown politician in {image_index}.")
        images.add(image_id)
        require_https(row["source_page_url"], "source_page_url")
        if row["direct_image_url"]:
            require_https(row["direct_image_url"], "direct_image_url")
        status = row["redistribution_status"]
        archive_path = row["archive_path"]
        if status in {"link_only", "pending"} and not archive_path:
            continue
        if status != "cleared":
            raise ValueError(f"Review redistribution status and archive path for {image_id}.")
        require_https(row["rights_url"], "rights_url")
        if not row["license"].strip() or not row["attribution"].strip():
            raise ValueError(f"Cleared image {image_id} needs a license and attribution.")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*\.(?:jpg|jpeg|png|webp)", archive_path):
            raise ValueError(f"Cleared image {image_id} needs a flat JPG, PNG, or WebP filename.")
        if archive_path.casefold() in archive_paths:
            raise ValueError(f"Duplicate archive path for {image_id}.")
        archive_paths[archive_path.casefold()] = archive_path

    image_directory = source / "portraits" / country
    staged = {path.name for path in image_directory.iterdir()} if image_directory.exists() else set()
    if staged != set(archive_paths.values()):
        raise ValueError(f"Staged files in {image_directory} must exactly match cleared archive paths.")

    assets = {"roster": out / roster.name, "image_index": out / image_index.name}
    shutil.copyfile(roster, assets["roster"])
    shutil.copyfile(image_index, assets["image_index"])
    if archive_paths:
        assets["portraits"] = out / f"{country}-portraits.zip"
        with ZipFile(assets["portraits"], "w", compression=ZIP_DEFLATED) as archive:
            for name in sorted(archive_paths.values()):
                path = image_directory / name
                if not path.is_file() or path.is_symlink():
                    raise ValueError(f"Expected a regular portrait file: {path}.")
                archive.write(path, name)
    return {kind: describe_asset(path) for kind, path in assets.items()}


def describe_asset(path):
    size = path.stat().st_size
    if size >= 2 * 1024**3:
        raise ValueError(f"GitHub Release assets must be under 2 GiB: {path.name}.")
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return {"file": path.name, "bytes": size, "sha256": digest.hexdigest()}


def prepare(source: Path, output: Path, version: str):
    if not re.fullmatch(r"data-v\d+\.\d+\.\d+", version):
        raise ValueError("Use a dataset tag such as data-v1.0.0.")
    if output.exists():
        raise ValueError(f"Choose a new output directory: {output} already exists.")
    rosters = sorted(source.glob("*-roster.csv"))
    if not rosters:
        raise ValueError(f"No country rosters found in {source}.")

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="parlportraits-release-", dir=output.parent) as staging:
        assets = Path(staging) / "assets"
        assets.mkdir()
        countries = {}
        for path in rosters:
            country = path.name.removesuffix("-roster.csv")
            if not re.fullmatch(r"[A-Z]{2}", country):
                raise ValueError(f"Use a two-letter uppercase country prefix: {path.name}.")
            countries[country] = build_country(source, assets, country)
        manifest = {"schema_version": 1, "dataset_version": version, "countries": countries}
        (assets / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        assets.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    try:
        prepare(args.input, args.output, args.version)
    except (OSError, ValueError) as error:
        parser.exit(1, f"prepare_release: {error}\n")
    print(f"Release {args.version} built in {args.output}")


if __name__ == "__main__":
    main()
