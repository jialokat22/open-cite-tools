# Open Cite Tools

A small, open-source Python toolkit for preparing and checking bibliographic metadata before writing a reference list. It runs offline, requires no API keys, and uses only the Python standard library.

## Features

- Normalize DOI inputs and turn them into resolver links.
- Audit CSV bibliography records for missing fields, malformed DOI syntax, invalid URLs and duplicate DOIs.
- Generate plain-text, APA-inspired citation drafts for journal articles, books and web pages.
- Run built-in unit tests to check the core behavior.

## Getting started

Requirements: Python 3.10 or later. Clone or download this repository; no package installation is required.

```sh
python3 open_cite.py self-test
python3 open_cite.py normalize "doi:10.1234/Example"
python3 open_cite.py audit references.csv
python3 open_cite.py format references.csv
```

The DOI above is a synthetic example, not a verified publication.

### Input format

Use a UTF-8 CSV with a header. The supported columns are:

```csv
type,authors,year,title,container,volume,issue,pages,publisher,doi,url
book,"Rivera, A.",2024,Example title,,,,,Example Press,,
web,Example Organization,2025,Example web page,Example Website,,,,,,https://example.org/
```

The data above are fictional examples. Keep author names in the form you want to cite, including initials and separators. Use `journal`, `book`, or `web` for type. If year is blank, the citation uses n.d. For journals, provide the journal name in container and any available volume, issue and pages. For books, provide publisher.

The audit and format commands exit with a nonzero status when a record needs attention; they do not silently invent missing bibliographic details.

## Limitations

These are drafting and metadata-cleaning tools, not a full citation-style implementation. The DOI validator checks syntax only and does not verify whether a DOI exists. The generated references are plain text and do not implement all APA rules, italics, capitalization, author-list conventions, or special source types. Always verify records and final formatting against your source and style guide.

## Contributing

Bug reports and pull requests are welcome. Please include a minimal example for reported problems, use fictional or public bibliographic data in test fixtures, and run `python3 open_cite.py self-test` before submitting changes.

## License

MIT. See [LICENSE](LICENSE).
