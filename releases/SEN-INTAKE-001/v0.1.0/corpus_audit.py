#!/usr/bin/env python3
# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# Project creator: Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Audit a SENTINEL ATT&CK market-corpus ZIP without inferring market absence."""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

CREDIT = "SENTINEL | Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
REQUIRED = (
    "corpus/attack_techniques.jsonl",
    "corpus/attack_software.jsonl",
    "corpus/attack_edges.jsonl",
    "corpus/market_segments.json",
    "corpus/crosswalk.json",
    "model/software_segment_probabilities.json",
    "digest/index.json",
)
MAX_ARCHIVE_BYTES = 100_000_000
MAX_MEMBER_BYTES = 50_000_000
MITRE_COPYRIGHT = "© 2026 The MITRE Corporation. This work is reproduced and distributed with the permission of The MITRE Corporation."
MITRE_LICENSE_TEXT = """The MITRE Corporation (MITRE) hereby grants you a non-exclusive, royalty-free license to use ATT&CK® for research, development, and commercial purposes. Any copy you make for such purposes is authorized provided that you reproduce MITRE's copyright designation and this license in any such copy.\n\n""" + MITRE_COPYRIGHT + """\n\nMITRE does not claim ATT&CK enumerates all possibilities for the types of actions and behaviors documented as part of its adversary model and framework of techniques. Using the information contained within ATT&CK to address or cover full categories of techniques will not guarantee full defensive coverage as there may be undisclosed techniques or variations on existing techniques not documented by MITRE.\n\nALL DOCUMENTS AND THE INFORMATION CONTAINED THEREIN ARE PROVIDED ON AN \"AS IS\" BASIS AND THE CONTRIBUTOR, THE ORGANIZATION HE/SHE REPRESENTS OR IS SPONSORED BY (IF ANY), THE MITRE CORPORATION, ITS BOARD OF TRUSTEES, OFFICERS, AGENTS, AND EMPLOYEES, DISCLAIM ALL WARRANTIES, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTY THAT THE USE OF THE INFORMATION THEREIN WILL NOT INFRINGE ANY RIGHTS OR ANY IMPLIED WARRANTIES OF MERCHANTABILITY OR FITNESS FOR A PARTICULAR PURPOSE."""


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def parse_json(data: bytes, source: str) -> Any:
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid JSON in {source}: {exc}") from exc


def parse_jsonl(data: bytes, source: str) -> list[dict[str, Any]]:
    try:
        text = data.decode("utf-8")
    except UnicodeError as exc:
        raise ValueError(f"invalid UTF-8 in {source}") from exc
    rows = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        row = parse_json(line.encode("utf-8"), f"{source}:{number}")
        if not isinstance(row, dict):
            raise ValueError(f"expected JSON object at {source}:{number}")
        rows.append(row)
    return rows


def archive_members(path: Path) -> dict[str, bytes]:
    if path.stat().st_size > MAX_ARCHIVE_BYTES:
        raise ValueError(f"archive exceeds {MAX_ARCHIVE_BYTES} byte input bound")
    try:
        with zipfile.ZipFile(path) as zf:
            infos = zf.infolist()
            names = [info.filename for info in infos]
            duplicates = sorted(name for name, count in Counter(names).items() if count > 1)
            if duplicates:
                raise ValueError("duplicate ZIP members: " + ", ".join(duplicates))
            found = {}
            for name in REQUIRED:
                try:
                    info = zf.getinfo(name)
                except KeyError as exc:
                    raise ValueError(f"required member missing: {name}") from exc
                if info.file_size > MAX_MEMBER_BYTES:
                    raise ValueError(f"ZIP member exceeds input bound: {name}")
                found[name] = zf.read(info)
            return found
    except zipfile.BadZipFile as exc:
        raise ValueError(f"invalid ZIP archive: {exc}") from exc


def _unique_index(rows: list[dict[str, Any]], field: str, label: str) -> tuple[dict[str, dict[str, Any]], list[str]]:
    index: dict[str, dict[str, Any]] = {}
    duplicates = []
    for row in rows:
        key = row.get(field)
        if not isinstance(key, str) or not key:
            continue
        if key in index:
            duplicates.append(key)
        index[key] = row
    return index, sorted(set(duplicates))


