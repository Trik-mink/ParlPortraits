# ParlPortraits data schema

Schema version `1` uses UTF-8 CSVs per country. Every country has a roster and an image index. One roster row represents a person in the specified chamber and term for the pilot. `politician_id` must be unique within the country export. Record `country`, `legislature`, chamber and term because coverage can differ across releases. Use empty fields for unavailable or unpublished values. Keep non-Latin text in UTF-8 and retain source spelling.

## Roster

| Released column | Meaning or workbook source |
| --- | --- |
| `politician_id` | Stable identifier for this record from `ASIA_POLITICIANS` or `EU_POLITICIANS`. Preserve identifiers when correcting records. |
| `country` | Two-letter ISO country code normalized from `country`. |
| `chamber` | Name from `legislative chamber`. |
| `legislature` | Legislature or term label from `legislature`. |
| `term_start`, `term_end` | Source-reported term dates. Use ISO `YYYY-MM-DD` for exact dates. Leave blank where exact dates are unavailable. |
| `name_original`, `name_romanized` | Source spelling and documented romanization. |
| `party`, `constituency` | Source-reported public office information. |
| `gender` | Include only when documented by a source. Document the coding method in the release notes. |
| `birth_year` | Source-verified four-digit year if included. |
| `profile_url`, `source_accessed` | Public profile URL and date the source was accessed (`date_accessed` in the workbook). |

Initial public exports use these columns as an explicit allowlist. Keep collector names, internal notes, contact details, quiz materials and image-derived demographic judgments out of the pilot exports. The pilot schema uses birth year and leaves additional demographic fields for the team’s review.

## Image index

Source tabs are `ASIA_IMAGES` and `EU_IMAGES`. Keep an index row for each publicly documented candidate portrait. Use the same `politician_id` as its roster. `image_id` must be unique within the country export.

| Released column | Meaning or workbook source |
| --- | --- |
| `image_id`, `politician_id` | Original keys from the image tabs. |
| `source_page_url` | Public page containing the portrait or attribution. |
| `direct_image_url` | Optional publicly accessible image URL, when appropriate to include. |
| `rights_url` | Public terms or permission source for redistribution. |
| `license`, `attribution` | Verified terms and required credit. Review `copyright_info`, `licence` and `attribution_text` where available. |
| `redistribution_status` | `cleared` for reviewed, redistributable copies. `link_only` for source references. `pending` for unresolved review. |
| `archive_path` | Member filename inside the country ZIP. Fill only for `cleared` records. |

Publish the ZIP only for reviewed files. The filename in `archive_path` should match a staged image file and its ZIP entry exactly. A blank status in the working sheet requires an explicit decision for the release export. Record the roster snapshot date, source coverage, missing values and cleared portrait counts in the release notes.

## Release manifest

Each tagged GitHub Release includes `manifest.json`. It defines `schema_version`, `dataset_version`, and `countries`. Each country lists `roster` and `image_index`, and may list `portraits`. For every asset, the manifest records `file`, `bytes`, and `sha256`. Run `tools/prepare_release.py` to generate it from the files intended for that tag.
