#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unified fast CLI pipeline for Kassel v400 Sector Masters (KS-001 .. KS-100).

Modes:
  --brief --sector KS-XXX
      Ensures sector dir + FSB extraction, prints a compact summary of bbox,
      tiles, existing legacy IDs, LoD2 buildings, OSM shops/names/tramways,
      and street_refs photos so the sector master does not waste tokens
      reading massive JSON/Python files.

  --run --sector KS-XXX --cycle N --builder <path/to/build_ks_xxx.py> [--skip-build]
      Runs the complete verified cycle in one shot:
        1. Blender build via /home/user/.local/bin/drivesim-run blender -- blender -b --python-exit-code 1 -P <builder>
        2. Finds all GLBs registered in landmarks.json for sectorId == KS-XXX
        3. Runs audit_kassel_sector.py --sector KS-XXX --glb ... --builder <builder> --check-registered
        4. Builds cameras via ksh.build_sector_cameras(KS-XXX, N, ...)
        5. Renders in real DriveSim 3.0.0 C++ EGL engine via render_engine_qa.py (--view-radius 1500 --quality high)
        6. Generates 1:1 comparison sheets via make_comparison_sheet.py
        7. Prints concise summary + exact paths of every sheet & diagnostic render for visual read_file critique.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import subprocess
import sys

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import kassel_sector_helpers as ksh

VENV_PY = "/home/user/.local/opt/drivesim-venv/bin/python"
DRIVESIM_RUN = "/home/user/.local/bin/drivesim-run"
BLENDER_BIN = "/home/user/.local/bin/blender"
AUDIT_SCRIPT = os.path.join(TOOLS_DIR, "audit_kassel_sector.py")
RENDER_SCRIPT = os.path.join(TOOLS_DIR, "render_engine_qa.py")
SHEET_SCRIPT = os.path.join(TOOLS_DIR, "make_comparison_sheet.py")
ASSETS_DIR = ksh.ASSETS_DIR
LANDMARKS_JSON = ksh.LANDMARKS_JSON


def cmd_brief(sector_id: str) -> int:
    sec = ksh.load_sector(sector_id)
    sid = sec["id"]
    sdir = ksh.sector_dir(sid)
    fsb_path = os.path.join(sdir, "build", "fsb_sector.json")
    if not os.path.exists(fsb_path):
        fsb = ksh.extract_fsb_sector_data(sid, out_json=fsb_path)
    else:
        fsb = json.load(open(fsb_path, "r", encoding="utf-8"))

    refs_dir = os.path.join(sdir, "refs")
    lod2_p = os.path.join(refs_dir, "lod2_ground_truth.json")
    osm_p = os.path.join(refs_dir, "osm_ground_truth.json")
    sv_p = os.path.join(refs_dir, "sv_camera_truth.json")
    dop_p = os.path.join(refs_dir, "aerial_dop20.jpg")

    lod2_blds = json.load(open(lod2_p)).get("buildings", []) if os.path.exists(lod2_p) else []
    osm = json.load(open(osm_p)) if os.path.exists(osm_p) else {}
    sv = json.load(open(sv_p)) if os.path.exists(sv_p) else {}

    print(f"=== SECTOR BRIEF: {sid} — {sec.get('name')} (Tier {sec.get('tier')}, {sec.get('district')}) ===")
    print(f"dir: {sdir}")
    print(f"bbox_world: {sec['bbox_world']}  anchor_xz: {sec['anchor_xz']}  tiles: {sec.get('tiles')}")
    elev = fsb.get("elevation", {})
    print(f"terrain_y: anchor={elev.get('anchor_y')} min={elev.get('min_y')} max={elev.get('max_y')} | fsb_roads={len(fsb.get('roads',[]))} fsb_junctions={len(fsb.get('junctions',[]))} fsb_stops={len(fsb.get('stops',[]))} fsb_rails={len(fsb.get('rails',[]))}")
    print(f"existing_landmark_ids (pass as supersedes): {sec.get('existing_landmark_ids', [])}")
    print(f"existing_model_dirs: {sec.get('existing_model_dirs', [])}")
    print(f"neighbors: {sec.get('neighbors', [])}")
    print(f"key_features: {sec.get('key_features', [])}")
    print(f"DOP20: {dop_p} ({'OK' if os.path.exists(dop_p) else 'MISSING'})")

    # LoD2 summary
    heights = [float(b.get("height_above_ground_m") or 0) for b in lod2_blds]
    areas = [float(b.get("footprint_area_m2") or 0) for b in lod2_blds]
    tall = sorted(lod2_blds, key=lambda b: -(b.get("height_above_ground_m") or 0))[:8]
    print(f"LoD2: {len(lod2_blds)} buildings | height min={min(heights) if heights else 0:.1f}m med={sorted(heights)[len(heights)//2] if heights else 0:.1f}m max={max(heights) if heights else 0:.1f}m | total_area={sum(areas):.0f}m2")
    for b in tall[:5]:
        print(f"  tall_lod2: h={b.get('height_above_ground_m',0):.1f}m area={b.get('footprint_area_m2',0):.0f}m2 ctr={b.get('center_world')}")

    # OSM summary
    osm_blds = osm.get("buildings", [])
    named_blds = [b for b in osm_blds if b.get("name")]
    shops = [s for s in osm.get("shops", []) if s.get("name")]
    print(f"OSM: buildings={len(osm_blds)} (named={len(named_blds)}) streets={len(osm.get('streets',[]))} tramways={len(osm.get('tramways',[]))} transit_stops={len(osm.get('transit_stops',[]))} shops={len(shops)}")
    if named_blds:
        print("  named_osm_buildings:", [f"{b['name']}({b.get('building')},h={b.get('height_m') or b.get('levels')})" for b in named_blds[:12]])
    if shops:
        print("  sample_shops:", [s["name"] for s in shops[:15]])

    # Street photos summary
    shots = sv.get("shots", [])
    print(f"Street refs ({len(shots)} shots):")
    for sh in shots[:12]:
        img_abs = os.path.join(refs_dir, sh.get("img_path", ""))
        print(f"  - {sh.get('id')} | {sh.get('source')} | wx={sh.get('wx')} wz={sh.get('wz')} hdg={sh.get('headingDeg')} vfov={sh.get('vfovDeg')} | {str(sh.get('caption',''))[:80]} | {img_abs}")
    return 0



