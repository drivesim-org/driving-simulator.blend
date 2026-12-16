#!/usr/bin/env python3
"""
Clean glTF 2.0 (.glb) image repacker & binary gate auditor.
Re-encodes embedded opaque textures to baseline SOF0 JPEG (progressive=False,
optimize=True) with optional per-image resolution/quality overrides, while
preserving transparent RGBA PNGs losslessly and maintaining strict 4-byte
alignment on all bufferViews.
"""
import io
import json
import os
import re
import struct
import sys
from PIL import Image


def check_jpeg_markers(raw: bytes):
    """Return (has_sof0, has_sof2) by walking actual JPEG segment markers."""
    if len(raw) < 4 or raw[:2] != b"\xff\xd8":
        return False, False
    pos = 2
    n = len(raw)
    sof0 = False
    sof2 = False
    while pos < n - 1:
        if raw[pos] != 0xFF:
            pos += 1
            continue
        while pos < n and raw[pos] == 0xFF:
            pos += 1
        if pos >= n:
            break
        marker = raw[pos]
        pos += 1
        if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
            continue
        if marker == 0xC0:
            sof0 = True
        elif marker == 0xC2:
            sof2 = True
        elif marker == 0xDA:  # Start of Scan - image entropy data follows
            break
        if pos + 2 > n:
            break
        seg_len = struct.unpack_from(">H", raw, pos)[0]
        pos += max(seg_len, 2)
    return sof0, sof2


