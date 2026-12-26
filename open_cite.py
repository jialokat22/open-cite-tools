#!/usr/bin/env python3
"""Offline DOI and bibliography utilities for Python 3.10+."""
from __future__ import annotations

import argparse
import csv
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import quote, unquote

DOI_PATTERN = re.compile(r"10\.\d{4,9}/\S+", re.I)
DOI_PREFIX = re.compile(r"^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)", re.I)
FIELDS = ("type", "authors", "year", "title", "container", "volume",
          "issue", "pages", "publisher", "doi", "url")


def normalize_doi(value: str) -> str:
    """Return a lowercase bare DOI; reject malformed inputs.

    This checks syntax only, not registration or resolution.
    """
    value = value.strip()
    if DOI_PREFIX.match(value):
        value = unquote(DOI_PREFIX.sub("", value, count=1)).strip()
    if not DOI_PATTERN.fullmatch(value) or any(ord(c) < 32 for c in value):
        raise ValueError(f"Invalid DOI: {value!r}")
    return value.lower()


def doi_url(value: str) -> str:
    """Create a DOI resolver URL."""
    return "https://doi.org/" + quote(normalize_doi(value), safe="/:;()+-._~")


def clean_record(record: dict) -> dict[str, str]:
    return {key: str(record.get(key) or "").strip() for key in FIELDS}


def audit(record: dict) -> list[str]:
    """Report missing or malformed fields without inventing metadata."""
    r = clean_record(record)
    problems = []
    kind = r["type"].lower()
    if kind not in {"journal", "book", "web"}:
        problems.append("type must be journal, book, or web")
    for field in ("authors", "title"):
        if not r[field]:
            problems.append(f"missing {field}")
    if r["year"] and not re.fullmatch(r"\d{4}", r["year"]):
        problems.append("year must contain four digits")
    if kind == "journal" and not r["container"]:
        problems.append("missing journal name (container)")
    if kind == "book" and not r["publisher"]:
        problems.append("missing publisher")
    if kind == "web" and not (r["url"] or r["doi"]):
        problems.append("missing URL or DOI")
    if r["doi"]:
        try:
            normalize_doi(r["doi"])
        except ValueError:
            problems.append("invalid DOI syntax")
    if r["url"] and not re.match(r"^https?://\S+$", r["url"], re.I):
        problems.append("URL must begin with http:// or https://")
    return problems


def draft_citation(record: dict) -> str:
    """Format a plain-text, APA-inspired draft from supplied metadata."""
    r = clean_record(record)
    problems = audit(r)
    if problems:
        raise ValueError("; ".join(problems))
    kind = r["type"].lower()
    authors = r["authors"].rstrip(".")
    year = r["year"] or "n.d."
    title = r["title"].rstrip(".")
    result = f"{authors}. ({year}). {title}."
    if kind == "journal":
        host = r["container"]
        if r["volume"]:
            host += ", " + r["volume"]
            if r["issue"]:
                host += "(" + r["issue"] + ")"
        elif r["issue"]:
            host += ", (" + r["issue"] + ")"
        if r["pages"]:
            host += ", " + r["pages"]
        result += " " + host.rstrip(".") + "."
    elif kind == "book":
        result += " " + r["publisher"].rstrip(".") + "."
    elif r["container"] and r["container"] != r["authors"]:
        result += " " + r["container"].rstrip(".") + "."
    if r["doi"]:
        result += " " + doi_url(r["doi"])
    elif r["url"]:
        result += " " + r["url"]
    return result


def read_csv(path: str) -> list[dict]:
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise ValueError("CSV has no header")
        required = {"type", "authors", "title"}
        if not required.issubset(reader.fieldnames):
            raise ValueError("CSV header must include type, authors and title")
        return list(reader)


def audit_rows(records: list[dict]) -> list[tuple[int, str]]:
    """Return CSV line numbers and problems, including duplicate DOIs."""
    found: dict[str, int] = {}
    issues = []
    for line, record in enumerate(records, start=2):
        issues.extend((line, msg) for msg in audit(record))
        raw = clean_record(record)["doi"]
        if raw:
            try:
                doi = normalize_doi(raw)
            except ValueError:
                continue
            if doi in found:
                issues.append((line, f"DOI duplicates line {found[doi]}"))
            else:
                found[doi] = line
    return issues


class Tests(unittest.TestCase):
    def test_doi(self):
        self.assertEqual(normalize_doi(" HTTPS://DOI.ORG/10.1234/Example "),
                         "10.1234/example")
        self.assertEqual(normalize_doi("doi:10.12345/A%2FB"), "10.12345/a/b")

    def test_invalid(self):
        for value in ("1234/example", "10.1234/", "10.1234/a b"):
            with self.assertRaises(ValueError):
                normalize_doi(value)

    def test_draft(self):
        record = {"type": "book", "authors": "Rivera, A.", "year": "2024",
                  "title": "Example title", "publisher": "Example Press"}
        self.assertEqual(draft_citation(record),
                         "Rivera, A. (2024). Example title. Example Press.")
        record["title"] = ""
        self.assertIn("missing title", audit(record))

    def test_duplicates(self):
        record = {"type": "journal", "authors": "Example, E.",
                  "title": "Sample", "container": "Example Journal",
                  "doi": "10.1234/example"}
        self.assertEqual(audit_rows([record, record]),
                         [(3, "DOI duplicates line 2")])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    norm = sub.add_parser("normalize", help="normalize one DOI")
    norm.add_argument("doi")
    for name in ("audit", "format"):
        cmd = sub.add_parser(name, help=f"{name} a bibliography CSV")
        cmd.add_argument("csv")
    sub.add_parser("self-test", help="run built-in unit tests")
    args = parser.parse_args()
    try:
        if args.command == "normalize":
            print(doi_url(args.doi))
        elif args.command == "self-test":
            result = unittest.TextTestRunner(verbosity=2).run(
                unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
            return 0 if result.wasSuccessful() else 1
        else:
            records = read_csv(args.csv)
            issues = audit_rows(records)
            if issues:
                for line, issue in issues:
                    print(f"Row {line}: {issue}", file=sys.stderr)
                return 1
            if args.command == "format":
                for record in records:
                    print(draft_citation(record))
            else:
                print(f"Audited {len(records)} records: no issues found.")
    except (ValueError, OSError, csv.Error) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
