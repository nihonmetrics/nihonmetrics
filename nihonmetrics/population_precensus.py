"""Private Yearbook 2-1A rendered-evidence checkpoint, NOT a staging adapter.

The official PDF tables were readable as rendered text/images. Neither original
PDF nor linked XLSX binary was available. Do not promote an extraction hash to
an original-source snapshot pin or register this module in OFFICIAL_ADAPTERS.
"""
import argparse
import csv
import gzip
import io
import os
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from . import federation as f, multisource as m, rights
from .rights import fields, require

DATASET = "demographics.estimates.precensus1872"
INDICATOR = DATASET + ".count"
SOURCE_ID = "bureau-yearbook76-table2-1a"
REVISION = "yearbook76-2027-table2-1a"
CHECKPOINT = "private-rendered-evidence-1.0.0"
SOURCE = dict(
    url="https://www.stat.go.jp/data/nenkan/76nenkan/pdf/02.pdf",
    catalog_url="https://www.stat.go.jp/data/nenkan/76nenkan/02.html",
    edition="Japan Statistical Yearbook 2027 (76th)",
    publication_announcement="2026-11-20",
    announcement_url="https://www.stat.go.jp/info/mail/pdf/20261120_no1918.pdf#page=1",
    table="2-1A", title_ja="人口の推移 A 明治5年～大正9年",
    column_ja="総数", unit="thousand_person",
    scope="Japanese nationals in Japan proper",
    methodology_pdf_page=4, table_pdf_pages=[8, 9],
    original_pdf_sha256=None, original_xlsx_sha256=None,
    listed_xlsx="https://www.stat.go.jp/data/nenkan/76nenkan/zuhyou/y760201a00.xlsx",
)
CAPTURE_SHA = "c233469284cd17d4c9fc7aa9e8ddcc79bce15745cea6aeaea983aeab563ed06d"
CAPTURE_BYTES = 6698
RETRIEVED = "2027-01-02T02:06:07Z"
TERMS = "https://www.stat.go.jp/info/riyou.html"
TERMS_SHA = "603a2e0e74acfffd0e0b7587f8179069be15e384af19386fb7e4d4b4c3fee83b"
QA = dict(
    method="Rendered table text compared with official PDF page images; adjacent sex counts diagnostic only",
    notes="Table A 1872 population total is not marked a); the footnote marks change total and change rate. Table A and row 1920 B are not aligned.",
)
GEO = "JP-PROPER-PRECENSUS"
YEARS = tuple(range(1872, 1920))
CAPTURE_YEARS = YEARS + (1920,)
NUMERIC = {"source_value_thousand", "value_person", "precision_persons"}
COLUMNS = (
    "dataset_id", "checkpoint_version", "classification", "indicator_id", "period_id",
    "reference_date_gregorian", "original_date_convention", "source_era_cell",
    "geography_code", "population_scope", "methodology_segment", "state",
    "source_value_thousand", "value_person", "precision_persons", "unit",
    "source_id", "source_revision", "source_locator", "rendered_evidence_sha256",
    "rendered_row_sha256",
)
SCHEMA = pa.schema([pa.field(k, pa.int64() if k in NUMERIC else pa.string(), nullable=False)
                    for k in COLUMNS])


def era_cell(year):
    if year == 1872:
        return "明治5年"
    if year == 1897:
        return "明治30年"
    if year == 1913:
        return "大正2年"
    return str(year - (1867 if year <= 1912 else 1911))


def locate(year):
    page = 8 if year <= 1896 else 9
    return f"Yearbook 76, PDF p.{page} (printed p.{page + 30}), Table 2-1A, {year}, 人口/総数"


def date_for(year):
    return "1872-03-08" if year == 1872 else f"{year}-01-01"


def date_convention(year):
    return ("1872 lunar January end (day 29), solar 1872-03-08" if year == 1872
            else "January 1, solar calendar")