def _run_with_retry(cmd: list[str], label: str, tries: int = 3, backoff_s: float = 15.0) -> int:
    """Run a pipeline subprocess with bounded retries on transient failures/timeouts."""
    import time as _time
    rc = 1
    for attempt in range(1, tries + 1):
        print(f"[sector_pipeline] {label} (attempt {attempt}/{tries})...", flush=True)
        try:
            r = subprocess.run(cmd, timeout=1800)
            rc = r.returncode
        except subprocess.TimeoutExpired:
            rc = 124
            print(f"[sector_pipeline] WARN: {label} timed out (rc=124)", file=sys.stderr, flush=True)
        if rc == 0:
            return 0
        print(f"[sector_pipeline] WARN: {label} failed rc={rc} (attempt {attempt}/{tries})", file=sys.stderr, flush=True)
        if attempt < tries:
            _time.sleep(backoff_s * attempt)
    return rc

def cmd_run(sector_id: str, cycle: int, builder: str, skip_build: bool = False) -> int:
    sec = ksh.load_sector(sector_id)
    sid = sec["id"]
    sdir = ksh.sector_dir(sid)
    qa_dir = os.path.join(sdir, "qa")
    os.makedirs(qa_dir, exist_ok=True)

    # 1. Blender build
    if skip_build:
        print(
            f"[sector_pipeline] WARN: --skip-build used for {sid} Cycle {cycle}. "
            "0-diff / --skip-build passes do NOT count as new modeling improvement cycles!",
            file=sys.stderr,
        )
    else:
        if not os.path.exists(builder):
            print(f"ERROR: builder not found: {builder}", file=sys.stderr)
            return 2
        print(f"[sector_pipeline] 1/5 Building {sid} Cycle {cycle} via drivesim-run blender...")
        cmd = [DRIVESIM_RUN, "blender", "--", BLENDER_BIN, "--background", "--python-exit-code", "1", "--python", builder]
        rc = _run_with_retry(cmd, f"Blender build {sid} c{cycle}")
        if rc != 0:
            print(f"[sector_pipeline] FAIL: Blender exited {rc}", file=sys.stderr)
            return rc

    # 2. Discover registered non-tree GLBs owned by this sector
    data = json.load(open(LANDMARKS_JSON, "r", encoding="utf-8"))
    sec_entries = [b for b in data.get("buildings", []) if b.get("sectorId") == sid]
    glb_paths: list[str] = []
    seen: set[str] = set()
    for e in sec_entries:
        rel = str(e.get("glb", ""))
        if not rel or "tree_" in os.path.basename(rel):
            continue
        absp = os.path.join(ASSETS_DIR, rel)
        if absp not in seen:
            seen.add(absp)
            glb_paths.append(absp)

    if not glb_paths:
        print(f"[sector_pipeline] FAIL: No non-tree GLBs registered in landmarks.json with sectorId=='{sid}'!", file=sys.stderr)
        return 3

    print(f"[sector_pipeline] 2/5 Auditing {len(glb_paths)} GLBs ({len(sec_entries)} total entries incl. trees)...")
    audit_json = os.path.join(qa_dir, f"audit_cycle_{cycle:02d}.json")
    acmd = [VENV_PY, AUDIT_SCRIPT, "--sector", sid, "--check-registered", "--json-out", audit_json]
    for g in glb_paths:
        acmd.extend(["--glb", g])
    if builder and os.path.exists(builder):
        acmd.extend(["--builder", builder])
    if int(sec.get("tier", 3)) == 1:
        acmd.append("--hero")
    arc = _run_with_retry(acmd, f"Audit {sid} c{cycle}", tries=2, backoff_s=5.0)
    if arc != 0:
        print(f"[sector_pipeline] FAIL: audit_kassel_sector.py exited {arc} (see {audit_json})", file=sys.stderr)
        return arc
    if skip_build and os.path.exists(audit_json):
        try:
            aj = json.load(open(audit_json, "r", encoding="utf-8"))
            aj["skip_build"] = True
            with open(audit_json, "w", encoding="utf-8") as f:
                json.dump(aj, f, indent=2)
        except Exception:
            pass

    # 3. Build cameras
    cams_json = os.path.join(qa_dir, f"cameras_cycle_{cycle:02d}.json")
    print(f"[sector_pipeline] 3/5 Building cameras -> {cams_json}")
    cam_payload = ksh.build_sector_cameras(sid, cycle, cams_json)

    # 4. Real C++ EGL engine render
    print(f"[sector_pipeline] 4/5 Rendering {cam_payload['total_cameras']} shots in real DriveSim C++ EGL engine...")
    slots = os.environ.get("DRIVESIM_EGL_SLOTS", "6")
    rcmd = [VENV_PY, RENDER_SCRIPT, "--cameras", cams_json, "--view-radius", "1500", "--quality", "high", "--slots", slots]
    rrc = _run_with_retry(rcmd, f"EGL render {sid} c{cycle}", tries=3, backoff_s=20.0)
    if rrc != 0:
        print(f"[sector_pipeline] FAIL: render_engine_qa.py exited {rrc}", file=sys.stderr)
        return rrc

    # 5. 1:1 Comparison sheets
    pairs_json = cam_payload.get("comparison_pairs_path")
    sheets_dir = os.path.join(cam_payload["render_dir"], "sheets")
    os.makedirs(sheets_dir, exist_ok=True)
    if pairs_json and os.path.exists(pairs_json) and cam_payload.get("comparison_pairs_count", 0) > 0:
        print(f"[sector_pipeline] 5/5 Generating {cam_payload['comparison_pairs_count']} 1:1 comparison sheets + compact QA contact sheets -> {sheets_dir}")
        scmd = [VENV_PY, SHEET_SCRIPT, "--pairs", pairs_json, "--out-dir", sheets_dir, "--contact-dir", cam_payload["render_dir"]]
        sr = subprocess.run(scmd)
        if sr.returncode != 0:
            print(f"[sector_pipeline] WARN: make_comparison_sheet.py exited {sr.returncode}", file=sys.stderr)
    else:
        # Still stitch diag_*.jpg into qa_contact_overview.jpg for low-token visual review
        try:
            import make_comparison_sheet as _mcs
            _diags = sorted(glob.glob(os.path.join(cam_payload["render_dir"], "diag_*.jpg")))
            if _diags:
                _mcs.make_contact_grid(_diags[:8], os.path.join(cam_payload["render_dir"], "qa_contact_overview.jpg"), cols=2, cell_w=1050, cell_h=620)
        except Exception:
            pass

    print(f"\n[sector_pipeline] === CYCLE {cycle} COMPLETE FOR {sid} ===")
    print(f"  audit_json : {audit_json}")
    print(f"  glbs       : {[os.path.basename(g) for g in glb_paths]}")
    print(f"  render_dir : {cam_payload['render_dir']}")
    contact_imgs = [
        p for p in (
            os.path.join(cam_payload["render_dir"], "qa_contact_overview.jpg"),
            os.path.join(cam_payload["render_dir"], "qa_contact_refs.jpg"),
        )
        if os.path.exists(p)
    ]
    if contact_imgs:
        print(f"  qa_contact_sheets ({len(contact_imgs)}) — READ THESE FIRST to save image tokens:")
        for p in contact_imgs:
            print(f"    {p}")
    diag_imgs = sorted(glob.glob(os.path.join(cam_payload["render_dir"], "diag_*.jpg")))
    sheet_imgs = sorted(glob.glob(os.path.join(sheets_dir, "*.jpg")))
    print(f"  diagnostics ({len(diag_imgs)}):")
    for p in diag_imgs:
        print(f"    {p}")
    print(f"  comparison_sheets ({len(sheet_imgs)}):")
    for p in sheet_imgs:
        print(f"    {p}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Unified Kassel v400 Sector Master pipeline")
    ap.add_argument("--sector", required=True, help="Sector ID, e.g. KS-001")
    ap.add_argument("--brief", action="store_true", help="Print compact ground-truth brief")
    ap.add_argument("--run", action="store_true", help="Run full build->audit->render->sheets cycle")
    ap.add_argument("--cycle", type=int, default=1, help="Cycle number (1..15)")
    ap.add_argument("--builder", default="", help="Path to build_ks_xxx.py")
    ap.add_argument("--skip-build", action="store_true", help="Skip Blender build step")
    args = ap.parse_args()
    if args.brief:
        return cmd_brief(args.sector)
    if args.run:
        return cmd_run(args.sector, args.cycle, args.builder, skip_build=args.skip_build)
    ap.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
