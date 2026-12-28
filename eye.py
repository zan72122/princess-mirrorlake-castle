#!/usr/bin/env python3
"""OpenCV Eye v3 — measurable sight for LLM 3D review.
ROLE (redefined by the greenhouse-castle verification, 2026-12-28): this tool
is NOT a defect finder and NOT a quality score. In a full production it found
0 of 55 defects first (vision found them all). Its proven uses are:
 (1) cause identification for an artifact already seen (e.g. banding period),
 (2) fix verification — re-measuring the exact region/metric a fix targeted,
 (3) tuning amounts (how far to push shadows/highlights).
WARNING: global laplacian_var FALLS when banding, speckle, hard wrinkles and
blown edges are removed. Higher is not better. micro_detail_ratio alone also
misleads (it rises when large contrast drops). Never grade a render by either.
Lessons from the v1 trial (Opus 5.6 audit, 2026-12-27) baked in:
 - ALL metrics are measured at a canonical width (default 1440px). v1 metrics
   moved with input size (flat_ratio 0.67 -> 0.07 on the same image); v2 resizes
   first, so numbers are comparable across renders, references and re-runs.
 - Gradient thresholds are relative to the depth map's own spread, not absolute.
 - Highlight/shadow percentiles are first-class (v1 missed the highlight ceiling
   that turned out to be the trial's biggest finding).
 - Sharpness is reported at 3 scales (1440/720/360) so fine detail can be told
   apart from structure; micro_detail_ratio = lap(1440)/lap(360).
 - Mean Lab a/b is reported (colour cast: lavender vs cyan was measurable).
 - Light direction: left-vs-right brightness gradient index.
 - Hough lines are normalised per 1000 edge pixels and flagged weak evidence.
 - Pseudo-depth (no --depth) is flagged reliable=false; its flat_ratio is a
   structural proxy only. With a real depth pass, reliable=true.
 - Optional --regions regions.json: [{"name":..,"x":..,"y":..,"w":..,"h":..}]
   with relative 0..1 coords, measured per region (matched-region comparison).
Usage: eye.py <image> [--depth <img>] [--out <dir>] [--width 1440] [--regions <json>]
Outputs in <out>: report.json, edges.png, depth_viz.png, normals.png,
  grid_heat.png, contours.png
"""
import sys, os, json, math
import cv2
import numpy as np

CANONICAL = 1440

def resize_to(img, width):
    h, w = img.shape[:2]
    if w == width: return img
    return cv2.resize(img, (width, int(h * width / w)), interpolation=cv2.INTER_AREA)

def lap_var(gray):
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())

def region_metrics(gray, edges):
    return {
        "lap_var": round(lap_var(gray), 1),
        "edge_density": round(float((edges > 0).mean()), 4),
        "mean_brightness": round(float(gray.mean()), 1),
        "p99_brightness": int(np.percentile(gray, 99)),
        "highlight_ratio_ge250": round(float((gray >= 250).mean()), 4),
        "shadow_ratio_le10": round(float((gray <= 10).mean()), 4),
    }

def banding_metrics(gray):
    """Horizontal banding: (a) streak energy on structure-free columns
    (method proven in production, eye_extra.py) and (b) periodicity of the
    row-mean profile after trend removal — the pair that identified a
    post-process banding artifact (period 24.5px, periodic share 58% -> 0.1%).
    Returns None fields when the image is too small to judge."""
    g = gray.astype(np.float32)
    h, w = g.shape
    if h < 80 or w < 130:
        return {"streak_energy": None, "dominant_period_px": None, "periodic_share": None}
    sx = cv2.blur(g, (121, 1))
    hp = sx - cv2.GaussianBlur(sx, (1, 41), sigmaX=0.1, sigmaY=9)
    e = cv2.blur(np.abs(cv2.Sobel(g, cv2.CV_32F, 1, 0)), (121, 9))
    flat = e < np.percentile(e, 35)
    streak = float(np.sqrt((hp[flat] ** 2).mean())) if flat.any() else None
    profile = g.mean(axis=1)
    trend = cv2.GaussianBlur(profile.reshape(-1, 1), (0, 0), sigmaX=25).ravel()
    resid = profile - trend
    spec = np.abs(np.fft.rfft(resid)) ** 2
    freqs = np.fft.rfftfreq(h, d=1.0)
    periods = np.where(freqs > 0, 1.0 / np.maximum(freqs, 1e-9), np.inf)
    band = (periods >= 6) & (periods <= 64)
    total = spec[1:].sum()
    if total <= 0 or not band.any():
        return {"streak_energy": round(streak, 3) if streak is not None else None,
                "dominant_period_px": None, "periodic_share": None}
    idx = np.where(band)[0]
    peak = idx[np.argmax(spec[idx])]
    near = band & (periods >= periods[peak] * 0.8) & (periods <= periods[peak] * 1.25)
    return {"streak_energy": round(streak, 3) if streak is not None else None,
            "dominant_period_px": round(float(periods[peak]), 1),
            "periodic_share": round(float(spec[near].sum() / total), 4)}

