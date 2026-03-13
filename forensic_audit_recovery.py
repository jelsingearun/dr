import csv
import datetime as dt
import filecmp
import hashlib
import json
import mimetypes
import os
import py_compile
import shutil
import stat
import subprocess
import sys
import tarfile
import traceback
import zipfile
from pathlib import Path
from typing import Any
import xml.etree.ElementTree as ET

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "forensic_reports"
BACKUP_DIR = OUTPUT_DIR / "backups"

TEXT_EXTENSIONS = {
    ".py", ".md", ".txt", ".json", ".yaml", ".yml", ".xml", ".csv", ".js", ".jsx", ".ts", ".tsx", ".css", ".html", ".bat", ".ps1", ".toml"
}

BINARY_SIGNATURES = {
    b"\x4d\x5a": "PE/EXE",
    b"\x7fELF": "ELF",
    b"PK\x03\x04": "ZIP",
    b"\x89PNG\r\n\x1a\n": "PNG",
    b"\xff\xd8\xff": "JPEG",
    b"GIF87a": "GIF",
    b"GIF89a": "GIF",
    b"%PDF": "PDF",
    b"RIFF": "RIFF",
    b"ID3": "MP3",
}

MEDIA_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".mp4", ".avi", ".mov", ".wav", ".mp3", ".pdf"}
ARCHIVE_EXTENSIONS = {".zip", ".tar", ".gz", ".bz2", ".xz", ".7z"}


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def detect_text_encoding(raw: bytes) -> tuple[str, bool]:
    if not raw:
        return "empty", True
    for enc in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
        try:
            raw.decode(enc)
            return enc, True
        except Exception:
            continue
    return "unknown", False


def permission_string(path: Path) -> str:
    mode = path.stat().st_mode
    return stat.filemode(mode)


def try_parse_data_file(path: Path, text: str) -> list[str]:
    issues: list[str] = []
    ext = path.suffix.lower()
    try:
        if ext == ".json":
            json.loads(text)
        elif ext in {".yaml", ".yml"}:
            if yaml is None:
                issues.append("yaml-parser-unavailable")
            else:
                yaml.safe_load(text)
        elif ext == ".xml":
            ET.fromstring(text)
        elif ext == ".csv":
            sample = text.splitlines()
            if sample:
                dialect = csv.Sniffer().sniff("\n".join(sample[:20]))
                reader = csv.reader(sample, dialect)
                widths = [len(r) for r in reader if r]
                if widths and len(set(widths)) > 1:
                    issues.append("csv-inconsistent-column-count")
    except Exception as e:
        issues.append(f"parse-failed:{type(e).__name__}:{e}")
    return issues


def check_archive(path: Path) -> list[str]:
    issues: list[str] = []
    ext = path.suffix.lower()
    try:
        if ext == ".zip":
            with zipfile.ZipFile(path, "r") as zf:
                bad = zf.testzip()
                if bad:
                    issues.append(f"zip-bad-entry:{bad}")
        elif ext in {".tar", ".gz", ".bz2", ".xz"}:
            with tarfile.open(path, "r:*") as tf:
                for m in tf.getmembers()[:2000]:
                    _ = m.name
        elif ext == ".7z":
            issues.append("archive-validation-not-supported:7z")
    except Exception as e:
        issues.append(f"archive-parse-failed:{type(e).__name__}:{e}")
    return issues


def check_media_header(path: Path, head: bytes) -> list[str]:
    issues: list[str] = []
    ext = path.suffix.lower()
    if ext == ".png" and not head.startswith(b"\x89PNG\r\n\x1a\n"):
        issues.append("invalid-png-header")
    elif ext in {".jpg", ".jpeg"} and not head.startswith(b"\xff\xd8\xff"):
        issues.append("invalid-jpeg-header")
    elif ext == ".gif" and not (head.startswith(b"GIF87a") or head.startswith(b"GIF89a")):
        issues.append("invalid-gif-header")
    elif ext == ".pdf" and not head.startswith(b"%PDF"):
        issues.append("invalid-pdf-header")
    elif ext == ".mp4" and b"ftyp" not in head[:64]:
        issues.append("weak-mp4-header-signal")
    elif ext == ".wav" and not head.startswith(b"RIFF"):
        issues.append("invalid-wav-header")
    elif ext == ".mp3" and not (head.startswith(b"ID3") or head[:2] == b"\xff\xfb"):
        issues.append("weak-mp3-header-signal")
    return issues