def audit_glb(path: str):
    """Run DriveSim 3.0.0 binary quality gates on a GLB file."""
    data = open(path, "rb").read()
    size_mib = len(data) / 1048576.0
    jlen = struct.unpack_from("<I", data, 12)[0]
    jbytes = data[20:20 + jlen]
    j = json.loads(jbytes.decode("utf-8"))
    boff = 20 + jlen + 8
    bdata = data[boff:]

    sof2_count = 0
    webp_count = 0
    for img in j.get("images", []):
        mime = (img.get("mimeType") or "").lower()
        bv_idx = img.get("bufferView")
        if bv_idx is None:
            continue
        bv = j["bufferViews"][bv_idx]
        raw = bdata[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
        if mime == "image/webp" or (len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP"):
            webp_count += 1
        if raw[:2] == b"\xff\xd8":
            _, has_sof2 = check_jpeg_markers(raw)
            if has_sof2:
                sof2_count += 1

    ext_used = j.get("extensionsUsed", [])
    ext_req = j.get("extensionsRequired", [])
    has_draco = any("draco" in e.lower() for e in ext_used + ext_req)
    has_webp_ext = any("webp" in e.lower() for e in ext_used + ext_req)
    jtext = jbytes.decode("utf-8", errors="ignore")
    has_cyrillic = bool(re.search(r"[\u0400-\u04FF]", jtext))

    return {
        "path": path,
        "size_mib": size_mib,
        "size_bytes": len(data),
        "images": len(j.get("images", [])),
        "sof2": sof2_count,
        "webp": webp_count + (1 if has_webp_ext else 0),
        "draco": has_draco,
        "cyrillic": has_cyrillic,
    }


def repack_glb_images(src_path: str, dst_path: str, rules_fn=None, default_quality: int = 80, default_max_dim: int = 1024):
    """
    Repack all embedded images in src_path and write a clean GLB to dst_path.
    rules_fn(name, width, height, has_alpha) -> dict(keep_png=bool, max_dim=int, quality=int) or None.
    """
    data = open(src_path, "rb").read()
    magic, version, total_len = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and version == 2, f"Not a valid glTF 2.0 GLB: {src_path}"
    jlen, jtype = struct.unpack_from("<II", data, 12)
    assert jtype == 0x4E4F534A
    j = json.loads(data[20:20 + jlen].decode("utf-8"))
    blen, btype = struct.unpack_from("<II", data, 20 + jlen)
    assert btype == 0x004E4942
    bdata = data[20 + jlen + 8:20 + jlen + 8 + blen]

    bvs = j.get("bufferViews", [])
    images = j.get("images", [])
    img_bv_set = {img["bufferView"] for img in images if "bufferView" in img}

    # Pre-process images
    new_img_bytes = {}
    new_img_mimes = {}
    orig_img_total = 0
    new_img_total = 0

    for idx, img in enumerate(images):
        bv_idx = img.get("bufferView")
        if bv_idx is None:
            continue
        bv = bvs[bv_idx]
        raw = bdata[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
        orig_img_total += len(raw)

        im = Image.open(io.BytesIO(raw))
        has_alpha = False
        if im.mode in ("RGBA", "LA") or ("transparency" in im.info):
            rgba = im.convert("RGBA")
            amin, amax = rgba.getextrema()[3]
            if amin < 250:
                has_alpha = True

        name = img.get("name", f"img_{idx}")
        w, h = im.size
        cfg = rules_fn(name, w, h, has_alpha) if rules_fn else {}
        keep_png = cfg.get("keep_png", has_alpha)
        max_dim = cfg.get("max_dim", default_max_dim)
        quality = cfg.get("quality", default_quality)

        if max(w, h) > max_dim:
            scale = max_dim / float(max(w, h))
            nw = max(16, int(round(w * scale)))
            nh = max(16, int(round(h * scale)))
            im = im.resize((nw, nh), Image.Resampling.LANCZOS)

        buf = io.BytesIO()
        if keep_png:
            if im.mode not in ("RGBA", "RGB", "L"):
                im = im.convert("RGBA" if has_alpha else "RGB")
            im.save(buf, format="PNG", optimize=True)
            out_raw = buf.getvalue()
            # Keep original PNG if it was already smaller and not resized
            if len(out_raw) >= len(raw) and (im.size == (w, h)) and img.get("mimeType") == "image/png":
                out_raw = raw
            mime = "image/png"
        else:
            if im.mode not in ("RGB", "L"):
                im = im.convert("RGB")
            im.save(buf, format="JPEG", quality=quality, progressive=False, optimize=True, subsampling="4:2:0")
            out_raw = buf.getvalue()
            _, has_sof2 = check_jpeg_markers(out_raw)
            assert not has_sof2, f"Generated SOF2 JPEG for {name}"
            mime = "image/jpeg"

        new_img_bytes[bv_idx] = out_raw
        new_img_mimes[idx] = mime
        new_img_total += len(out_raw)

    # Rebuild binary buffer preserving all non-image bufferViews byte-for-byte with 4-byte alignment
    out_chunks = bytearray()
    for bv_idx, bv in enumerate(bvs):
        pad = (-len(out_chunks)) % 4
        if pad:
            out_chunks.extend(b"\x00" * pad)
        new_off = len(out_chunks)
        if bv_idx in new_img_bytes:
            chunk = new_img_bytes[bv_idx]
        else:
            old_off = bv.get("byteOffset", 0)
            chunk = bdata[old_off:old_off + bv["byteLength"]]
        out_chunks.extend(chunk)
        bv["byteOffset"] = new_off
        bv["byteLength"] = len(chunk)

    for idx, mime in new_img_mimes.items():
        images[idx]["mimeType"] = mime

    # Strip EXT_texture_webp if present
    for k in ("extensionsUsed", "extensionsRequired"):
        if k in j:
            j[k] = [e for e in j[k] if "webp" not in e.lower()]
            if not j[k]:
                del j[k]

    pad_bin = (-len(out_chunks)) % 4
    if pad_bin:
        out_chunks.extend(b"\x00" * pad_bin)

    j["buffers"][0]["byteLength"] = len(out_chunks)
    j_out = json.dumps(j, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    pad_json = (-len(j_out)) % 4
    if pad_json:
        j_out += b" " * pad_json

    total = 12 + 8 + len(j_out) + 8 + len(out_chunks)
    os.makedirs(os.path.dirname(os.path.abspath(dst_path)), exist_ok=True)
    with open(dst_path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(j_out), 0x4E4F534A))
        f.write(j_out)
        f.write(struct.pack("<II", len(out_chunks), 0x004E4942))
        f.write(out_chunks)

    rep = audit_glb(dst_path)
    print(f"[REPACK] {os.path.basename(src_path)} ({len(data)/1048576:.3f} MiB) -> {os.path.basename(dst_path)} ({rep['size_mib']:.3f} MiB) | imgs: {orig_img_total/1024:.1f}KB -> {new_img_total/1024:.1f}KB | SOF2={rep['sof2']} WebP={rep['webp']} Draco={rep['draco']} Cyr={rep['cyrillic']}")
    return rep


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--audit":
        for p in sys.argv[2:]:
            print(audit_glb(p))