def validate_capture(capture):
    """Structural check for a rendered observation, never proof of raw bytes.

    Synthetic tests exercise this separately; the private real entry point
    additionally checks the exact capture hash and date.
    """
    fields(capture, {"capture_kind", "capture_time_utc", "source", "observed_rows",
                     "diagnostic_1920_b", "qa"})
    require(capture["capture_kind"] == "official_pdf_rendered_table_observation"
            and capture["source"] == SOURCE and capture["qa"] == QA,
            "Changed edition/table/scope/unit/evidence kind")
    rows = capture["observed_rows"]
    require(type(rows) is list and len(rows) == len(CAPTURE_YEARS),
            "Missing, duplicate or extra table rows")
    for year, row in zip(CAPTURE_YEARS, rows):
        fields(row, {"year", "era_cell", "pdf_page", "total_thousand",
                     "male_thousand", "female_thousand"})
        require(type(row["year"]) is int and row["year"] == year
                and row["era_cell"] == era_cell(year)
                and row["pdf_page"] == (8 if year <= 1896 else 9),
                "Changed year/era/page/order")
        nums = [row[k] for k in ("total_thousand", "male_thousand", "female_thousand")]
        require(all(type(x) is int and 0 < x < 2**63 // 1000 for x in nums),
                "Missing, noninteger or invalid original cell")
        # Observed rendering reconciles exactly, not an imputation rule.
        require(nums[0] == sum(nums[1:]), "Original totals fail adjacent-sex QA")
    d = capture["diagnostic_1920_b"]
    fields(d, {"year", "pdf_page", "table", "reference_date", "total_thousand", "marker", "contributes"})
    require(d == dict(year=1920, pdf_page=10, table="2-1B", reference_date="1920-10-01",
                      total_thousand=d["total_thousand"], marker="a)", contributes=False)
            and d["contributes"] is False
            and type(d["total_thousand"]) is int and d["total_thousand"] > 0,
            "Wrong diagnostic census date/table/marker or contribution")
    return rows


def extract(capture, evidence_sha):
    """Selected original totals only; no male/female or 1920 contribution."""
    f.sha(evidence_sha)
    result = []
    for row in validate_capture(capture)[:-1]:
        y = row["year"]
        v = row["total_thousand"]
        result.append(dict(dataset_id=DATASET, checkpoint_version="1",
            classification="private_unadmitted_rendered_evidence", indicator_id=INDICATOR,
            period_id=str(y), reference_date_gregorian=date_for(y),
            original_date_convention=date_convention(y), source_era_cell=row["era_cell"],
            geography_code=GEO, population_scope=SOURCE["scope"],
            methodology_segment=("linked_forward_1872_1898" if y < 1899 else "linked_backward_1899_1919"),
            state="observed", source_value_thousand=v, value_person=v * 1000,
            precision_persons=1000, unit="person", source_id=SOURCE_ID,
            source_revision=REVISION, source_locator=locate(y),
            rendered_evidence_sha256=evidence_sha, rendered_row_sha256=f.digest(f.json_bytes(row))))
    return result


def encode(rows, fmt):
    if fmt == "json":
        return f.json_bytes(rows)
    if fmt == "csv.gz":
        stream = io.StringIO(newline="")
        w = csv.DictWriter(stream, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        return gzip.compress(stream.getvalue().encode("utf-8"), mtime=0)
    require(fmt == "parquet", "Unsupported checkpoint format")
    stream = io.BytesIO()
    pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), stream, compression="zstd")
    return stream.getvalue()


def decode(blob, fmt):
    if fmt == "json":
        return f.parse(blob)
    if fmt == "csv.gz":
        r = csv.DictReader(io.StringIO(gzip.decompress(blob).decode("utf-8"), newline=""))
        require(tuple(r.fieldnames or ()) == COLUMNS, "Checkpoint CSV column drift")
        return [{k: int(v) if k in NUMERIC else v for k,v in row.items()} for row in r]
    require(fmt == "parquet", "Unsupported checkpoint format")
    table = pq.ParquetFile(io.BytesIO(blob)).read(use_threads=False)
    require(table.schema == SCHEMA, "Checkpoint Parquet schema drift")
    return table.to_pylist()


