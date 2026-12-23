# Personal Health Analytics

A local-first analytics design for combining journal, activity, wellness, and habit exports. The repository contains a Python journal-analysis prototype with tests and a proposed SQLite pipeline for future imports.

The design keeps raw source records and provenance so derived metrics can be traced back to the original exports. [Working prototype](analyze.py) · [Proposed data model](docs/PROPOSED_DATA_MODEL.md) · [Prototype tests](test_analysis.py)

## Current status

This repository contains planning documents, an export inspector and a legacy journal-analysis prototype. The normalized database, import pipeline, `health` CLI, and dashboard are **planned**. Local inspection covers Journal and one Samsung Health archive. Strava and HabitShare still need representative exports.

- [Source audit](docs/SOURCE_AUDIT.md): verified schema observations and missing evidence.
- [Proposed data model](docs/PROPOSED_DATA_MODEL.md): SQLite entities, provenance, identity, and time handling.
- [Implementation plan](docs/IMPLEMENTATION_PLAN.md): milestones and acceptance criteria.
- [Personal experience vision](docs/PERSONAL_EXPERIENCE_VISION.md): broader integrations and solution engineering portfolio examples.

## Planned architecture

```mermaid
flowchart LR
    A[Immutable local exports] --> B[Import and validation]
    B --> C[Local SQLite database]
    C --> D[Versioned derived features]
    D --> E[Analyses and local reports]
    E --> F[Local Streamlit dashboard]
    E --> G[Explicit sanitized AI export]
```

Python handles ingestion and analysis. GitHub hosts source and documentation; personal analysis runs on your machine. Samsung Health exports are the initial wellness source. Strava begins with bulk exports; HabitShare needs export verification or a manual CSV fallback. Android Health Connect is an optional later export bridge.

## Privacy and interpretation

- No telemetry, automatic cloud upload, or subscription requirement is planned.
- Raw exports, databases, generated reports, personal mappings, credentials, backups, and detailed audits are ignored by Git.
- Public audits disclose schema only, excluding personal counts, dates, findings, and mappings.
- Keep notebooks, real exports, and generated reports under ignored local directories.
- Stage only reviewed paths. Preview them with `git add --dry-run -- <paths>` before staging,
  then review the staged paths and contents with `git diff --cached --name-status` and
  `git diff --cached`. Forced additions bypass ignore rules. Public fixtures must be
  synthetic and reviewed before staging.
- Keep backups outside Git, preferably encrypted, and test restoration of raw sources, database, and configuration.
- AI context exports require deliberate selection and review; omit journal prose, names, and locations by default.

Missing records do not mean zero activity or abstinence. Analyses describe associations with sample sizes, uncertainty, and confounders; they do not establish causation, diagnose conditions, or recommend substance doses.

## Legacy prototype

`analyze.py` reads a Journal v15-style JSON export and produces local aggregates for custom products named Adderall XR and Adderall IR. It uses exported component doses, excludes named other consumers, and retains unknown doses. It is not the planned general importer.

Requires Python 3.10+ and IANA timezone data (`tzdata` on Windows):

```powershell
python -m pip install -r requirements.txt
python analyze.py path/to/export.json --output private/summary.json
python -m unittest test_analysis
```

`comparison.html` requires `__JOURNAL_DATA__` replacement and host styling. It is a template, not a standalone dashboard. Generated copies containing personal data belong in `private/`.

## Inspect a private export

Run the source inspector on an export folder or ZIP before writing an adapter.
By default it inventories only member names, file types, and sizes. If you have
confirmed the header line of your delimited exports, pass its 1-based position
to inspect the column names. Use a private output folder outside the input.

```powershell
python inspect_export.py 'C:/private/samsung-health-export.zip' --output 'C:/private/samsung-inventory.json'
python inspect_export.py 'C:/private/strava-export.zip' --csv-header-row 1 --output 'C:/private/strava-headers.json'
python inspect_export.py 'C:/private/samsung-health-export.zip' --summary-only --output 'C:/private/samsung-summary.json'
```

Use `--summary-only` to review format counts and header-read status without
listing filenames, sizes, unknown extensions, or column values. File counts
still describe the export, so review them before sharing.

The tool streams ZIP member headers directly. JSON and other sidecar
formats contribute only file metadata. Use the header option
only for a known header and review filenames and headers before sharing an
inventory. Source-specific field mappings, units, and overlap still require
a representative export. [Samsung Health export steps](https://www.samsung.com/us/support/answer/ANS10001379/).

## License

The [MIT License](LICENSE) covers the original tools (`analyze.py` and
`inspect_export.py`), the synthetic tests (`test_analysis.py` and
`test_inspect_export.py`), the `comparison.html` template, and
the **Legacy prototype** and **Inspect a private export** usage sections of
this README.

Personal data, real exports, generated health reports, private configuration,
planning and source-audit documents, and third-party materials are outside
this grant. Third-party dependencies, CI actions, and reference checkouts
retain their own licenses.

## Future workflow

After implementation, drop recurring exports into a local inbox, run `health sync`, review `health doctor`, and generate reports. These commands do not exist yet. Adding a metric requires an inspected sample, documented units and mappings, provenance, synthetic fixtures, and missing-data tests.