def validate_python_syntax(path: Path) -> list[str]:
    issues: list[str] = []
    try:
        py_compile.compile(str(path), doraise=True)
    except Exception as e:
        issues.append(f"python-syntax-error:{e}")
    return issues


def find_venv_candidates(root: Path) -> list[Path]:
    names = {"venv", "env", ".venv", "virtualenv"}
    candidates = []
    for d in root.iterdir():
        if d.is_dir() and d.name.lower() in names:
            candidates.append(d)
    return candidates


def run_cmd(args: list[str], cwd: Path | None = None, timeout: int = 120) -> tuple[int, str, str]:
    proc = subprocess.run(
        args,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def parse_requirements(path: Path) -> list[str]:
    reqs: list[str] = []
    if not path.exists():
        return reqs
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        reqs.append(line)
    return reqs


def pkg_name_from_req(req: str) -> str:
    for sep in ("==", "<=", ">=", "~=", "<", ">", "!="):
        if sep in req:
            return req.split(sep, 1)[0].strip().split("[", 1)[0]
    return req.split("[", 1)[0]


def backup_file(path: Path) -> Path:
    rel = path.relative_to(ROOT)
    dst = BACKUP_DIR / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, dst)
    return dst


def remove_null_bytes_text_file(path: Path) -> tuple[bool, str]:
    raw = path.read_bytes()
    if b"\x00" not in raw:
        return False, "no-null-bytes"
    backup_file(path)
    cleaned = raw.replace(b"\x00", b"")
    path.write_bytes(cleaned)
    return True, "null-bytes-removed"


def verify_dist_info(site_packages: Path) -> dict[str, Any]:
    result = {
        "dist_info_count": 0,
        "broken_dist_info": [],
    }
    if not site_packages.exists():
        result["broken_dist_info"].append("site-packages-missing")
        return result

    for d in site_packages.glob("*.dist-info"):
        result["dist_info_count"] += 1
        metadata = d / "METADATA"
        record = d / "RECORD"
        missing = []
        if not metadata.exists():
            missing.append("METADATA")
        if not record.exists():
            missing.append("RECORD")
        if missing:
            result["broken_dist_info"].append({"path": str(d), "missing": missing})
    return result