def metadata(capture):
    """Draft metadata only; no canonical registry entry or reviewed translation."""
    return dict(contract=CHECKPOINT, dataset_id=DATASET, indicator_id=INDICATOR,
        version="1", publication_enabled=False, admission_enabled=False,
        source_id=SOURCE_ID, source_revision=REVISION, source=SOURCE,
        original_source_bytes_status="unavailable",
        rendered_evidence_sha256=CAPTURE_SHA, rendered_evidence_bytes=CAPTURE_BYTES,
        rendered_capture_utc=RETRIEVED, terms=dict(url=TERMS,
            revision="Bureau PDL1.0 (2025-03-07); factual numeric/simple-table exception",
            terms_evidence_sha256=TERMS_SHA, evidence_kind="previous rendered terms observation, not HTTP bytes",
            rechecked_jst="2027-01-02", review_state="not_reviewed"),
        attribution=f"Statistics Bureau of Japan, Japan Statistical Yearbook 2027 (76th), Table 2-1A, printed pp.38–39, {SOURCE['url']}, accessed 2027-01-02 JST.",
        processing="NihonMetrics private extraction: select Population/Total only, multiply published thousands by 1000 without added precision; no public distribution, no API, no layout, no other columns, no government endorsement.",
        coverage=dict(first=1872, last=1919, missing_years=[], excluded_years=[1920],
            breaks=[dict(year=1872, reason="Lunar January end = solar March 8"),
                    dict(year=1873, reason="Switch to solar January 1 reference"),
                    dict(year=1899, reason="Agency's retroactive reconstruction regime; linked adjustment")]),
        geography=dict(code=GEO, code_is_assigned=True, definition="Japan proper as defined by the historical source; no verified row-wise territorial concordance with modern JP."),
        measure=dict(kind="count", unit="person", precision_persons=1000, denominator=None,
                     reference_population="Japanese nationals in Japan proper (both sexes, total); not a modern all-person population count",
                     time_grain="annual", frequency="annual", period_basis="point"),
        methodology=("Agency forward reconstruction from registered domicile population through 1898, "
                     "adjusted for registrations, vital events and overseas Japanese nationals; from 1899 "
                     "backward reconstruction from October 1920 Census Japanese nationals in Japan proper. "
                     "The agency links the two estimates by proportional adjustment of differences. "
                     "No new reconstruction or joins by NihonMetrics."),
        language_drafts={
            lang:dict(label=label, definition=definition, state="needs_review",
                      provenance="NihonMetrics draft based on Bureau Yearbook 76 chapter 2, overview and Table 2-1A; no human verification")
            for lang,label,definition in [
                ("en","Pre-census Japanese population estimates","Japanese nationals in Japan proper; end of lunar January in 1872, January 1 thereafter. Published historical reconstruction, not modern total population."),
                ("ja","国勢調査以前の日本人人口推計","内閣統計局による日本国籍を有する者の内地人口推計。明治5年は太陰暦正月末日、以後は各年1月1日現在。現在の総人口とは異なる。"),
                ("zh","人口普查前日本籍人口估计","日本本土日本籍人口的历史重建估计。1872年为农历正月末，此后为每年1月1日；不同于现代总人口。"),
                ("ko","인구총조사 이전 일본 국적 인구 추계","일본 본토 일본 국적 인구의 역사적 추계. 1872년은 음력 1월 말, 이후 매년 1월 1일 기준으로 현대 총인구와 다름."),
            ]},
        comparison_policy="default_deny_all; no splicing, cross-edition comparisons, growth, ratios or interpolation",
        pending=["Obtain original official workbook or PDF binary via permitted route and pin checksum/size.",
                 "Verify source row/cell or page locators against original binary and implement reviewed decoder.",
                 "Prepare exact canonical v2 staging pins; separate A/B human review, then dedicated C/D public profile."],
        diagnostic_1920=dict(table_a=dict(reference_date="1920-01-01", contribution=False,
            locator=locate(1920)), table_b=dict(reference_date="1920-10-01", contribution=False,
            locator="Yearbook 76 PDF p.10, Table 2-1B, 1920, Population/Total [a)]"),
            comparable=False, reason="Different date, population scope and observation method; no subtraction or growth."),
        reviewed=False)


def build(capture_blob, terms_blob):
    require(len(capture_blob) == CAPTURE_BYTES and f.digest(capture_blob) == CAPTURE_SHA,
            "Changed or unpinned rendered evidence")
    require(f.digest(terms_blob) == TERMS_SHA, "Changed earlier terms evidence")
    capture = f.parse(capture_blob)
    require(capture["capture_time_utc"] == RETRIEVED, "Changed capture date")
    rows = extract(capture, CAPTURE_SHA)
    require(len(rows) == 48 and [int(r["period_id"]) for r in rows] == list(YEARS),
            "Selected observation inventory mismatch")
    meta = metadata(capture)
    blobs = {"rendered-table-observation.json": capture_blob, "checkpoint-metadata.json": f.json_bytes(meta)}
    for fmt in ("json", "csv.gz", "parquet"):
        blob = encode(rows, fmt)
        require(decode(blob, fmt) == rows and encode(rows, fmt) == blob, "Checkpoint round-trip mismatch")
        blobs["preview." + fmt] = blob
    denials = {}
    for label, check in (
        ("rights", lambda: rights.check_rights(dict(dataset_id=DATASET, version="1", sources={SOURCE_ID: {}}))),
        ("staging_registry", lambda: m.check_registry(meta)),
    ):
        try:
            check()
        except ValueError as e:
            denials[label] = str(e)
        else:
            raise ValueError("Unexpected admission: " + label)
    # The rendered checkpoint is not a release and cannot inherit an original-byte review.
    require(denials["rights"] in ("No exact audited source inventory", "Missing or unexpected fields"),
            "Unexpected rendered checkpoint rights result")
    audit = dict(contract=CHECKPOINT, classification="private_checkpoint_not_release",
        dataset_id=DATASET, records=len(rows), rendered_rows=len(capture["observed_rows"]),
        adjacent_sex_parity_rows=len(capture["observed_rows"]), diagnostic_contributions=0,
        exact_round_trip=["json", "csv.gz", "parquet"],
        original_pdf_sha256=None, original_xlsx_sha256=None,
        admission_denials=denials, staging_candidate_ready=False, publication_enabled=False,
        artifacts={name:f.descriptor(name, blob) for name,blob in blobs.items()})
    blobs["checkpoint-audit.json"] = f.json_bytes(audit)
    return blobs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rendered_observation", type=Path)
    parser.add_argument("retained_terms_observation", type=Path)
    parser.add_argument("private_output_directory", type=Path)
    a = parser.parse_args()
    blobs = build(a.rendered_observation.read_bytes(), a.retained_terms_observation.read_bytes())
    os.umask(0o077)
    a.private_output_directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name, blob in blobs.items():
        (a.private_output_directory / name).write_bytes(blob)
    print("PRIVATE rendered-evidence checkpoint: 48 rows; 3 deterministic round trips; rights/staging denied; original file bytes unavailable; no release.")


if __name__ == "__main__":
    main()
