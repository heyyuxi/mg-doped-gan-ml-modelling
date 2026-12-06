"""Trusted, content-verified run ingestion and finite-sample analysis.

This deliberately lives beside (rather than changing) the permissive legacy CSV
import path. A bundle contains ``records.jsonl``, a reference JSON artifact, a
protocol JSON artifact, the checkpoint bytes, and each row's source bytes.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import shlex
import stat
import tempfile
from contextlib import contextmanager
from typing import Any, Mapping, Sequence

if os.name == "nt":
    import msvcrt
else:
    import fcntl

from gan_mg.phase51 import ContractError, Phase51Record, portable_manifest_path, validate_record
from gan_mg.science.thermo_kernel import matched_k_gap, reference_subtracted_record, summarize_sampled_energies


ENGINE_VERSION = "phase53-run-engine-v2"
MANIFEST_NAME = "run_manifest.json"
_IO_METRICS: dict[str, int] | None = None


def _set_io_metrics(metrics: dict[str, int] | None) -> None:
    global _IO_METRICS
    _IO_METRICS = metrics


def _count_metric(key: str, amount: int = 1) -> None:
    if _IO_METRICS is not None:
        _IO_METRICS[key] = _IO_METRICS.get(key, 0) + amount


def _json_bytes(value: Any) -> bytes:
    raw = (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False) + "\n").encode("utf-8")
    _count_metric("serialization_count")
    _count_metric("serialization_bytes", len(raw))
    return raw


def _sha256_bytes(data: bytes) -> str:
    _count_metric("logical_hash_count")
    _count_metric("logical_hash_bytes", len(data))
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
            _count_metric("logical_bytes_read", len(chunk))
            _count_metric("logical_hash_bytes", len(chunk))
    _count_metric("logical_hash_count")
    return digest.hexdigest()


def _assert_no_reparse_components(path: Path) -> None:
    absolute = Path(os.path.abspath(path))
    for part in (absolute, *absolute.parents):
        if os.path.lexists(part):
            info = os.lstat(part)
            attributes = getattr(info, "st_file_attributes", 0)
            if part.is_symlink() or attributes & getattr(__import__("stat"), "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
                raise ValueError("reparse points are unsupported in trusted paths")


def _atomic_write(path: Path, data: bytes) -> None:
    _assert_no_reparse_components(path)
    _assert_no_reparse_components(path.parent)
    path.parent.mkdir(parents=True, exist_ok=True)
    _assert_no_reparse_components(path.parent)
    fd, name = tempfile.mkstemp(prefix=".phase53-tmp-", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        _count_metric("logical_bytes_written", len(data))
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def _exclusive_lock(path: Path):
    """Acquire a nonblocking OS lock; the OS releases it when a process exits."""
    _assert_no_reparse_components(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    _assert_no_reparse_components(path)
    with path.open("a+b") as stream:
        stream.seek(0, os.SEEK_END)
        if stream.tell() == 0:
            stream.write(b"\0")
            stream.flush()
        stream.seek(0)
        try:
            if os.name == "nt":
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise ValueError("run is already being ingested") from None
        try:
            yield
        finally:
            if os.name == "nt":
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def _read_bytes(path: Path, root: Path) -> bytes:
    """Read once after lexical containment/reparse checks; hash and parse these bytes."""
    lexical_root = Path(os.path.abspath(root))
    lexical_candidate = Path(os.path.abspath(path if path.is_absolute() else lexical_root / path))
    _assert_no_reparse_components(lexical_root)
    _assert_no_reparse_components(lexical_candidate)
    try:
        base = root.resolve(strict=True)
        candidate = lexical_candidate.resolve(strict=True)
    except OSError:
        raise ValueError("contained evidence file is missing or unreadable") from None
    try:
        candidate.relative_to(base)
    except ValueError:
        raise ValueError("evidence path escapes its root") from None
    for part in [candidate, *candidate.parents]:
        if part == base.parent:
            break
        info = os.lstat(part)
        if part.is_symlink() or getattr(info, "st_file_attributes", 0) & getattr(__import__("stat"), "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
            raise ValueError("reparse points are unsupported in trusted paths")
        if part == base:
            break
    if not candidate.is_file():
        raise ValueError("evidence path must identify a regular file")
    try:
        raw = candidate.read_bytes()
        _count_metric("logical_bytes_read", len(raw))
        return raw
    except OSError:
        raise ValueError("contained evidence file is missing or unreadable") from None


def _cleanup_temporary(output: Path) -> None:
    for directory in (output, output / "evidence"):
        _assert_no_reparse_components(directory)
        if not directory.is_dir() or directory.is_symlink():
            continue
        for path in directory.glob(".phase53-tmp-*"):
            _assert_no_reparse_components(path)
            if path.is_file() or path.is_symlink():
                path.unlink(missing_ok=True)


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if type(value) is not dict:
        raise ValueError("evidence artifact must be a JSON object")
    return value


def _preflight_run_paths(output: Path) -> None:
    for path in (output, output / "evidence", output / ".phase53.lock",
                 output / ".phase53-state.json", output / MANIFEST_NAME):
        _assert_no_reparse_components(path)


def _manifest_record_shapes(manifest: dict[str, Any]) -> None:
    digest_pattern = re.compile(r"^[0-9a-f]{64}$")
    for key in ("input_sha256", "ledger_sha256", "manifest_sha256"):
        if type(manifest.get(key)) is not str or not digest_pattern.fullmatch(manifest[key]):
            raise ValueError(f"run manifest {key} must be a lowercase SHA-256 digest")
    snapshot = manifest.get("input_snapshot")
    if (type(snapshot) is not dict or set(snapshot) != {"path", "sha256"} or
            snapshot.get("sha256") != manifest["input_sha256"] or
            snapshot.get("path") != f"evidence/{manifest['input_sha256']}"):
        raise ValueError("run manifest input snapshot path or digest is invalid")
    records = manifest.get("records")
    if type(records) is not list or not records:
        raise ValueError("run manifest records must be a nonempty array")
    required_row_keys = {"record", "record_sha256", "evidence", "execution_complete",
                         "verified_convergence", "eligible", "scientific_eligible"}
    allowed_evidence = {"source", "checkpoint", "reference", "protocol", "convergence"}
    for index, row in enumerate(records):
        if type(row) is not dict or set(row) != required_row_keys:
            raise ValueError(f"run manifest row {index} schema is invalid")
        if type(row["record"]) is not dict:
            raise ValueError(f"run manifest row {index} record must be an object")
        if type(row["record_sha256"]) is not str or not digest_pattern.fullmatch(row["record_sha256"]):
            raise ValueError(f"run manifest row {index} record digest is invalid")
        if type(row["evidence"]) is not dict or not row["evidence"] or not set(row["evidence"]).issubset(allowed_evidence):
            raise ValueError(f"run manifest row {index} evidence schema is invalid")
        for name, artifact in row["evidence"].items():
            if (type(artifact) is not dict or set(artifact) != {"path", "sha256"} or
                    type(artifact.get("sha256")) is not str or not digest_pattern.fullmatch(artifact["sha256"]) or
                    type(artifact.get("path")) is not str or artifact["path"] != f"evidence/{artifact['sha256']}"):
                raise ValueError(f"run manifest row {index} {name} snapshot path or digest is invalid")
        for flag in ("execution_complete", "eligible", "scientific_eligible"):
            if type(row[flag]) is not bool:
                raise ValueError(f"run manifest row {index} {flag} must be boolean")
        if type(row["verified_convergence"]) is not str:
            raise ValueError(f"run manifest row {index} convergence status must be a string")


def _contained_file(root: Path, relative: str) -> Path:
    portable_manifest_path(relative)
    lexical_root = Path(os.path.abspath(root))
    lexical_candidate = Path(os.path.abspath(lexical_root / relative))
    _assert_no_reparse_components(lexical_root)
    _assert_no_reparse_components(lexical_candidate)
    try:
        base = root.resolve(strict=True)
        candidate = lexical_candidate.resolve(strict=True)
    except OSError:
        raise ValueError("bundle artifact is missing or unreadable") from None
    try:
        candidate.relative_to(base)
    except ValueError:
        raise ValueError("evidence path escapes its bundle") from None
    if not candidate.is_file():
        raise ValueError("evidence path must identify a regular file")
    for part in (candidate, *candidate.parents):
        if part == base.parent:
            break
        attributes = getattr(os.lstat(part), "st_file_attributes", 0)
        if part.is_symlink() or attributes & getattr(__import__("stat"), "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
            raise ValueError("reparse points are unsupported in trusted paths")
        if part == base:
            break
    return candidate


class _VerifiedArtifactCache:
    """Reuse bytes verified in this attempt; stat changes fail closed on reuse."""

    _MAX_RETAINED_BYTES = 8 * 1024 * 1024

    def __init__(self) -> None:
        self._paths: dict[Path, tuple[tuple[int, int, int, int], bytes | None, str]] = {}
        self._digests: dict[str, bytes] = {}
        self._retained_bytes = 0
        self._snapshots: dict[str, tuple[Path, tuple[int, int, int, int], bool]] = {}
        self._snapshots_verified = False

    @staticmethod
    def _stamp(path: Path) -> tuple[int, int, int, int]:
        stat = path.stat()
        return (stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, getattr(stat, "st_ino", 0))

    def read(self, path: Path, expected_digest: str, label: str) -> bytes:
        stamp = self._stamp(path)
        cached = self._paths.get(path)
        if cached is not None:
            if stamp != cached[0]:
                raise ValueError(f"{label} changed during trusted ingestion")
            raw = cached[1]
            digest = cached[2]
            if raw is None:
                raw = path.read_bytes()
                _count_metric("logical_bytes_read", len(raw))
                if _sha256_bytes(raw) != digest:
                    raise ValueError(f"{label} bytes changed during trusted ingestion")
        else:
            raw = path.read_bytes()
            _count_metric("logical_bytes_read", len(raw))
            metric_name = label.lower().replace(" ", "_")
            _count_metric(f"logical_{metric_name}_read_count")
            _count_metric(f"logical_{metric_name}_read_bytes", len(raw))
            digest = _sha256_bytes(raw)
            _count_metric(f"logical_{metric_name}_hash_count")
            _count_metric(f"logical_{metric_name}_hash_bytes", len(raw))
            if digest != expected_digest.lower():
                raise ValueError(f"{label} bytes do not match the declared SHA-256")
            canonical = self._digests.get(digest)
            if canonical is None and self._retained_bytes + len(raw) <= self._MAX_RETAINED_BYTES:
                canonical = raw
                self._digests[digest] = raw
                self._retained_bytes += len(raw)
            self._paths[path] = (stamp, canonical, digest)
            if canonical is not None:
                raw = canonical
        if digest != expected_digest.lower():
            raise ValueError(f"{label} bytes do not match the declared SHA-256")
        # Reuse the canonical immutable bytes for every consumer of this digest.
        return self._digests.get(digest, raw)

    def snapshot(self, data: bytes, output: Path, digest: str) -> str:
        target = output / "evidence" / digest
        _assert_no_reparse_components(target.parent)
        _assert_no_reparse_components(target)
        cached = self._snapshots.get(digest)
        if self._snapshots_verified and cached is None:
            raise ValueError("cannot add evidence after snapshot verification")
        if cached is None:
            if _sha256_bytes(data) != digest:
                raise ValueError("verified artifact buffer changed before snapshot")
            verify_after_write = not target.exists()
            if target.exists():
                existing = _read_bytes(target, output)
                if _sha256_bytes(existing) != digest:
                    raise ValueError("existing content-addressed evidence is corrupt")
                data = existing
            else:
                _atomic_write(target, data)
            self._snapshots[digest] = (target, self._stamp(target), verify_after_write)
        elif cached[0] != target or self._stamp(target) != cached[1]:
            raise ValueError("snapshotted evidence changed during trusted ingestion")
        return f"evidence/{digest}"

    def verify_snapshots(self) -> None:
        if self._snapshots_verified:
            return
        for digest, (path, stamp, verify_after_write) in self._snapshots.items():
            _assert_no_reparse_components(path)
            if self._stamp(path) != stamp:
                raise ValueError("snapshotted evidence changed during trusted ingestion")
            if verify_after_write:
                raw = _read_bytes(path, path.parent.parent)
                _count_metric("snapshot_readback_count")
                _count_metric("snapshot_readback_bytes", len(raw))
                if _sha256_bytes(raw) != digest:
                    raise ValueError("snapshotted evidence changed during trusted ingestion")
        self._snapshots_verified = True


_CHECKPOINT_FORMAT = "phase53-checkpoint-sqlite-v1"


def _checkpoint_sidecars(path: Path) -> None:
    """Apply trusted regular-file/reparse checks to SQLite files it may open."""
    for candidate in (path, Path(str(path) + "-journal"), Path(str(path) + "-wal"), Path(str(path) + "-shm")):
        _assert_no_reparse_components(candidate)
        if os.path.lexists(candidate) and not stat.S_ISREG(os.lstat(candidate).st_mode):
            raise ValueError("SQLite checkpoint and sidecars must be regular files")


def _checkpoint_connect(path: Path, input_digest: str, ledger_digest: str) -> sqlite3.Connection:
    _checkpoint_sidecars(path)
    connection = sqlite3.connect(path, timeout=0.0, isolation_level=None)
    try:
        connection.execute("PRAGMA journal_mode=DELETE")
        connection.execute("PRAGMA synchronous=FULL")
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID")
        connection.execute("CREATE TABLE IF NOT EXISTS committed (ordinal INTEGER PRIMARY KEY, identity TEXT NOT NULL UNIQUE, row_json TEXT NOT NULL)")
        expected = {"format": _CHECKPOINT_FORMAT, "engine": ENGINE_VERSION, "input_sha256": input_digest,
                    "ledger_sha256": ledger_digest, "chain_sha256": _sha256_bytes(b"")}
        connection.execute("BEGIN IMMEDIATE")
        try:
            existing = dict(connection.execute("SELECT key,value FROM meta"))
            immutable = {key: value for key, value in existing.items() if key not in {"chain_sha256", "high_water"}}
            core = {key: value for key, value in expected.items() if key not in {"format", "chain_sha256"}}
            if existing and (any(immutable.get(key) != value for key, value in core.items()) or
                             "chain_sha256" not in existing):
                raise ValueError("resume provenance differs from the frozen input bundle")
            if not existing:
                expected["high_water"] = "-1"
                connection.executemany("INSERT INTO meta(key,value) VALUES (?,?)", expected.items())
            else:
                # Upgrade pre-accept SQLite state after provenance checks. Reopen still
                # performs the full ordered-prefix and chain validation in _checkpoint_rows.
                if existing.get("format", _CHECKPOINT_FORMAT) != _CHECKPOINT_FORMAT:
                    raise ValueError("unsupported SQLite checkpoint format")
                if "format" not in existing:
                    connection.execute("INSERT INTO meta(key,value) VALUES ('format',?)", (_CHECKPOINT_FORMAT,))
                if "high_water" not in existing:
                    high_water = connection.execute("SELECT COALESCE(MAX(ordinal),-1) FROM committed").fetchone()[0]
                    connection.execute("INSERT INTO meta(key,value) VALUES ('high_water',?)", (str(high_water),))
            connection.execute("COMMIT")
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        _checkpoint_sidecars(path)
        return connection
    except Exception:
        connection.close()
        raise


def _checkpoint_rows(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = []
    expected_ordinal = 0
    chain = _sha256_bytes(b"")
    _count_metric("checkpoint_scans")
    for ordinal, identity, raw in connection.execute("SELECT ordinal,identity,row_json FROM committed ORDER BY ordinal"):
        _count_metric("checkpoint_read_rows")
        _count_metric("checkpoint_logical_bytes_read", len(raw.encode("utf-8")))
        if ordinal != expected_ordinal:
            raise ValueError("resume state is not an exact committed prefix")
        row = json.loads(raw)
        if type(row) is not dict or row.get("record", {}).get("identity_key") != identity:
            raise ValueError("resume checkpoint row identity is corrupt")
        chain = _sha256_bytes((chain + "\n" + str(ordinal) + "\n" + identity + "\n" + raw).encode("utf-8"))
        _count_metric("checkpoint_chain_hashes")
        _count_metric("checkpoint_chain_hash_bytes", len(raw.encode("utf-8")))
        rows.append(row)
        expected_ordinal += 1
    stored_chain = dict(connection.execute("SELECT key,value FROM meta")).get("chain_sha256")
    metadata = dict(connection.execute("SELECT key,value FROM meta"))
    if chain != stored_chain or metadata.get("format") != _CHECKPOINT_FORMAT or metadata.get("high_water") != str(expected_ordinal - 1):
        raise ValueError("resume checkpoint integrity chain mismatch")
    return rows


def _checkpoint_commit(connection: sqlite3.Connection, ordinal: int, row: dict[str, Any]) -> None:
    identity = row["record"]["identity_key"]
    connection.execute("BEGIN IMMEDIATE")
    try:
        metadata = dict(connection.execute("SELECT key,value FROM meta"))
        if metadata.get("format") != _CHECKPOINT_FORMAT or metadata.get("high_water") != str(ordinal - 1):
            raise ValueError("resume state is not an exact committed prefix")
        row_json = _json_bytes(row).decode("utf-8")
        previous = dict(connection.execute("SELECT key,value FROM meta")).get("chain_sha256", _sha256_bytes(b""))
        chain = _sha256_bytes((previous + "\n" + str(ordinal) + "\n" + identity + "\n" + row_json).encode("utf-8"))
        connection.execute("INSERT INTO committed(ordinal,identity,row_json) VALUES (?,?,?)", (ordinal, identity, row_json))
        connection.execute("UPDATE meta SET value=? WHERE key='chain_sha256'", (chain,))
        connection.execute("UPDATE meta SET value=? WHERE key='high_water'", (str(ordinal),))
        _count_metric("checkpoint_commits")
        _count_metric("checkpoint_logical_bytes_written", len(row_json.encode("utf-8")))
        connection.execute("COMMIT")
    except Exception:
        connection.execute("ROLLBACK")
        raise


def _cif_composition_bytes(raw: bytes) -> dict[str, int]:
    text = raw.decode("utf-8-sig")
    if any(line.startswith(";") for line in text.splitlines()):
        raise ValueError("CIF semicolon text fields are unsupported for trusted ingestion")
    tokens: list[str] = []
    for line in text.splitlines():
        tokens.extend(shlex.split(line, comments=True, posix=True))
    if sum(token.lower().startswith("data_") for token in tokens) != 1:
        raise ValueError("trusted CIF must contain exactly one data block")
    if not any(tokens[i].lower() == "_symmetry_space_group_name_h-m" and
               tokens[i + 1].strip("'\" ").replace(" ", "").upper() == "P1"
               for i in range(len(tokens) - 1)):
        raise ValueError("trusted CIF requires an explicit P1 space group")
    elements: list[str] = []
    i = 0
    while i < len(tokens):
        if tokens[i].lower() != "loop_":
            i += 1
            continue
        i += 1
        tags: list[str] = []
        while i < len(tokens) and tokens[i].startswith("_"):
            tags.append(tokens[i].lower())
            i += 1
        if not any(tag.startswith("_atom_site_") for tag in tags):
            continue
        symbol_index = next((j for j, tag in enumerate(tags) if tag == "_atom_site_type_symbol"), None)
        if symbol_index is None:
            symbol_index = next((j for j, tag in enumerate(tags) if tag == "_atom_site_label"), None)
        if symbol_index is None:
            raise ValueError("CIF atom_site loop has no type symbol or label")
        occupancy_index = next((j for j, tag in enumerate(tags) if tag == "_atom_site_occupancy"), None)
        width = len(tags)
        while i < len(tokens) and tokens[i].lower() not in {"loop_"} and not tokens[i].lower().startswith(("data_", "save_")) and not tokens[i].startswith("_"):
            if i + width > len(tokens):
                raise ValueError("CIF atom_site loop ends with an incomplete row")
            row = tokens[i:i + width]
            if occupancy_index is not None:
                try:
                    occupancy = float(re.sub(r"\([^)]*\)$", "", row[occupancy_index]))
                except ValueError:
                    raise ValueError("CIF atom occupancy is not numeric") from None
                if not math.isfinite(occupancy) or occupancy != 1.0:
                    raise ValueError("trusted CIF requires full unit occupancy")
            match = re.match(r"([A-Z][a-z]?)", row[symbol_index])
            if match is None:
                raise ValueError("CIF atom symbol is invalid")
            elements.append(match.group(1))
            i += width
    if not elements:
        raise ValueError("trusted CIF has no explicit atom_site loop")
    counts: dict[str, int] = {}
    for symbol in elements:
        counts[symbol] = counts.get(symbol, 0) + 1
    return counts


def _trusted_ledger(path: Path, rows: Sequence[dict[str, Any]]) -> tuple[bytes, str]:
    raw = Path(path).resolve(strict=True).read_bytes()
    _count_metric("logical_bytes_read", len(raw))
    value = json.loads(raw)
    if (type(value) is not dict or set(value) != {"schema_version", "records"} or
            type(value["schema_version"]) is not int or value["schema_version"] != 1):
        raise ValueError("trusted ledger schema is invalid")
    if type(value["records"]) is not list or value["records"] != rows:
        raise ValueError("bundle rows do not exactly match independently supplied trusted ledger")
    return raw, _sha256_bytes(raw)


def _copy_verified_bytes(data: bytes, output: Path, digest: str,
                         cache: _VerifiedArtifactCache | None = None) -> str:
    if cache is not None:
        return cache.snapshot(data, output, digest)
    if _sha256_bytes(data) != digest:
        raise ValueError("verified artifact buffer changed before snapshot")
    target = output / "evidence" / digest
    _assert_no_reparse_components(target.parent)
    _assert_no_reparse_components(target)
    if target.exists():
        if _sha256_file(target) != digest:
            raise ValueError("existing content-addressed evidence is corrupt")
    else:
        _atomic_write(target, data)
    return f"evidence/{digest}"


def _load_records(bundle: Path) -> tuple[bytes, list[dict[str, Any]]]:
    path = _contained_file(bundle, "records.jsonl")
    raw = path.read_bytes()
    _count_metric("logical_bytes_read", len(raw))
    records: list[dict[str, Any]] = []
    for number, line in enumerate(raw.splitlines(), 1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"invalid records.jsonl line {number}: {exc}") from None
        if type(value) is not dict:
            raise ValueError(f"records.jsonl line {number} must be an object")
        records.append(value)
    if not records:
        raise ValueError("records.jsonl must contain at least one record")
    return raw, records


def _convergence_payload(record: Phase51Record, item: Mapping[str, Any], protocol_sha256: str) -> dict[str, Any]:
    return {
        "schema_version": 1, "identity_key": record.to_dict()["identity_key"],
        "scoped_id": record.scoped_id, "source_sha256": record.source_sha256,
        "checkpoint_sha256": record.checkpoint_sha256, "reference_id": record.reference_id,
        "reference_sha256": record.reference_sha256, "protocol_id": record.protocol_id,
        "protocol_sha256": protocol_sha256, "criterion": item["criterion"],
        "semantics": "maximum force residual compared with inclusive threshold",
        "threshold": item["threshold"], "observed": item["observed"], "units": item["units"],
    }


def _verify_row(bundle: Path, output: Path, data: dict[str, Any],
                cache: _VerifiedArtifactCache | None = None,
                composition_cache: dict[str, dict[str, int]] | None = None) -> tuple[Phase51Record, dict[str, Any]]:
    record = validate_record(data)
    cache = cache if cache is not None else _VerifiedArtifactCache()
    buffers: dict[str, tuple[Path, bytes]] = {}
    for key, expected, label in (
        ("source_path", record.source_sha256, "source artifact"),
        ("checkpoint_path", record.checkpoint_sha256, "checkpoint"),
        ("reference_path", record.reference_sha256, "reference"),
    ):
        if key not in data:
            raise ValueError(f"{key} is required for trusted ingestion")
        artifact_path = _contained_file(bundle, data[key])
        raw = cache.read(artifact_path, expected, label)
        buffers[key] = (artifact_path, raw)
    source_path, source_raw = buffers["source_path"]
    if source_path is None or source_path.suffix.lower() not in {".cif", ".mcif"}:
        raise ValueError("trusted ingestion requires a CIF source artifact")
    # Artifact bytes are verified by cache.read on every alias; parsed CIF
    # composition is immutable for a verified digest and can be reused safely.
    if composition_cache is None:
        counts = _cif_composition_bytes(source_raw)
    else:
        counts = composition_cache.get(record.source_sha256)
        if counts is None:
            counts = _cif_composition_bytes(source_raw)
            composition_cache[record.source_sha256] = counts
    if counts != dict(record.counts):
        raise ValueError("source CIF composition does not match the validated record")
    reference = json.loads(buffers["reference_path"][1])
    if reference != {
        "schema_version": 1,
        "reference_id": record.reference_id,
        "energy_unit": "eV/FU",
        "energies": dict(record.reference_energies_eV_per_fu),
    }:
        raise ValueError("reference artifact identity or values do not match the record")
    protocol_data = data.get("x-protocol")
    if type(protocol_data) is not dict or set(protocol_data) != {"path", "sha256"}:
        raise ValueError("each record requires x-protocol path and SHA-256 linkage")
    protocol_path = _contained_file(bundle, protocol_data["path"])
    protocol_raw = cache.read(protocol_path, protocol_data["sha256"], "protocol artifact")
    protocol_digest = _sha256_bytes(protocol_raw)
    if json.loads(protocol_raw) != {"schema_version": 1, "protocol_id": record.protocol_id,
                                   "reference_id": record.reference_id, "reference_sha256": record.reference_sha256,
                                   "checkpoint_sha256": record.checkpoint_sha256}:
        raise ValueError("protocol artifact does not link this record, reference, and checkpoint")

    verified_convergence = record.physical_convergence.value
    evidence_path = None
    if record.physical_convergence.value in {"criteria_met", "criteria_unmet"}:
        convergence = data.get("convergence_evidence")
        evidence_path = _contained_file(bundle, convergence["path"])
        convergence_raw = cache.read(evidence_path, convergence["sha256"], "convergence evidence")
        payload = json.loads(convergence_raw)
        declared = _convergence_payload(record, convergence, protocol_digest)
        if payload != declared:
            raise ValueError("convergence evidence bytes do not bind this row and criterion")
        verified_convergence = (record.physical_convergence.value
                                if convergence["criterion"] == "force_max" else "unverified")

    evidence = {}
    for key, digest in (("source_path", record.source_sha256),
                        ("checkpoint_path", record.checkpoint_sha256),
                        ("reference_path", record.reference_sha256)):
        evidence[key.removesuffix("_path")] = {"path": _copy_verified_bytes(buffers[key][1], output, digest, cache), "sha256": digest}
    evidence["protocol"] = {"path": _copy_verified_bytes(protocol_raw, output, protocol_digest, cache), "sha256": protocol_digest}
    if evidence_path is not None:
        digest = data["convergence_evidence"]["sha256"]
        evidence["convergence"] = {"path": _copy_verified_bytes(convergence_raw, output, digest, cache), "sha256": digest}
    return record, {
        "record": record.to_dict(),
        "record_sha256": _sha256_bytes(_json_bytes(record.to_dict())),
        "evidence": evidence,
        "execution_complete": record.execution_state.value == "committed",
        "verified_convergence": verified_convergence,
        "eligible": record.execution_state.value == "committed",
        "scientific_eligible": (record.execution_state.value == "committed" and verified_convergence == "criteria_met"),
    }


def _verify_completed_bundle_aliases(bundle: Path, records: Sequence[dict[str, Any]]) -> None:
    """Recheck each distinct bundle path alias once on completed re-ingest."""
    aliases: dict[str, tuple[str, str]] = {}

    def add(alias: str, digest: str, label: str) -> None:
        value = (digest.lower(), label)
        previous = aliases.get(alias)
        if previous is not None and previous[0] != value[0]:
            raise ValueError(f"conflicting digests for shared artifact path {alias}")
        aliases[alias] = value

    for data in records:
        record = validate_record(data)
        for key, digest, label in (
            ("source_path", record.source_sha256, "source artifact"),
            ("checkpoint_path", record.checkpoint_sha256, "checkpoint"),
            ("reference_path", record.reference_sha256, "reference"),
        ):
            if key not in data:
                raise ValueError(f"{key} is required for trusted ingestion")
            alias = data[key]
            previous = aliases.get(alias)
            if previous is not None and previous[0] != digest.lower():
                raise ValueError("one bundle artifact alias has conflicting declared digests")
            add(alias, digest, label)
        protocol = data.get("x-protocol")
        if type(protocol) is not dict or set(protocol) != {"path", "sha256"}:
            raise ValueError("each record requires x-protocol path and SHA-256 linkage")
        add(protocol["path"], protocol["sha256"], "protocol artifact")
        if record.physical_convergence.value in {"criteria_met", "criteria_unmet"}:
            item = data.get("convergence_evidence")
            if type(item) is not dict or type(item.get("path")) is not str:
                raise ValueError("convergence evidence path is required")
            add(item["path"], item["sha256"], "convergence evidence")
    cache = _VerifiedArtifactCache()
    for alias, (digest, label) in aliases.items():
        cache.read(_contained_file(bundle, alias), digest, label)


def ingest_bundle(bundle_dir: Path, run_dir: Path, trusted_ledger: Path) -> dict[str, Any]:
    """Ingest only when wire rows exactly match an independently controlled ledger."""
    _assert_no_reparse_components(Path(bundle_dir))
    _assert_no_reparse_components(Path(run_dir))
    _assert_no_reparse_components(Path(trusted_ledger))
    bundle = Path(bundle_dir).resolve(strict=True)
    if not bundle.is_dir():
        raise ValueError("bundle path must be a directory")
    output_lexical = Path(os.path.abspath(run_dir))
    _preflight_run_paths(output_lexical)
    output = output_lexical.resolve()
    if output == bundle or bundle in output.parents or output in bundle.parents:
        raise ValueError("run directory must be separate from bundle")
    ledger_path = Path(trusted_ledger).resolve(strict=True)
    if ledger_path.is_relative_to(bundle) or ledger_path.is_relative_to(output):
        raise ValueError("trusted ledger must be stored outside bundle and run directories")
    output.mkdir(parents=True, exist_ok=True)
    _preflight_run_paths(output)
    lock = output / ".phase53.lock"
    with _exclusive_lock(lock):
        _preflight_run_paths(output)
        _cleanup_temporary(output)
        raw, source_records = _load_records(bundle)
        input_digest = _sha256_bytes(raw)
        seen_ids: set[str] = set()
        seen_scoped_ids: set[str] = set()
        for item in source_records:
            rec = validate_record(item)
            if item["identity_key"] in seen_ids or rec.scoped_id in seen_scoped_ids:
                raise ValueError("duplicate logical or scoped sample identity")
            seen_ids.add(item["identity_key"])
            seen_scoped_ids.add(rec.scoped_id)
        ledger_raw, ledger_digest = _trusted_ledger(ledger_path, source_records)
        if (output / MANIFEST_NAME).exists():
            existing = load_manifest(output, ledger_path)
            if existing.get("input_sha256") != input_digest or existing.get("ledger_sha256") != ledger_digest:
                raise ValueError("run already contains a different input bundle")
            _verify_completed_bundle_aliases(bundle, source_records)
            return existing
        checkpoint = _checkpoint_connect(output / ".phase53-checkpoint.sqlite3", input_digest, ledger_digest)
        try:
            checkpoint_prefix = _checkpoint_rows(checkpoint)
            legacy_prefix: list[dict[str, Any]] = []
            state_path = output / ".phase53-state.json"
            if state_path.exists():
                state = _read_json(state_path)
                if (state.get("input_sha256") != input_digest or state.get("ledger_sha256") != ledger_digest or
                        state.get("engine") != ENGINE_VERSION or type(state.get("rows")) is not list):
                    checkpoint.close()
                    raise ValueError("legacy resume provenance differs from the frozen input bundle")
                legacy_prefix = state["rows"]
            if len(checkpoint_prefix) > len(source_records) or len(legacy_prefix) > len(source_records):
                checkpoint.close()
                raise ValueError("resume state is not a valid committed prefix")
            for index, row in enumerate(checkpoint_prefix):
                if (type(row) is not dict or row.get("record", {}).get("identity_key") !=
                        source_records[index].get("identity_key")):
                    checkpoint.close()
                    raise ValueError("resume state is reordered, duplicated, or not a committed prefix")
            committed = {row["record"]["identity_key"]: row for row in checkpoint_prefix}

            parsed: list[Phase51Record] = []
            rows: list[dict[str, Any]] = []
            seen: set[str] = set()
            seen_scoped: set[str] = set()
            artifact_cache = _VerifiedArtifactCache()
            composition_cache: dict[str, dict[str, int]] = {}
            for ordinal, data in enumerate(source_records):
                record = validate_record(data)
                identity = str(data["identity_key"])
                if identity in seen or record.scoped_id in seen_scoped:
                    raise ValueError("duplicate logical or scoped sample identity")
                seen.add(identity)
                seen_scoped.add(record.scoped_id)
                parsed.append(record)
                # Revalidate referenced paths and reuse verified immutable bytes within this attempt.
                verified_record, row = _verify_row(bundle, output, data, artifact_cache, composition_cache)
                if identity in committed and committed[identity] != row:
                    raise ValueError("resumed row provenance differs from its committed prefix")
                if ordinal < len(legacy_prefix) and legacy_prefix[ordinal] != row:
                    raise ValueError("legacy resumed row provenance differs from its committed prefix")
                rows.append(row)
                if identity not in committed:
                    committed[identity] = row
                    _checkpoint_commit(checkpoint, ordinal, row)

            first = parsed[0]
            for record in parsed[1:]:
                if (record.cohort, record.role, record.protocol_id, record.reference_id,
                    record.reference_sha256, record.reference_energies_eV_per_fu,
                    record.checkpoint_sha256) != (
                    first.cohort, first.role, first.protocol_id, first.reference_id,
                    first.reference_sha256, first.reference_energies_eV_per_fu,
                    first.checkpoint_sha256):
                    raise ValueError("bundle mixes cohort, role, protocol, reference, or checkpoint identity")
            if len({row["evidence"]["protocol"]["sha256"] for row in rows}) != 1:
                raise ValueError("bundle protocol artifact bytes are not homogeneous")

            rows.sort(key=lambda row: (row["record"]["cohort"], row["record"]["mechanism"],
                                       row["record"]["k"], row["record"]["sample"]))
            input_snapshot_path = _copy_verified_bytes(raw, output, input_digest, artifact_cache)
            body = {"schema_version": 1, "engine": ENGINE_VERSION, "input_sha256": input_digest,
                    "input_snapshot": {"path": input_snapshot_path, "sha256": input_digest},
                    "ledger_sha256": ledger_digest,
                    "records": rows,
                    "eligible_count": sum(row["eligible"] for row in rows),
                    "execution_complete_count": sum(row["execution_complete"] for row in rows),
                    "scientific_eligible_count": sum(row["scientific_eligible"] for row in rows),
                    "convergence_counts": {status: sum(row["verified_convergence"] == status for row in rows)
                                           for status in ("unknown", "unassessed", "criteria_met", "criteria_unmet", "inapplicable", "unverified")}}
            artifact_cache.snapshot(ledger_raw, output, ledger_digest)
            artifact_cache.verify_snapshots()
            body["manifest_sha256"] = _sha256_bytes(_json_bytes(body))
            _atomic_write(output / MANIFEST_NAME, _json_bytes(body))
            return body
        finally:
            checkpoint.close()
            _checkpoint_sidecars(output / ".phase53-checkpoint.sqlite3")


def load_manifest(run_dir: Path, trusted_ledger: Path) -> dict[str, Any]:
    _assert_no_reparse_components(Path(run_dir))
    _assert_no_reparse_components(Path(trusted_ledger))
    output_lexical = Path(os.path.abspath(run_dir))
    _preflight_run_paths(output_lexical)
    output = output_lexical.resolve(strict=True)
    _preflight_run_paths(output)
    ledger_path = Path(trusted_ledger).resolve(strict=True)
    if ledger_path.is_relative_to(output):
        raise ValueError("trusted ledger must be supplied outside the run directory")
    ledger_raw = ledger_path.read_bytes()
    _count_metric("logical_bytes_read", len(ledger_raw))
    ledger = json.loads(ledger_raw)
    if (type(ledger) is not dict or type(ledger.get("schema_version")) is not int or
            ledger["schema_version"] != 1 or type(ledger.get("records")) is not list):
        raise ValueError("trusted ledger schema is invalid")
    manifest_raw = _read_bytes(Path(MANIFEST_NAME), output)
    manifest = json.loads(manifest_raw.decode("utf-8"))
    if type(manifest) is not dict:
        raise ValueError("run manifest must be a JSON object")
    expected = manifest.pop("manifest_sha256", None)
    if expected != _sha256_bytes(_json_bytes(manifest)):
        raise ValueError("run manifest digest mismatch")
    manifest["manifest_sha256"] = expected
    if manifest.get("engine") != ENGINE_VERSION:
        raise ValueError("unsupported run manifest version")
    top_keys = {"schema_version", "engine", "input_sha256", "ledger_sha256", "records", "eligible_count",
                "execution_complete_count", "scientific_eligible_count", "convergence_counts", "manifest_sha256"}
    if (set(manifest) != top_keys | {"input_snapshot"} or type(manifest.get("schema_version")) is not int or
            manifest["schema_version"] != 1 or type(manifest.get("records")) is not list or not manifest["records"]):
        raise ValueError("run manifest schema is invalid")
    _manifest_record_shapes(manifest)
    if manifest.get("ledger_sha256") != _sha256_bytes(ledger_raw):
        raise ValueError("trusted ledger bytes differ from ingest provenance")
    verified_snapshots: dict[str, tuple[Path, bytes]] = {}

    def verified_snapshot(relative: str, digest: str, label: str) -> bytes:
        path = Path(relative)
        cached = verified_snapshots.get(digest)
        if cached is not None:
            if cached[0] != path:
                raise ValueError("one snapshot digest has inconsistent aliases")
            return cached[1]
        raw = _read_bytes(path, output)
        metric_name = label.lower().replace(" ", "_")
        _count_metric(f"logical_{metric_name}_snapshot_read_count")
        _count_metric(f"logical_{metric_name}_snapshot_read_bytes", len(raw))
        if _sha256_bytes(raw) != digest:
            raise ValueError("snapshotted evidence bytes changed")
        _count_metric(f"logical_{metric_name}_snapshot_hash_count")
        _count_metric(f"logical_{metric_name}_snapshot_hash_bytes", len(raw))
        verified_snapshots[digest] = (path, raw)
        return raw

    ledger_snapshot = verified_snapshot(f"evidence/{manifest['ledger_sha256']}", manifest["ledger_sha256"], "ledger")
    if ledger_snapshot != ledger_raw:
        raise ValueError("snapshotted trusted ledger bytes changed")
    try:
        input_snapshot = verified_snapshot(manifest["input_snapshot"]["path"], manifest["input_sha256"], "input")
    except ValueError as exc:
        if str(exc) == "snapshotted evidence bytes changed":
            raise ValueError("snapshotted records.jsonl digest does not match input provenance") from None
        raise
    input_records: list[dict[str, Any]] = []
    for number, line in enumerate(input_snapshot.splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError(f"snapshotted records.jsonl line {number} is invalid") from None
        if type(item) is not dict:
            raise ValueError(f"snapshotted records.jsonl line {number} must be an object")
        input_records.append(item)
    if input_records != ledger["records"]:
        raise ValueError("snapshotted records.jsonl differs from the trusted ledger")
    manifest_records = [row.get("record") for row in manifest.get("records", [])]
    ledger_records = [validate_record(item).to_dict() for item in ledger["records"]]
    if (len({record["identity_key"] for record in ledger_records}) != len(ledger_records) or
            {record["identity_key"]: record for record in manifest_records} !=
            {record["identity_key"]: record for record in ledger_records}):
        raise ValueError("manifest rows differ from independently supplied trusted ledger")
    logical_ids: set[str] = set()
    scoped_ids: set[str] = set()
    cohort_signature = None
    for row in manifest.get("records", []):
        record = validate_record(row["record"])
        identity = row["record"]["identity_key"]
        if identity in logical_ids or record.scoped_id in scoped_ids:
            raise ValueError("manifest contains duplicate logical or scoped IDs")
        logical_ids.add(identity)
        scoped_ids.add(record.scoped_id)
        signature = (record.cohort, record.role, record.reference_id, record.reference_sha256,
                     tuple(sorted(record.reference_energies_eV_per_fu.items())), record.checkpoint_sha256,
                     record.protocol_id, row["evidence"].get("protocol", {}).get("sha256"))
        if cohort_signature is None:
            cohort_signature = signature
        elif signature != cohort_signature:
            raise ValueError("manifest mixes cohort, role, reference, checkpoint, or protocol bytes")
        if row.get("record_sha256") != _sha256_bytes(_json_bytes(record.to_dict())):
            raise ValueError("record provenance digest mismatch")
        evidence = row.get("evidence")
        required = {"source", "checkpoint", "reference", "protocol"}
        expected = {"source": record.source_sha256, "checkpoint": record.checkpoint_sha256,
                    "reference": record.reference_sha256,
                    "protocol": record.to_dict()["x-protocol"]["sha256"].lower()}
        if type(evidence) is not dict or not required.issubset(evidence):
            raise ValueError("manifest is missing required linked evidence")
        if record.physical_convergence.value in {"criteria_met", "criteria_unmet"}:
            required.add("convergence")
        if set(evidence) != required:
            raise ValueError("manifest evidence set does not match record claims")
        verified_bytes = {}
        for name, artifact in row["evidence"].items():
            relative = portable_manifest_path(artifact["path"])
            if relative != f"evidence/{artifact['sha256']}":
                raise ValueError("evidence snapshot path is not canonical")
            raw = verified_snapshot(relative, artifact["sha256"], name)
            verified_bytes[name] = raw
        for key, digest in expected.items():
            if evidence[key].get("sha256") != digest:
                raise ValueError(f"{key} evidence digest is not linked to the record")
        if _cif_composition_bytes(verified_bytes["source"]) != dict(record.counts):
            raise ValueError("snapshotted source composition does not match the record")
        if json.loads(verified_bytes["reference"]) != {
            "schema_version": 1, "reference_id": record.reference_id,
            "energy_unit": "eV/FU", "energies": dict(record.reference_energies_eV_per_fu)
        }:
            raise ValueError("snapshotted reference identity or values do not match the record")
        if json.loads(verified_bytes["protocol"]) != {
            "schema_version": 1, "protocol_id": record.protocol_id,
            "reference_id": record.reference_id, "reference_sha256": record.reference_sha256,
            "checkpoint_sha256": record.checkpoint_sha256
        }:
            raise ValueError("snapshotted protocol does not match record links")
        convergence = row.get("verified_convergence")
        if record.physical_convergence.value in {"criteria_met", "criteria_unmet"}:
            item = record.to_dict()["convergence_evidence"]
            if evidence["convergence"].get("sha256") != item["sha256"]:
                raise ValueError("convergence evidence digest is not linked to the record")
            payload = json.loads(verified_bytes["convergence"])
            declared = _convergence_payload(record, item, evidence["protocol"]["sha256"])
            if payload != declared:
                raise ValueError("convergence evidence payload is not bound to this row")
            expected_convergence = (record.physical_convergence.value
                                    if item["criterion"] == "force_max" else "unverified")
        else:
            expected_convergence = record.physical_convergence.value
        if convergence != expected_convergence:
            raise ValueError("verified convergence does not match linked evidence")
        complete = record.execution_state.value == "committed"
        if row.get("execution_complete") is not complete or row.get("eligible") is not complete:
            raise ValueError("execution and eligibility flags do not match the record")
        scientific = complete and expected_convergence == "criteria_met"
        if row.get("scientific_eligible") is not scientific:
            raise ValueError("scientific eligibility is not backed by the verified evidence")
    expected_counts = {
        "eligible_count": sum(bool(row["eligible"]) for row in manifest["records"]),
        "execution_complete_count": sum(bool(row["execution_complete"]) for row in manifest["records"]),
        "scientific_eligible_count": sum(bool(row["scientific_eligible"]) for row in manifest["records"]),
    }
    if any(type(manifest.get(key)) is not int or manifest[key] != count for key, count in expected_counts.items()):
        raise ValueError("manifest summary counts do not match rows")
    statuses = ("unknown", "unassessed", "criteria_met", "criteria_unmet", "inapplicable", "unverified")
    convergence_counts = {status: sum(row["verified_convergence"] == status for row in manifest["records"]) for status in statuses}
    if manifest.get("convergence_counts") != convergence_counts:
        raise ValueError("manifest convergence counts do not match rows")
    return manifest


def derive_run(run_dir: Path, trusted_ledger: Path) -> dict[str, Any]:
    manifest = load_manifest(run_dir, trusted_ledger)
    eligible = [row for row in manifest["records"] if row["eligible"]]
    if not eligible:
        raise ValueError("run has no provenance-verified committed records")
    derived = []
    for row in eligible:
        record = validate_record(row["record"])
        derived.append({"identity_key": row["record"]["identity_key"],
                        "mechanism": record.mechanism.upper(), "k": record.k,
                        "energy_eV_cell": record.energy_eV_cell,
                        "reference_subtracted_eV_cell": reference_subtracted_record(record),
                        "execution_complete": row["execution_complete"],
                        "physical_convergence": row["verified_convergence"],
                        "interpretation": ("descriptive_only_historical_convergence_unknown"
                                           if row["verified_convergence"] == "unknown"
                                           else "evidence_backed_observation_not_optimizer_success")})
    return {"input_manifest_sha256": manifest["manifest_sha256"],
            "sample_measure": "equal_weight_finite_sample", "records": derived}


def mix_run(run_dir: Path, temperature_K: float, trusted_ledger: Path) -> dict[str, Any]:
    if isinstance(temperature_K, bool) or not isinstance(temperature_K, (int, float)) or not math.isfinite(temperature_K) or temperature_K < 0:
        raise ValueError("temperature must be finite and nonnegative")
    manifest = load_manifest(run_dir, trusted_ledger)
    groups: dict[tuple[str, str, int, str, str], list[float]] = {}
    for row in manifest["records"]:
        if not row["eligible"]:
            continue
        record = validate_record(row["record"])
        value = reference_subtracted_record(record)
        key = (record.cohort, record.mechanism.upper(), record.k, record.protocol_id, record.reference_id)
        groups.setdefault(key, []).append(value)
    if not groups:
        raise ValueError("run has no provenance-verified committed records")
    summaries = []
    for key in sorted(groups):
        result = summarize_sampled_energies(groups[key], float(temperature_K))
        group_rows = [row for row in manifest["records"] if row["eligible"] and
                      (row["record"]["cohort"], row["record"]["mechanism"].upper(), row["record"]["k"],
                       row["record"]["protocol_id"], row["record"]["reference_id"]) == key]
        convergence_counts = {status: sum(row["verified_convergence"] == status for row in group_rows)
                              for status in sorted({row["verified_convergence"] for row in group_rows})}
        summaries.append({"cohort": key[0], "mechanism": key[1], "k": key[2],
                          "protocol_id": key[3], "reference_id": key[4],
                          "sample_measure": "equal_weight_finite_sample",
                          "sample_count": result.sample_count, "temperature_K": result.temperature_K,
                          "F_sum_eV": result.F_sum_eV, "F_norm_eV": result.F_norm_eV,
                          "weighted_U_eV": result.weighted_U_eV,
                          "arithmetic_mean_eV": result.arithmetic_mean_eV,
                          "entropy_eV_per_K": result.entropy_eV_per_K,
                          "effective_sample_size": result.effective_sample_size,
                          "max_weight": result.max_weight,
                          "analysis_scope": "descriptive_finite_sample",
                          "convergence_counts": convergence_counts})
    matched: dict[tuple[str, int, str, str], dict[str, list[float]]] = {}
    for row in manifest["records"]:
        if not row["eligible"]:
            continue
        record = validate_record(row["record"])
        key = (record.cohort, record.k, record.protocol_id, record.reference_id)
        mechanism = "Mgi" if record.mechanism == "mgi" else "VN"
        matched.setdefault(key, {}).setdefault(mechanism, []).append(reference_subtracted_record(record))
    gaps = []
    for key, samples in sorted(matched.items()):
        if set(samples) != {"Mgi", "VN"}:
            continue
        # The manifest already enforces one reference/checkpoint/protocol for its cohort.
        gap = matched_k_gap(samples, float(temperature_K),
                            k_by_mechanism={"Mgi": key[1], "VN": key[1]},
                            protocol_by_mechanism={"Mgi": key[2], "VN": key[2]},
                            reference_id_by_mechanism={"Mgi": key[3], "VN": key[3]},
                            reference_sha256_by_mechanism={
                                "Mgi": next(r["record"]["reference_sha256"] for r in manifest["records"] if r["record"]["mechanism"] == "mgi"),
                                "VN": next(r["record"]["reference_sha256"] for r in manifest["records"] if r["record"]["mechanism"] == "vn")},
                            reference_energies_by_mechanism={
                                "Mgi": dict(validate_record(next(r["record"] for r in manifest["records"]
                                                                  if r["record"]["mechanism"] == "mgi")).reference_energies_eV_per_fu),
                                "VN": dict(validate_record(next(r["record"] for r in manifest["records"]
                                                                 if r["record"]["mechanism"] == "vn")).reference_energies_eV_per_fu)})
        gaps.append({"cohort": key[0], "k": key[1], "protocol_id": key[2], "reference_id": key[3],
                     "temperature_K": float(temperature_K), "F_norm_Mgi_minus_VN_eV": gap})
    return {"input_manifest_sha256": manifest["manifest_sha256"],
            "sign_convention": "matched_gap_eV=F_norm(Mgi)-F_norm(VN); positive means VN lower; negative means Mgi lower; zero is a tie",
            "matched_gaps": gaps, "summaries": summaries}