def compute_score(summary: dict[str, Any]) -> int:
    score = 100
    score -= min(40, summary["corrupted_files"] * 4)
    score -= min(25, summary["unrecoverable_files"] * 5)
    score -= min(20, summary["dependency_issues"] * 4)
    score -= min(15, summary["env_issues"] * 3)
    return max(0, min(100, score))


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    manifest_csv = OUTPUT_DIR / "file_manifest.csv"
    findings_json = OUTPUT_DIR / "forensic_findings.json"
    report_md = OUTPUT_DIR / "FINAL_DIAGNOSTIC_REPORT.md"

    files: list[Path] = [
        p for p in ROOT.rglob("*") if p.is_file() and OUTPUT_DIR not in p.parents
    ]

    records: list[dict[str, Any]] = []
    issues: list[dict[str, Any]] = []
    repaired: list[dict[str, Any]] = []
    unrecoverable: list[dict[str, Any]] = []

    hash_index: dict[str, list[str]] = {}

    for path in files:
        rec: dict[str, Any] = {
            "absolute_path": str(path.resolve()),
            "extension": path.suffix.lower(),
            "size_bytes": path.stat().st_size,
            "mime_type": mimetypes.guess_type(str(path))[0] or "application/octet-stream",
            "encoding": "binary",
            "sha256": "",
            "modified": dt.datetime.fromtimestamp(path.stat().st_mtime).isoformat(),
            "permissions": permission_string(path),
            "is_symlink": path.is_symlink(),
            "readable": True,
        }

        try:
            raw = path.read_bytes()
            rec["sha256"] = hashlib.sha256(raw).hexdigest()
            head = raw[:64]

            hash_index.setdefault(rec["sha256"], []).append(str(path.relative_to(ROOT)))

            encoding, decodable = detect_text_encoding(raw)
            if path.suffix.lower() in TEXT_EXTENSIONS:
                rec["encoding"] = encoding
                if not decodable:
                    issues.append({"file": str(path), "issue": "encoding-corruption"})
                    rec["readable"] = False
                else:
                    text = raw.decode(encoding if encoding != "empty" else "utf-8", errors="replace")
                    if "\x00" in text:
                        issues.append({"file": str(path), "issue": "null-byte-contamination"})
                        ok, action = remove_null_bytes_text_file(path)
                        if ok:
                            repaired.append({"file": str(path), "action": action})
                    if path.suffix.lower() == ".py":
                        for i in validate_python_syntax(path):
                            issues.append({"file": str(path), "issue": i})
                    if path.suffix.lower() in {".json", ".yaml", ".yml", ".xml", ".csv"}:
                        for i in try_parse_data_file(path, text):
                            issues.append({"file": str(path), "issue": i})
                    if text and not text.endswith("\n") and path.suffix.lower() in {".py", ".json", ".yaml", ".yml", ".xml", ".csv"}:
                        issues.append({"file": str(path), "issue": "possible-incomplete-write:no-trailing-newline"})
            else:
                rec["encoding"] = "binary"
                if path.suffix.lower() in ARCHIVE_EXTENSIONS:
                    for i in check_archive(path):
                        issues.append({"file": str(path), "issue": i})
                if path.suffix.lower() in MEDIA_EXTENSIONS:
                    for i in check_media_header(path, head):
                        issues.append({"file": str(path), "issue": i})

                if len(raw) >= 2:
                    if path.suffix.lower() in {".exe", ".dll"} and not raw.startswith(b"MZ"):
                        issues.append({"file": str(path), "issue": "invalid-pe-signature"})
        except Exception as e:
            rec["readable"] = False
            rec["sha256"] = ""
            issues.append({"file": str(path), "issue": f"unreadable:{type(e).__name__}:{e}"})
            unrecoverable.append({"file": str(path), "reason": f"read-failure:{e}"})

        records.append(rec)

    duplicates = [paths for paths in hash_index.values() if len(paths) > 1]

    broken_symlinks = []
    for p in ROOT.rglob("*"):
        if p.is_symlink() and not p.exists():
            broken_symlinks.append(str(p))
            issues.append({"file": str(p), "issue": "broken-symlink"})

    venv_candidates = find_venv_candidates(ROOT)
    venv_info: dict[str, Any] = {
        "candidates": [str(v) for v in venv_candidates],
        "active_venv": None,
        "interpreter": None,
        "pip": None,
        "site_packages": None,
        "interpreter_ok": False,
        "pip_ok": False,
        "env_issues": [],
        "dist_info": {},
    }

    if venv_candidates:
        venv = venv_candidates[0]
        py = venv / "Scripts" / "python.exe"
        pip = venv / "Scripts" / "pip.exe"
        sp = venv / "Lib" / "site-packages"

        venv_info["active_venv"] = str(venv)
        venv_info["interpreter"] = str(py)
        venv_info["pip"] = str(pip)
        venv_info["site_packages"] = str(sp)

        if py.exists():
            rc, out, err = run_cmd([str(py), "--version"])
            venv_info["interpreter_ok"] = rc == 0
            venv_info["interpreter_version"] = out or err
            if rc != 0:
                venv_info["env_issues"].append("python-interpreter-launch-failed")
        else:
            venv_info["env_issues"].append("python-interpreter-missing")

        if pip.exists():
            rc, out, err = run_cmd([str(pip), "--version"])
            venv_info["pip_ok"] = rc == 0
            venv_info["pip_version"] = out or err
            if rc != 0:
                venv_info["env_issues"].append("pip-launch-failed")
        else:
            venv_info["env_issues"].append("pip-missing")

        venv_info["dist_info"] = verify_dist_info(sp)

        if venv_info["dist_info"].get("broken_dist_info"):
            issues.append({"file": str(sp), "issue": "broken-dist-info-metadata"})

    else:
        venv_info["env_issues"].append("no-virtual-environment-detected")

    dependency_issues: list[str] = []
    manifests = {
        "requirements.txt": ROOT / "requirements.txt",
        "pyproject.toml": ROOT / "pyproject.toml",
        "setup.py": ROOT / "setup.py",
        "Pipfile": ROOT / "Pipfile",
        "environment.yml": ROOT / "environment.yml",
    }

    deps: dict[str, Any] = {k: v.exists() for k, v in manifests.items()}
    reqs = parse_requirements(manifests["requirements.txt"])
    deps["requirements_count"] = len(reqs)

    pip_check_out = ""
    pip_freeze_out = ""

    if venv_info.get("pip") and Path(venv_info["pip"]).exists():
        rc, out, err = run_cmd([venv_info["pip"], "check"], timeout=180)
        pip_check_out = (out or err).strip()
        if rc != 0:
            dependency_issues.append(f"pip-check-failed:{pip_check_out}")

        rc, out, err = run_cmd([venv_info["pip"], "freeze"], timeout=180)
        if rc == 0:
            pip_freeze_out = out
        else:
            dependency_issues.append("pip-freeze-failed")

    installed_names = set()
    for line in pip_freeze_out.splitlines():
        if "==" in line:
            installed_names.add(line.split("==", 1)[0].lower())

    missing_from_requirements = []
    for req in reqs:
        name = pkg_name_from_req(req).lower()
        if name and name not in installed_names:
            missing_from_requirements.append(req)

    if missing_from_requirements:
        dependency_issues.append(f"missing-packages:{len(missing_from_requirements)}")

    repair_log: list[str] = []
    if missing_from_requirements and venv_info.get("pip") and Path(venv_info["pip"]).exists():
        pip = venv_info["pip"]
        rc, out, err = run_cmd([pip, "install", "-r", str(ROOT / "requirements.txt")], timeout=1800)
        repair_log.append(f"pip-install-r-requirements:rc={rc}")
        if rc != 0:
            repair_log.append(f"pip-install-error:{(out + ' ' + err)[:600]}")

    if dependency_issues and venv_info.get("pip") and Path(venv_info["pip"]).exists():
        pip = venv_info["pip"]
        rc, out, err = run_cmd([pip, "check"], timeout=180)
        if rc == 0:
            dependency_issues = [x for x in dependency_issues if not x.startswith("pip-check-failed")]

    runtime_checks: dict[str, Any] = {
        "imports_ok": True,
        "import_errors": [],
        "activation_script_exists": False,
        "python_exec_ok": False,
    }

    if venv_info.get("active_venv"):
        activate_ps1 = Path(venv_info["active_venv"]) / "Scripts" / "Activate.ps1"
        runtime_checks["activation_script_exists"] = activate_ps1.exists()

    if venv_info.get("interpreter") and Path(venv_info["interpreter"]).exists():
        py = venv_info["interpreter"]
        imports_to_test = ["fastapi", "cv2", "mediapipe", "numpy", "yaml", "requests", "pytest"]
        cmd = [
            py,
            "-c",
            (
                "import importlib, json; mods=" + repr(imports_to_test) +
                ";bad=[]\n"
                "for m in mods:\n"
                "  try:\n"
                "    importlib.import_module(m)\n"
                "  except Exception as e:\n"
                "    bad.append((m,str(e)))\n"
                "print(json.dumps(bad))"
            ),
        ]
        rc, out, err = run_cmd(cmd, timeout=240)
        runtime_checks["python_exec_ok"] = rc == 0
        if rc == 0:
            try:
                bad = json.loads(out or "[]")
                if bad:
                    runtime_checks["imports_ok"] = False
                    runtime_checks["import_errors"] = bad
            except Exception:
                runtime_checks["imports_ok"] = False
                runtime_checks["import_errors"].append(["__parser__", "failed to parse runtime import test output"])
        else:
            runtime_checks["imports_ok"] = False
            runtime_checks["import_errors"].append(["__python__", err or out])

    summary = {
        "total_files_scanned": len(records),
        "corrupted_files": len([i for i in issues if "failed" in i["issue"] or "corruption" in i["issue"] or "unreadable" in i["issue"]]),
        "repaired_files": len(repaired),
        "unrecoverable_files": len(unrecoverable),
        "dependency_issues": len(dependency_issues),
        "env_issues": len(venv_info.get("env_issues", [])),
    }
    summary["integrity_score"] = compute_score(summary)

    with manifest_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "absolute_path", "extension", "size_bytes", "mime_type", "encoding",
                "sha256", "modified", "permissions", "is_symlink", "readable"
            ],
        )
        writer.writeheader()
        writer.writerows(records)

    findings = {
        "generated_at": now_iso(),
        "root": str(ROOT),
        "summary": summary,
        "issues": issues,
        "repaired": repaired,
        "unrecoverable": unrecoverable,
        "duplicates_by_hash": duplicates,
        "broken_symlinks": broken_symlinks,
        "venv": venv_info,
        "dependency_manifest_presence": deps,
        "missing_from_requirements": missing_from_requirements,
        "dependency_issues": dependency_issues,
        "repair_log": repair_log,
        "runtime_checks": runtime_checks,
    }

    findings_json.write_text(json.dumps(findings, indent=2), encoding="utf-8")

    lines = []
    lines.append("# Final Diagnostic Report")
    lines.append("")
    lines.append(f"Generated: {findings['generated_at']}")
    lines.append("")
    lines.append("## Project File Health")
    lines.append(f"- Total files scanned: {summary['total_files_scanned']}")
    lines.append(f"- Corrupted files detected: {summary['corrupted_files']}")
    lines.append(f"- Repaired files: {summary['repaired_files']}")
    lines.append(f"- Unrecoverable files: {summary['unrecoverable_files']}")
    lines.append("")
    lines.append("## Virtual Environment Health")
    lines.append(f"- Interpreter status: {'OK' if venv_info.get('interpreter_ok') else 'FAIL'}")
    lines.append(f"- Pip status: {'OK' if venv_info.get('pip_ok') else 'FAIL'}")
    lines.append(f"- Installed package count: {venv_info.get('dist_info', {}).get('dist_info_count', 0)}")
    lines.append(f"- Broken packages (metadata anomalies): {len(venv_info.get('dist_info', {}).get('broken_dist_info', []))}")
    lines.append(f"- Dependency conflicts: {len(dependency_issues)}")
    lines.append("")
    lines.append("## Repair Log")
    if repair_log or repaired:
        for item in repair_log:
            lines.append(f"- {item}")
        for item in repaired:
            lines.append(f"- file-repair: {item['file']} -> {item['action']}")
    else:
        lines.append("- No repair actions were required.")
    lines.append("")
    lines.append("## Runtime Execution Test")
    lines.append(f"- Activation script exists: {runtime_checks['activation_script_exists']}")
    lines.append(f"- Interpreter execution: {runtime_checks['python_exec_ok']}")
    lines.append(f"- Import validation: {runtime_checks['imports_ok']}")
    if runtime_checks["import_errors"]:
        lines.append("- Import errors:")
        for mod, err in runtime_checks["import_errors"]:
            lines.append(f"  - {mod}: {err}")
    lines.append("")
    lines.append("## Final Project Integrity Score")
    lines.append(f"- Score: {summary['integrity_score']}/100")

    report_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(str(report_md))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        traceback.print_exc()
        raise