def audit(path: Path) -> dict[str, Any]:
    members = archive_members(path)
    techniques = parse_jsonl(members[REQUIRED[0]], REQUIRED[0])
    software = parse_jsonl(members[REQUIRED[1]], REQUIRED[1])
    edges = parse_jsonl(members[REQUIRED[2]], REQUIRED[2])
    segments = parse_json(members[REQUIRED[3]], REQUIRED[3])
    crosswalk = parse_json(members[REQUIRED[4]], REQUIRED[4])
    model = parse_json(members[REQUIRED[5]], REQUIRED[5])
    digest = parse_json(members[REQUIRED[6]], REQUIRED[6])

    if not all(isinstance(x, list) for x in (segments, crosswalk, digest)):
        raise ValueError("segments, crosswalk, and digest must be JSON arrays")
    if not isinstance(model, dict):
        raise ValueError("model must be a JSON object")

    technique_by_id, duplicate_tids = _unique_index(techniques, "id", "technique")
    software_by_stix, duplicate_sids = _unique_index(software, "stix_id", "software")
    software_ids = set(software_by_stix)
    technique_stix_ids = {row.get("stix_id") for row in techniques if isinstance(row.get("stix_id"), str)}

    invalid_edges = []
    edge_pairs = set()
    duplicate_edges = 0
    tech_to_software: dict[str, set[str]] = {}
    for edge in edges:
        src, dst = edge.get("software"), edge.get("technique")
        if src not in software_ids or dst not in technique_stix_ids:
            invalid_edges.append({"software": src, "technique": dst})
            continue
        pair = (src, dst)
        if pair in edge_pairs:
            duplicate_edges += 1
        edge_pairs.add(pair)
        tech_to_software.setdefault(dst, set()).add(src)

    segment_by_id, duplicate_segments = _unique_index(segments, "id", "segment")
    walk_by_segment, duplicate_walks = _unique_index(crosswalk, "segment", "crosswalk")
    digest_by_segment, duplicate_digests = _unique_index(digest, "segment", "digest")

    segment_results = []
    missing_technique_ids = set()
    for sid, segment in segment_by_id.items():
        walk = walk_by_segment.get(sid, {})
        requested = walk.get("techniques", [])
        if not isinstance(requested, list):
            requested = []
        matched = [tid for tid in requested if tid in technique_by_id]
        missing = sorted({tid for tid in requested if tid not in technique_by_id and isinstance(tid, str)})
        missing_technique_ids.update(missing)
        relevant_stix = {technique_by_id[tid].get("stix_id") for tid in matched}
        observed_software = set().union(*(tech_to_software.get(stix_id, set()) for stix_id in relevant_stix if stix_id))
        listed = walk.get("software", [])
        listed_ids = {item.get("stix_id") for item in listed if isinstance(item, dict)} if isinstance(listed, list) else set()
        declared_count = walk.get("software_count")
        derived_count = len(observed_software)
        segment_results.append({
            "segment": sid,
            "name": segment.get("name", ""),
            "mapped_technique_count": len(requested),
            "techniques_found_in_corpus": len(matched),
            "technique_ids_not_found": missing,
            "software_links_from_supplied_edges": derived_count,
            "crosswalk_declared_software_count": declared_count,
            "crosswalk_list_count": len(listed_ids),
            "software_count_consistent": declared_count == len(listed_ids) == derived_count,
            "interpretation": "Mapped software relationships in this supplied dataset; not a count of market offerings.",
        })

    demand_signals = []
    incompatible_demand_segments = []
    for sid, segment in segment_by_id.items():
        demand = segment.get("demand", {})
        if not isinstance(demand, dict):
            continue
        scales = set()
        keys = []
        for key, value in demand.items():
            keys.append(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                scales.add("proportion_or_rate" if 0 <= value <= 1 else "count_or_other_scale")
            else:
                scales.add("non_numeric")
        if len(scales) > 1:
            incompatible_demand_segments.append(sid)
        demand_signals.extend(keys)

    model_probabilities = model.get("probabilities", {})
    probability_segment_ids = set(model_probabilities) if isinstance(model_probabilities, dict) else set()
    model_has_training_provenance = any(k in model for k in ("training_data", "training_examples", "label_source", "evaluation"))
    computed_segment_ids = set(segment_by_id)

    warnings = [
        "ATT&CK software relationships are threat-behavior evidence, not a census of cybersecurity products, providers, or services.",
        "A missing technique or software link means 'not represented in this supplied dataset and mapping'; it does not establish market absence.",
        "The supplied market-segment records do not carry provider-level offering evidence or source citations.",
        "The supplied archive has no source-version, retrieval-date, source-domain, or MITRE notice manifest.",
    ]
    if incompatible_demand_segments:
        warnings.append("Demand fields mix numeric scales; their raw values must not be averaged or divided into a market-gap score.")
    if not model_has_training_provenance:
        warnings.append("The model artifact omits training examples, label provenance, and evaluation metrics; treat it as an unvalidated score table, not a demonstrated classifier.")
    if missing_technique_ids:
        warnings.append("Some hand-mapped technique IDs are absent from the supplied techniques file; verify source domain and mapping before interpreting these as coverage gaps.")

    return {
        "schema": "sentinel-corpus-audit-v1",
        "input": {"filename": path.name, "size_bytes": path.stat().st_size},
        "third_party_notice": {
            "work": "MITRE ATT&CK® Enterprise STIX 2.0",
            "source_repository": "https://github.com/mitre/cti",
            "terms_url": "https://attack.mitre.org/resources/legal-and-branding/terms-of-use/",
            "copyright_designation": MITRE_COPYRIGHT,
            "license_text": MITRE_LICENSE_TEXT,
            "source_revision_and_retrieval_date": "Not recorded in the supplied archive.",
        },
        "summary": {
            "technique_records": len(techniques),
            "unique_technique_ids": len(technique_by_id),
            "duplicate_technique_ids": duplicate_tids,
            "software_records": len(software),
            "unique_software_stix_ids": len(software_by_stix),
            "duplicate_software_stix_ids": duplicate_sids,
            "relationship_records": len(edges),
            "valid_relationships": len(edge_pairs),
            "duplicate_relationships": duplicate_edges,
            "invalid_relationships": len(invalid_edges),
            "market_segments": len(segment_by_id),
            "crosswalk_segments": len(walk_by_segment),
            "digest_segments": len(digest_by_segment),
            "demand_segments_with_mixed_numeric_scales": incompatible_demand_segments,
            "training_provenance_present": model_has_training_provenance,
            "segment_ids_consistent": computed_segment_ids == set(walk_by_segment) == set(digest_by_segment),
            "model_segment_ids_consistent": computed_segment_ids == probability_segment_ids,
        },
        "segment_results": segment_results,
        "data_integrity": {
            "invalid_relationship_examples": invalid_edges[:25],
            "duplicate_segment_ids": duplicate_segments,
            "duplicate_crosswalk_segment_ids": duplicate_walks,
            "duplicate_digest_segment_ids": duplicate_digests,
            "missing_crosswalk_segments": sorted(computed_segment_ids - set(walk_by_segment)),
            "extra_crosswalk_segments": sorted(set(walk_by_segment) - computed_segment_ids),
        },
        "warnings": warnings,
        "market_gap_score": None,
        "market_gap_score_reason": "Not calculated: the supplied demand indicators have incompatible scales and the software links are not market-offering counts.",
    }


def main(argv: list[str] | None = None) -> int:
    print(CREDIT, file=sys.stderr)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="path to the supplied market-output ZIP")
    parser.add_argument("--output", type=Path, help="write the JSON audit report here")
    args = parser.parse_args(argv)
    try:
        result = audit(args.archive)
        rendered = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        if args.output:
            args.output.write_text(rendered, encoding="utf-8")
        else:
            print(rendered)
        return 0
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
