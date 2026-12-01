"""Download a pinned ParlPortraits dataset release."""

import csv
import hashlib
import json
import re
from importlib.resources import files
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen


_SUFFIXES = {"roster": "roster.csv", "image_index": "image-index.csv", "portraits": "portraits.zip"}
_MANIFEST_LIMIT = 1024 * 1024


def _asset_reader(version, repo):
    if version == "demo" and repo is None:
        demo = files(__package__).joinpath("demo")
        return lambda name: demo.joinpath(name).open("rb")
    if not re.fullmatch(r"data-v\d+\.\d+\.\d+", version):
        raise ValueError("Use version 'demo' on its own or a dataset tag such as 'data-v1.0.0'.")
    if not repo or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_][A-Za-z0-9_.-]*", repo):
        raise ValueError("Supply the GitHub repository in OWNER/REPO format.")
    base_url = f"https://github.com/{repo}/releases/download/{version}"
    return lambda name: _open_url(f"{base_url}/{name}")


def _open_url(url):
    return urlopen(url, timeout=30)


def _manifest(version, repo):
    open_asset = _asset_reader(version, repo)
    with open_asset("manifest.json") as source:
        raw = source.read(_MANIFEST_LIMIT + 1)
    if len(raw) > _MANIFEST_LIMIT:
        raise ValueError("Release manifest exceeds 1 MiB.")
    manifest = json.loads(raw)
    if (not isinstance(manifest, dict) or manifest.get("schema_version") != 1
            or manifest.get("dataset_version") != version):
        raise ValueError("Unsupported manifest schema or mismatched dataset tag.")
    countries = manifest.get("countries")
    if not isinstance(countries, dict) or not countries:
        raise ValueError("The release manifest must contain at least one country.")
    for country, assets in countries.items():
        if not re.fullmatch(r"[A-Z]{2}", country) or not isinstance(assets, dict):
            raise ValueError("Invalid country entry in the release manifest.")
        if not {"roster", "image_index"} <= assets.keys() <= _SUFFIXES.keys():
            raise ValueError(f"Invalid asset types for {country}.")
        for kind, entry in assets.items():
            if (not isinstance(entry, dict) or entry.get("file") != f"{country}-{_SUFFIXES[kind]}"
                    or type(entry.get("bytes")) is not int or entry["bytes"] < 1
                    or not isinstance(entry.get("sha256"), str)
                    or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])):
                raise ValueError(f"Invalid {kind} asset in the release manifest for {country}.")
    return open_asset, countries


def list_countries(*, version: str, repo: str | None = None) -> list[str]:
    """Return the country codes in an explicit data release or the offline demo."""
    _, countries = _manifest(version, repo)
    return sorted(countries)


def _matches_digest(path, entry):
    if path.stat().st_size != entry["bytes"]:
        return False
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest() == entry["sha256"]


def _download_asset(open_asset, entry, destination):
    if destination.exists():
        if _matches_digest(destination, entry):
            return
        raise ValueError(f"Existing file does not match the release: {destination}")

    temporary_path = None
    try:
        with open_asset(entry["file"]) as source, NamedTemporaryFile(
            mode="wb", prefix=".parlportraits-", dir=destination.parent, delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
            size = 0
            digest = hashlib.sha256()
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                size += len(chunk)
                if size > entry["bytes"]:
                    raise ValueError(f"Download exceeds expected size: {entry['file']}")
                digest.update(chunk)
                temporary.write(chunk)
        if size != entry["bytes"] or digest.hexdigest() != entry["sha256"]:
            raise ValueError(f"Release checksum or size mismatch: {entry['file']}")
        try:
            destination.hardlink_to(temporary_path)
        except FileExistsError:
            if not _matches_digest(destination, entry):
                raise ValueError(f"Existing file does not match the release: {destination}") from None
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def download(
    country: str,
    output: str | Path,
    *,
    version: str,
    repo: str | None = None,
    images: bool = False,
) -> dict[str, Path]:
    """Download roster and image-index CSVs, optionally with a portrait ZIP."""
    country = country.strip().upper()
    open_asset, countries = _manifest(version, repo)
    if country not in countries:
        raise ValueError(f"Country {country!r} is unavailable. Choose from {', '.join(sorted(countries))}.")
    entries = countries[country]
    if images and "portraits" not in entries:
        raise ValueError(f"This release has no redistributable portrait archive for {country}.")

    directory = Path(output) / version / country
    directory.mkdir(parents=True, exist_ok=True)
    kinds = ["roster", "image_index"]
    if images:
        kinds.append("portraits")
    paths = {}
    for kind in kinds:
        entry = entries[kind]
        path = directory / entry["file"]
        _download_asset(open_asset, entry, path)
        paths[kind] = path
    return paths


def load_roster(path: str | Path) -> list[dict[str, str]]:
    """Read a downloaded roster CSV. Empty fields are returned as empty strings."""
    with Path(path).open(newline="", encoding="utf-8-sig") as source:
        return list(csv.DictReader(source))