def main():
    args = sys.argv[1:]
    img_path = args[0]
    depth_path = None; out = "eye_out"; width = CANONICAL; regions_path = None
    i = 1
    while i < len(args):
        if args[i] == "--depth": depth_path = args[i+1]; i += 2
        elif args[i] == "--out": out = args[i+1]; i += 2
        elif args[i] == "--width": width = int(args[i+1]); i += 2
        elif args[i] == "--regions": regions_path = args[i+1]; i += 2
        else: i += 1
    os.makedirs(out, exist_ok=True)
    orig = cv2.imread(img_path)
    if orig is None: print("cannot read", img_path); sys.exit(1)
    orig_h, orig_w = orig.shape[:2]
    img = resize_to(orig, width)
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    cv2.imwrite(f"{out}/edges.png", edges)

    # --- multi-scale sharpness
    scales = {}
    for sw in (1440, 720, 360):
        g = resize_to(gray, sw) if w != sw else gray
        scales[str(sw)] = round(lap_var(g), 1)
    micro_detail_ratio = round(scales["1440"] / scales["360"], 3) if scales["360"] else None

    # --- brightness distribution (the v1 miss: highlight ceiling)
    brightness = {
        "p1": int(np.percentile(gray, 1)), "p50": int(np.percentile(gray, 50)),
        "p99": int(np.percentile(gray, 99)),
        "std": round(float(gray.std()), 1),
        "highlight_ratio_ge250": round(float((gray >= 250).mean()), 4),
        "shadow_ratio_le10": round(float((gray <= 10).mean()), 4),
    }
    # saturation-aware white blowout + near-black share (from eye_extra, proven
    # in production: a fully blown lantern was invisible to the global >=250
    # ratio but obvious here and in region stats — always check regions too)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    brightness["blown_white_ratio"] = round(float(((hsv[..., 2] >= 245) & (hsv[..., 1] <= 45)).mean()), 5)
    brightness["dark_ratio_le12"] = round(float((gray <= 12).mean()), 4)
    # --- horizontal banding (the greenhouse production's biggest OpenCV win)
    banding = banding_metrics(gray)
    # --- colour cast (Lab a/b means; a<0 green, b<0 blue)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2Lab).astype(np.float32)
    lab_ab = {"a_mean_signed": round(float(lab[..., 1].mean() - 128), 1),
              "b_mean_signed": round(float(lab[..., 2].mean() - 128), 1)}
    # --- light direction: left vs right brightness
    left_mean = float(gray[:, :w//2].mean()); right_mean = float(gray[:, w//2:].mean())
    light_lr = {"left_mean": round(left_mean, 1), "right_mean": round(right_mean, 1),
                "lr_gradient_index": round((right_mean - left_mean) / max(1.0, (left_mean + right_mean) / 2), 3)}
    # --- symmetry (stable at canonical size)
    flip = cv2.flip(gray, 1)
    sym_err = round(float(np.abs(gray.astype(int) - flip.astype(int)).mean()), 2)
    # --- 3x3 grid
    grid = []
    for r in range(3):
        row = []
        for c in range(3):
            cell_g = gray[r*h//3:(r+1)*h//3, c*w//3:(c+1)*w//3]
            cell_e = edges[r*h//3:(r+1)*h//3, c*w//3:(c+1)*w//3]
            row.append(region_metrics(cell_g, cell_e))
        grid.append(row)
    heat = np.zeros((h, w), np.uint8)
    for r in range(3):
        for c in range(3):
            heat[r*h//3:(r+1)*h//3, c*w//3:(c+1)*w//3] = int(min(255, grid[r][c]["edge_density"] * 255 * 3))
    cv2.imwrite(f"{out}/grid_heat.png", cv2.applyColorMap(heat, cv2.COLORMAP_JET))

    # --- depth: real pass or pseudo (flagged)
    real_depth = False
    if depth_path and os.path.exists(depth_path):
        d0 = cv2.imread(depth_path, cv2.IMREAD_GRAYSCALE)
        d = resize_to(d0, width); real_depth = True
    else:
        dist = cv2.distanceTransform(255 - edges, cv2.DIST_L2, 5)
        dist = cv2.normalize(dist, None, 0, 255, cv2.NORM_MINMAX)
        vgrad = np.tile(np.linspace(0, 255, h).reshape(-1, 1), (1, w)).astype(np.float32)
        d = (0.65 * dist + 0.35 * (255 - vgrad)).astype(np.uint8)
    cv2.imwrite(f"{out}/depth_viz.png", d)
    # gradient with RELATIVE threshold (spread-normalised): flat = gradient below
    # 5% of the depth map's p99 gradient. Stable across sizes at canonical width.
    dx = cv2.Sobel(d, cv2.CV_32F, 1, 0, ksize=3); dy = cv2.Sobel(d, cv2.CV_32F, 0, 1, ksize=3)
    mag = cv2.magnitude(dx, dy)
    thr = 0.05 * float(np.percentile(mag, 99)) if np.percentile(mag, 99) > 0 else 0
    depth_stats = {"mean": round(float(d.mean()), 1), "std": round(float(d.std()), 1),
                   "flat_ratio_relative": round(float((mag <= thr).mean()), 4),
                   "grad_threshold_used": round(float(thr), 2),
                   "reliable": real_depth,
                   "note": "real depth pass" if real_depth else "pseudo-depth: structural proxy only, do not use for geometry claims"}
    normals = np.zeros((h, w, 3), np.uint8)
    normals[..., 0] = cv2.normalize(dx, None, 0, 255, cv2.NORM_MINMAX)
    normals[..., 1] = cv2.normalize(dy, None, 0, 255, cv2.NORM_MINMAX)
    normals[..., 2] = cv2.normalize(255 - mag, None, 0, 255, cv2.NORM_MINMAX)
    cv2.imwrite(f"{out}/normals.png", normals)

    # --- perspective lines (weak evidence, normalised)
    lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=max(80, w//8), minLineLength=w//6, maxLineGap=20)
    n_lines = 0 if lines is None else int(np.asarray(lines).reshape(-1, 4).shape[0])
    edge_px = int((edges > 0).sum())
    hough = {"line_count": n_lines,
             "lines_per_1000_edge_px": round(n_lines * 1000 / max(1, edge_px), 2),
             "weak_evidence": True}

    # --- contours
    _, th = cv2.threshold(gray, 0, 255, cv2.THRESH_OTSU)
    cnts, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cnts = sorted(cnts, key=cv2.contourArea, reverse=True)[:5]
    contour_info = []; vis = img.copy()
    for ct in cnts:
        area = cv2.contourArea(ct); hull = cv2.convexHull(ct); ha = cv2.contourArea(hull)
        contour_info.append({"area_ratio": round(float(area / (h * w)), 4),
                             "perimeter": int(cv2.arcLength(ct, True)),
                             "solidity": round(float(area / ha), 3) if ha else 0})
        cv2.drawContours(vis, [ct], -1, (0, 255, 0), 2)
    cv2.imwrite(f"{out}/contours.png", vis)

    # --- optional named regions (relative coords)
    regions = None
    if regions_path and os.path.exists(regions_path):
        regions = {}
        for spec in json.load(open(regions_path)):
            x0, y0 = int(spec["x"] * w), int(spec["y"] * h)
            x1, y1 = int((spec["x"] + spec["w"]) * w), int((spec["y"] + spec["h"]) * h)
            rm = region_metrics(gray[y0:y1, x0:x1], edges[y0:y1, x0:x1])
            rm["banding"] = banding_metrics(gray[y0:y1, x0:x1])
            regions[spec["name"]] = rm

    report = {"version": 3, "image": img_path, "original_size": [orig_w, orig_h],
              "measured_at_width": width,
              "laplacian_var_by_scale": scales, "micro_detail_ratio_1440_over_360": micro_detail_ratio,
              "laplacian_var_global": scales[str(width)] if str(width) in scales else round(lap_var(gray), 1),
              "brightness": brightness, "banding": banding, "lab_ab_mean": lab_ab, "light_left_right": light_lr,
              "symmetry_error_mean_abs": sym_err, "grid_3x3": grid,
              "depth": depth_stats, "hough": hough, "top_contours": contour_info,
              "usage_notes": [
                "Role: verify fixes and identify causes. Not a defect finder, not a quality score.",
                "laplacian_var is NOT higher-is-better: it falls when banding/speckle/blowout defects are removed.",
                "micro_detail_ratio must be read together with the absolute multi-scale values.",
                "Global highlight ratios can miss a small fully-blown object; check grid cells and named regions.",
                "symmetry_error and lr_gradient_index are reference-only (moved in production, decided nothing).",
              ]}
    if regions is not None: report["regions"] = regions
    with open(f"{out}/report.json", "w") as f: json.dump(report, f, indent=2, ensure_ascii=False)
    print(json.dumps(report, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
