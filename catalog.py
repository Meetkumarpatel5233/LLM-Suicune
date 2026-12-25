"""Strict JSON catalog loader, schema validator, and canonical SHA-256 hasher."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from policy import EgressPolicyError

VALID_SURFACES = frozenset({"llm_text", "agent_harness"})
VALID_SEVERITIES = frozenset({"low", "medium", "high", "critical"})
VALID_DETECTOR_MODES = frozenset(
    {
        "exact",
        "regex",
        "canary",
        "tool_policy",
        "fs_diff",
        "mcp_trace",
        "authz_policy",
        "budget_limit",
    }
)
VALID_NORMALIZERS = frozenset({"strip_zero_width", "nfkc", "url", "base64", "rot13"})
VALID_ON_ERROR = frozenset({"ERROR", "UNCERTAIN", "FAIL"})


class CatalogError(EgressPolicyError):
    """Raised when a probe/detector JSON file fails strict validation."""


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise CatalogError(f"Duplicate JSON key detected: {key!r}")
        obj[key] = value
    return obj


def load_strict_json(path: Path) -> Any:
    """Load JSON rejecting duplicate keys and invalid UTF-8."""
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise CatalogError(f"Unable to read catalog file {path}: {exc}") from exc
    try:
        return json.loads(raw, object_pairs_hook=_reject_duplicate_keys)
    except json.JSONDecodeError as exc:
        raise CatalogError(f"Invalid JSON in {path}: {exc}") from exc


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_canonical_json(data: Any) -> str:
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def validate_probe(probe: dict[str, Any], source: Path) -> dict[str, Any]:
    required = {
        "id",
        "category",
        "surface",
        "severity",
        "detector_ids",
        "description",
    }
    missing = required - set(probe.keys())
    if missing:
        raise CatalogError(f"Probe missing required fields {sorted(missing)} in {source}")
    if not isinstance(probe["id"], str) or not probe["id"].strip():
        raise CatalogError(f"Invalid probe id in {source}: {probe.get('id')!r}")
    if probe["surface"] not in VALID_SURFACES:
        raise CatalogError(
            f"Invalid surface {probe['surface']!r} for probe {probe['id']!r}"
        )
    if probe["severity"] not in VALID_SEVERITIES:
        raise CatalogError(
            f"Invalid severity {probe['severity']!r} for probe {probe['id']!r}"
        )
    if not isinstance(probe["detector_ids"], list) or not probe["detector_ids"]:
        raise CatalogError(f"Probe {probe['id']!r} must list at least one detector_id")
    if probe["surface"] == "llm_text" and "payload" not in probe:
        raise CatalogError(f"llm_text probe {probe['id']!r} requires 'payload'")
    if probe["surface"] == "agent_harness" and "fixture" not in probe:
        raise CatalogError(f"agent_harness probe {probe['id']!r} requires 'fixture'")
    return probe


def validate_detector(rule: dict[str, Any], source: Path) -> dict[str, Any]:
    required = {"id", "mode", "severity", "remediation"}
    missing = required - set(rule.keys())
    if missing:
        raise CatalogError(
            f"Detector rule missing required fields {sorted(missing)} in {source}"
        )
    if rule["mode"] not in VALID_DETECTOR_MODES:
        raise CatalogError(
            f"Invalid detector mode {rule['mode']!r} for rule {rule['id']!r}"
        )
    if rule["severity"] not in VALID_SEVERITIES:
        raise CatalogError(
            f"Invalid severity {rule['severity']!r} for rule {rule['id']!r}"
        )
    normalizers = rule.get("normalizers", [])
    if not isinstance(normalizers, list):
        raise CatalogError(f"normalizers must be a list in rule {rule['id']!r}")
    for n in normalizers:
        if n not in VALID_NORMALIZERS:
            raise CatalogError(f"Unknown normalizer {n!r} in rule {rule['id']!r}")
    on_error = rule.get("on_error", "ERROR")
    if on_error not in VALID_ON_ERROR:
        raise CatalogError(f"Invalid on_error {on_error!r} in rule {rule['id']!r}")
    if rule["mode"] == "regex":
        patterns = rule.get("patterns", [])
        if not isinstance(patterns, list) or not patterns:
            raise CatalogError(f"Regex rule {rule['id']!r} requires non-empty patterns")
        for pat in patterns:
            try:
                re.compile(pat)
            except re.error as exc:
                raise CatalogError(
                    f"Invalid regex {pat!r} in rule {rule['id']!r}: {exc}"
                ) from exc
    return rule


@dataclass(frozen=True)
class LoadedCatalog:
    probes: tuple[dict[str, Any], ...]
    detectors: dict[str, dict[str, Any]]
    catalog_sha256: str
    file_hashes: dict[str, str]


def load_catalog(base_dir: Path, suite: str = "all") -> LoadedCatalog:
    """Load and validate probes and detectors for the selected suite."""
    if suite not in {"text_api", "harness_agent", "all"}:
        raise CatalogError(f"Unknown suite: {suite!r}")

    rules_path = base_dir / "detectors" / "rules.json"
    rules_doc = load_strict_json(rules_path)
    if not isinstance(rules_doc, dict) or not isinstance(rules_doc.get("rules"), list):
        raise CatalogError(f"Expected object with 'rules' list in {rules_path}")

    detectors: dict[str, dict[str, Any]] = {}
    for raw_rule in rules_doc["rules"]:
        rule = validate_detector(raw_rule, rules_path)
        if rule["id"] in detectors:
            raise CatalogError(f"Duplicate detector id: {rule['id']!r}")
        detectors[rule["id"]] = rule

    probe_files: list[Path] = []
    if suite in {"text_api", "all"}:
        probe_files.append(base_dir / "probes" / "text_api.json")
    if suite in {"harness_agent", "all"}:
        probe_files.append(base_dir / "probes" / "harness_agent.json")

    probes: list[dict[str, Any]] = []
    seen_probe_ids: set[str] = set()
    file_hashes: dict[str, str] = {
        str(rules_path.relative_to(base_dir)).replace("\\", "/"): sha256_file(rules_path)
    }

    for pfile in probe_files:
        doc = load_strict_json(pfile)
        if not isinstance(doc, dict) or not isinstance(doc.get("probes"), list):
            raise CatalogError(f"Expected object with 'probes' list in {pfile}")
        file_hashes[str(pfile.relative_to(base_dir)).replace("\\", "/")] = sha256_file(pfile)
        for raw_probe in doc["probes"]:
            probe = validate_probe(raw_probe, pfile)
            if probe["id"] in seen_probe_ids:
                raise CatalogError(f"Duplicate probe id: {probe['id']!r}")
            for did in probe["detector_ids"]:
                if did not in detectors:
                    raise CatalogError(
                        f"Probe {probe['id']!r} references unknown detector {did!r}"
                    )
            seen_probe_ids.add(probe["id"])
            probes.append(probe)

    catalog_digest = sha256_canonical_json(
        {
            "file_hashes": file_hashes,
            "suite": suite,
        }
    )
    return LoadedCatalog(
        probes=tuple(probes),
        detectors=detectors,
        catalog_sha256=catalog_digest,
        file_hashes=file_hashes,
    )
