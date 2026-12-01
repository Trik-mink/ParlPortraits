# Publish ParlPortraits

The proposed structure follows [Cantay’s legopolitics](https://github.com/cantayus/legopolitics). GitHub holds the source, tutorial and dataset releases. PyPI distributes the Python downloader and its small sample. Package versions such as `0.1.0` and dataset tags such as `data-v1.0.0` can advance independently.

## Local checks

```bash
python -m pip install .
python -m unittest discover -s tests -v
parlportraits list --version demo
parlportraits download --country VN --version demo --output data
```

Open `docs/index.html` to preview the site. When serving it locally, publish the `docs` directory with `python -m http.server 8000 --directory docs` and visit [localhost:8000](http://localhost:8000/).

## Set up GitHub and GitHub Pages

1. Agree on the project’s owner or lab organization, package name, author order and code license. Create a `parlportraits` repository under that account, then push the starter after the team’s review. Add the project URLs and approved authors and code license to `pyproject.toml`.
2. In the repository, go to **Settings → Pages**. Select **Deploy from a branch**, choose `main` and `/docs`, and save. [GitHub Pages setup](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
3. Update the site and README to use the real `OWNER/REPO` and published dataset tag when available. Record the citation with the team’s approved authors, title, date, tag and release URL.

## Prepare a Vietnam pilot release

1. Select one reviewed Vietnam roster and record its legislature, term and snapshot date. Export publication-ready columns from the master workbook following [the schema and crosswalk](schema.md). Join image records to the roster by `politician_id`. Review the fields and check sources and missing values before export.
2. Add the public image references to `VN-image-index.csv`. For each cleared image, record the applicable terms and required attribution and stage the reviewed file. If reuse rights remain unresolved, a source-page reference can appear in the index with an empty `archive_path`. Image terms can vary by source. [U.S. Copyright Office photograph guidance](https://www.copyright.gov/registration/photographs/)
3. Arrange the CSVs as `release-input/VN-roster.csv` and `release-input/VN-image-index.csv`. Put only the cleared portrait files in `release-input/portraits/VN/`, with filenames matching `archive_path`. The directory is optional for a release without a portrait archive.
4. Build the release assets with the command below. The script checks CSV headers, row IDs, image-to-roster links, publication fields for cleared images and the exact list of staged portrait files. It writes the manifest and the country assets together. Review coverage and the applicable terms separately. Each GitHub Release asset must be under 2 GiB. [GitHub Releases limits](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)

```bash
python tools/prepare_release.py --input release-input \
  --output release-assets/data-v1.0.0 --version data-v1.0.0
```

5. Create a draft GitHub Release for `data-v1.0.0` in the approved repository. Attach every generated asset. Add release notes with the snapshot date, chamber and term, row and photo counts, missingness, source coverage, code and data terms, and citation. After the team publishes the release, run the public download command from a clean folder. Keep tags and their assets stable and issue a new dataset tag for corrections.

## Publish the Python package

Build and check the wheel and source distribution from a clean checkout. Set the team-approved package metadata before submitting an external release.

```bash
python -m pip install build twine
python -m build
python -m twine check --strict dist/*
python -m twine upload --repository testpypi dist/*
```

TestPyPI requires a separate account and project upload credential. In a fresh virtual environment, test the exact version you uploaded and run the demo. The commands below use the starter version.

```bash
python -m pip install --index-url https://test.pypi.org/simple/ --no-deps parlportraits==0.1.0.dev0
parlportraits download --country VN --version demo --output data
```

For the first stable release, set the approved version and publish through the team’s PyPI account. PyPI’s recommended method is Trusted Publishing from GitHub Actions. Configure the publisher with the approved GitHub owner, repository, workflow filename and environment. Use the official workflow guide to set up build and publish jobs. After publishing, test `python -m pip install parlportraits` and the pinned dataset download in a fresh environment. [TestPyPI guide](https://packaging.python.org/en/latest/guides/using-testpypi/) · [PyPI Trusted Publishing](https://docs.pypi.org/publishing/publishing-to-pypi/) · [GitHub Actions packaging guide](https://packaging.python.org/en/latest/guides/publishing-package-distribution-releases-using-github-actions-ci-cd-workflows/)
