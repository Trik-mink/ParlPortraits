# ParlPortraits

Versioned parliamentary rosters and portrait source links for comparative research. The first dataset candidate covers 4,239 roster records across eight countries. A fictional Vietnam and Japan demo is available offline.

## Try the prototype

Install from GitHub using Python 3.10 or newer and Git.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install "git+https://github.com/Trik-mink/ParlPortraits.git"
parlportraits list --version demo
parlportraits download --country VN --version demo --output data
```

In PowerShell, activate the environment with `.venv\Scripts\Activate.ps1`. You can also invoke the same commands with `python -m parlportraits`.

The download writes `VN-roster.csv` and `VN-image-index.csv` under `data/demo/VN/`. Both tables contain fictional records and placeholder source URLs. The demo has no portrait archive.

## Use a published release

When the dataset is published, download a country by its two-letter code and the dataset tag.

```bash
parlportraits list --repo Trik-mink/ParlPortraits --version data-v1.0.0
parlportraits download --repo Trik-mink/ParlPortraits --version data-v1.0.0 --country VN --output data
```

The first dataset candidate includes portrait source links. Append `--images` on future releases that include an image archive. You can also download the CSVs and available ZIPs from [GitHub Releases](https://github.com/Trik-mink/ParlPortraits/releases). Record the dataset tag in your methods or citation. Package versions and dataset tags are independent.

## Use from Python

```python
from parlportraits import download, load_roster

paths = download("VN", "data", version="demo")
roster = load_roster(paths["roster"])
print(roster[0]["name_original"])
```

For a published dataset, pass `version="data-v1.0.0"` and `repo="Trik-mink/ParlPortraits"`. Use `images=True` for releases with an image archive. The downloader validates the file size and SHA-256 digest against the release manifest and reuses a local file if it matches. The two CSVs join on `politician_id` within a country release. See the [schema and source crosswalk](docs/schema.md).

## Maintain and publish

- [GitHub Pages preview](docs/index.html)
- [Data release and PyPI publishing instructions](docs/publishing.md)
- [Local checks](docs/publishing.md#local-checks)

The [MIT license](LICENSE) covers the software and its documentation. See the dataset release notes for information about the roster records and linked portraits.
