#!/usr/bin/env python3
"""Mirror Kassel landmark GLBs and landmarks.json to HuggingFace dataset drivesim/landmarks.

Reads the HuggingFace token silently from /home/user/Documents/huggingface.txt and never
prints or logs it.

Usage:
    hf_mirror.py --upload-sector KS-001 [--dry-run]
    hf_mirror.py --upload-all-kassel [--dry-run]
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from pathlib import Path
from typing import Iterable

DEFAULT_REPO_ID = "drivesim/landmarks"
DEFAULT_REPO_TYPE = "dataset"
DEFAULT_TOKEN_FILE = "/home/user/Documents/huggingface.txt"


def load_token_quietly(token_file: str) -> str:
    """Read the HF token silently without ever logging or printing it."""
    p = Path(token_file)
    if not p.is_file():
        raise FileNotFoundError(f"HF token file not found: {token_file}")
    tok = p.read_text(encoding="utf-8").strip()
    if not tok:
        raise ValueError(f"HF token file is empty: {token_file}")
    return tok


def normalize_sector_id(raw: str) -> str:
    """Normalize forms like '1', 'KS-1', 'ks_001', 'KS001' into 'KS-001'."""
    s = raw.strip().upper()
    m = re.match(r"^(?:KS[-_ ]?)?0*(\d+)$", s)
    if not m:
        raise ValueError(f"Invalid sector ID '{raw}'; expected KS-XXX (e.g. KS-001)")
    num = int(m.group(1))
    if num < 1 or num > 999:
        raise ValueError(f"Sector number out of range in '{raw}'")
    return f"KS-{num:03d}"


def load_sectors_index(repo_root: Path) -> dict[str, dict]:
    sectors_path = repo_root / "models" / "kassel_v400" / "kassel_100_sectors.json"
    if not sectors_path.is_file():
        return {}
    data = json.loads(sectors_path.read_text(encoding="utf-8"))
    sectors = data.get("sectors", []) if isinstance(data, dict) else data
    out: dict[str, dict] = {}
    for s in sectors:
        if isinstance(s, dict) and "id" in s:
            out[str(s["id"]).upper()] = s
    return out


def load_landmarks_json(game_assets_dir: Path) -> dict:
    lj_path = game_assets_dir / "landmarks.json"
    if not lj_path.is_file():
        return {}
    try:
        return json.loads(lj_path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def find_sector_glbs(
    sector_id: str,
    game_assets_dir: Path,
    sectors_index: dict[str, dict],
    landmarks_manifest: dict,
) -> list[Path]:
    """Collect local GLBs belonging to a given KS-XXX sector."""
    lm_dir = game_assets_dir / "landmarks"
    num_str = sector_id.split("-")[1]  # e.g. '001'
    num_int = str(int(num_str))        # e.g. '1'
    found: dict[str, Path] = {}

    def add_if_exists(path: Path) -> None:
        if path.is_file() and path.suffix.lower() == ".glb":
            found[path.name] = path

    # 1. Explicit existing_landmark_ids from kassel_100_sectors.json
    sector_info = sectors_index.get(sector_id, {})
    for lm_id in sector_info.get("existing_landmark_ids", []) or []:
        add_if_exists(lm_dir / f"{lm_id}.glb")

    # 2. Filename patterns for new sector models:
    #    ks_001.glb, ks_001_*.glb, kassel_ks_001_*.glb, kassel_ks001_*.glb, ks001_*.glb
    if lm_dir.is_dir():
        patterns = [
            f"ks_{num_str}.glb",
            f"ks_{num_str}_*.glb",
            f"ks{num_str}_*.glb",
            f"ks{num_int}_*.glb",
            f"kassel_ks_{num_str}.glb",
            f"kassel_ks_{num_str}_*.glb",
            f"kassel_ks{num_str}_*.glb",
            f"kassel_ks{num_int}_*.glb",
        ]
        for pat in patterns:
            for match in glob.glob(str(lm_dir / pat)):
                add_if_exists(Path(match))

    # 3. Entries in landmarks.json carrying explicit sector tag (e.g. "sector": "KS-001")
    #    or kassel_* id listed in existing_landmark_ids
    for b in landmarks_manifest.get("buildings", []) or []:
        if not isinstance(b, dict):
            continue
        b_sector = str(b.get("sector", "")).upper()
        if b_sector == sector_id:
            glb = b.get("glb")
            if glb:
                add_if_exists(game_assets_dir / glb)
        elif sector_info and b.get("id") in set(sector_info.get("existing_landmark_ids", []) or []):
            glb = b.get("glb")
            if glb:
                add_if_exists(game_assets_dir / glb)

    return [found[k] for k in sorted(found)]


def find_all_kassel_glbs(game_assets_dir: Path, landmarks_manifest: dict | None = None) -> list[Path]:
    """Collect all Kassel sector GLBs (registered KS-* entries plus ks*/kassel_* GLBs on disk)."""
    lm_dir = game_assets_dir / "landmarks"
    found: dict[str, Path] = {}
    if landmarks_manifest:
        for b in landmarks_manifest.get("buildings", []) or []:
            if not isinstance(b, dict):
                continue
            sid = str(b.get("sectorId") or b.get("sector") or "").upper()
            rel = str(b.get("glb") or "")
            if not rel:
                continue
            bn = os.path.basename(rel)
            if sid.startswith("KS-") or bn.startswith(("ks_", "ks0", "ks1", "kassel_")):
                p = game_assets_dir / rel
                if p.is_file() and p.suffix.lower() == ".glb":
                    found[rel] = p
    if lm_dir.is_dir():
        for pat in ("ks_*.glb", "ks[0-9][0-9][0-9]_*.glb", "kassel_*.glb"):
            for p in lm_dir.glob(pat):
                if p.is_file():
                    rel = p.relative_to(game_assets_dir).as_posix()
                    found.setdefault(rel, p)
    return [found[k] for k in sorted(found)]


def build_upload_plan(local_files: Iterable[Path], game_assets_dir: Path, include_manifest: bool = True) -> list[tuple[Path, str]]:
    """Return ordered list of (local_path, path_in_repo)."""
    plan: list[tuple[Path, str]] = []
    seen_repo_paths: set[str] = set()

    for p in local_files:
        rel = p.resolve().relative_to(game_assets_dir.resolve()).as_posix()
        if rel not in seen_repo_paths:
            plan.append((p, rel))
            seen_repo_paths.add(rel)

    if include_manifest:
        manifest = game_assets_dir / "landmarks.json"
        if manifest.is_file() and "landmarks.json" not in seen_repo_paths:
            plan.append((manifest, "landmarks.json"))

    return plan


def format_size(n: int) -> str:
    if n >= 1024 * 1024 * 1024:
        return f"{n / (1024 ** 3):.3f} GiB"
    if n >= 1024 * 1024:
        return f"{n / (1024 ** 2):.2f} MiB"
    if n >= 1024:
        return f"{n / 1024:.1f} KiB"
    return f"{n} B"


def execute_plan(
    plan: list[tuple[Path, str]],
    repo_id: str,
    repo_type: str,
    token: str,
    commit_message: str,
    dry_run: bool,
) -> int:
    total_bytes = sum(p.stat().st_size for p, _ in plan)
    print(f"Repository : {repo_id} ({repo_type})")
    print(f"Mode       : {'DRY-RUN (no network write)' if dry_run else 'UPLOAD'}")
    print(f"Files      : {len(plan)} ({format_size(total_bytes)})")

    for local_path, repo_path in plan:
        size = local_path.stat().st_size
        print(f"  + {local_path}  ->  {repo_path}  ({format_size(size)})")

    if dry_run:
        print("Dry-run complete: 0 files uploaded.")
        return 0

    if not plan:
        print("Nothing to upload.")
        return 0

    from huggingface_hub import CommitOperationAdd, HfApi

    api = HfApi(token=token)
    # Skip files already present on remote with identical byte size to avoid redundant re-uploads
    try:
        remote_sizes = {
            f.rfilename: f.size
            for f in api.list_repo_tree(repo_id=repo_id, repo_type=repo_type, recursive=True)
            if hasattr(f, "size")
        }
    except Exception:
        remote_sizes = {}

    filtered_plan = [
        (lp, rp) for lp, rp in plan
        if rp == "landmarks.json" or remote_sizes.get(rp) != lp.stat().st_size
    ]
    skipped = len(plan) - len(filtered_plan)
    if skipped:
        print(f"Skipping {skipped} unchanged files already matching size on {repo_id}.")
    if not filtered_plan:
        print("All files already up to date on remote.")
        return 0

    batch_size = 150
    uploaded = 0
    for start in range(0, len(filtered_plan), batch_size):
        chunk = filtered_plan[start:start + batch_size]
        part = f" (batch {start // batch_size + 1}/{(len(filtered_plan) + batch_size - 1) // batch_size})" if len(filtered_plan) > batch_size else ""
        operations = [CommitOperationAdd(path_in_repo=rp, path_or_fileobj=str(lp)) for lp, rp in chunk]
        api.create_commit(
            repo_id=repo_id,
            repo_type=repo_type,
            operations=operations,
            commit_message=f"{commit_message}{part}",
        )
        uploaded += len(chunk)
        print(f"  Committed {uploaded}/{len(filtered_plan)} files{part}...", flush=True)
    print(f"Uploaded {uploaded} files ({format_size(sum(lp.stat().st_size for lp, _ in filtered_plan))}) to {repo_id}.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Mirror Kassel landmark GLBs + landmarks.json to HuggingFace drivesim/landmarks."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--upload-sector",
        metavar="KS-XXX",
        help="Upload GLBs belonging to a single sector (e.g. KS-001) plus landmarks.json.",
    )
    group.add_argument(
        "--upload-all-kassel",
        action="store_true",
        help="Upload all docs/game_assets/landmarks/ks_*.glb plus landmarks.json.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would be uploaded without touching HuggingFace.",
    )
    parser.add_argument(
        "--repo-id",
        default=DEFAULT_REPO_ID,
        help=f"HuggingFace dataset repo ID (default: {DEFAULT_REPO_ID}).",
    )
    parser.add_argument(
        "--repo-type",
        default=DEFAULT_REPO_TYPE,
        choices=["dataset", "model"],
        help=f"HF repo type (default: {DEFAULT_REPO_TYPE}).",
    )
    parser.add_argument(
        "--token-file",
        default=DEFAULT_TOKEN_FILE,
        help=f"Path to HF token file (default: {DEFAULT_TOKEN_FILE}).",
    )
    parser.add_argument(
        "--game-assets-dir",
        default=None,
        help="Override docs/game_assets directory path.",
    )
    args = parser.parse_args(argv)

    script_path = Path(__file__).resolve()
    repo_root = script_path.parents[3]
    game_assets_dir = Path(args.game_assets_dir).resolve() if args.game_assets_dir else (repo_root / "docs" / "game_assets")

    if not game_assets_dir.is_dir():
        print(f"ERROR: game_assets directory not found: {game_assets_dir}", file=sys.stderr)
        return 1

    token = load_token_quietly(args.token_file)

    if args.upload_sector:
        sector_id = normalize_sector_id(args.upload_sector)
        sectors_index = load_sectors_index(repo_root)
        manifest = load_landmarks_json(game_assets_dir)
        glbs = find_sector_glbs(sector_id, game_assets_dir, sectors_index, manifest)
        print(f"Sector     : {sector_id} ({len(glbs)} GLB files matched)")
        if not glbs:
            print(f"WARNING: No local GLB files found for sector {sector_id}.", file=sys.stderr)
        plan = build_upload_plan(glbs, game_assets_dir, include_manifest=True)
        msg = f"Mirror {sector_id} landmarks ({len(glbs)} GLBs + landmarks.json)"
        return execute_plan(plan, args.repo_id, args.repo_type, token, msg, args.dry_run)

    # --upload-all-kassel
    manifest = load_landmarks_json(game_assets_dir)
    glbs = find_all_kassel_glbs(game_assets_dir, landmarks_manifest=manifest)
    print(f"Kassel GLB : {len(glbs)} Kassel GLB files matched")
    if not glbs:
        print("WARNING: No Kassel GLB files found.", file=sys.stderr)
    plan = build_upload_plan(glbs, game_assets_dir, include_manifest=True)
    msg = f"Mirror all Kassel sector landmarks ({len(glbs)} GLBs + landmarks.json)"
    return execute_plan(plan, args.repo_id, args.repo_type, token, msg, args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
