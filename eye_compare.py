#!/usr/bin/env python3
"""eye_compare.py — Before/After fix-verification table for eye.py reports.

Usage: eye_compare.py <before_report.json> <after_report.json>
Prints a Markdown table of neutral deltas. Deltas carry NO good/bad arrows:
in the greenhouse verification (2026-12-28) global laplacian_var fell when
real defects were removed, so direction alone proves nothing. A fix counts
as verified only when the specific region/metric it targeted moved.
"""
import sys, json

def load(p):
    with open(p) as f: return json.load(f)

def rows(b, a):
    out = []
    bs, as_ = b.get("laplacian_var_by_scale", {}), a.get("laplacian_var_by_scale", {})
    for k in ("1440", "720", "360"):
        if k in bs and k in as_:
            out.append((f"laplacian_var @{k}px (not a score)", bs[k], as_[k]))
    out.append(("micro_detail_ratio (read with absolutes)", b.get("micro_detail_ratio_1440_over_360"), a.get("micro_detail_ratio_1440_over_360")))
    bb, ab = b.get("brightness", {}), a.get("brightness", {})
    for k in ("p1", "p50", "p99", "highlight_ratio_ge250", "shadow_ratio_le10", "blown_white_ratio", "dark_ratio_le12"):
        if k in bb and k in ab: out.append((f"brightness.{k}", bb[k], ab[k]))
    bn, an = b.get("banding", {}), a.get("banding", {})
    for k in ("streak_energy", "dominant_period_px", "periodic_share"):
        if bn.get(k) is not None and an.get(k) is not None:
            out.append((f"banding.{k}", bn[k], an[k]))
    bl, al = b.get("lab_ab_mean", {}), a.get("lab_ab_mean", {})
    for k in ("a_mean_signed", "b_mean_signed"):
        if k in bl and k in al: out.append((f"lab_ab.{k}", bl[k], al[k]))
    out.append(("symmetry_error (reference only)", b.get("symmetry_error_mean_abs"), a.get("symmetry_error_mean_abs")))
    bd, ad = b.get("depth", {}), a.get("depth", {})
    out.append(("depth.reliable", bd.get("reliable"), ad.get("reliable")))
    # named regions side by side
    br, ar = b.get("regions", {}), a.get("regions", {})
    for name in sorted(set(br) & set(ar)):
        for k in ("lap_var", "p99_brightness", "highlight_ratio_ge250", "shadow_ratio_le10", "mean_brightness"):
            if k in br[name] and k in ar[name]:
                out.append((f"region[{name}].{k}", br[name][k], ar[name][k]))
        bb2, ab2 = br[name].get("banding", {}), ar[name].get("banding", {})
        for k in ("streak_energy", "periodic_share"):
            if bb2.get(k) is not None and ab2.get(k) is not None:
                out.append((f"region[{name}].banding.{k}", bb2[k], ab2[k]))
    return out

def main():
    b, a = load(sys.argv[1]), load(sys.argv[2])
    print(f"Before: {b.get('image')} (eye v{b.get('version')}, width {b.get('measured_at_width')})")
    print(f"After:  {a.get('image')} (eye v{a.get('version')}, width {a.get('measured_at_width')})")
    print()
    print("| metric | before | after | delta |")
    print("|---|---|---|---|")
    for name, bv, av in rows(b, a):
        if isinstance(bv, (int, float)) and isinstance(av, (int, float)) and not isinstance(bv, bool):
            d = av - bv
            pct = f" ({d / bv * 100:+.0f}%)" if bv else ""
            print(f"| {name} | {bv} | {av} | {d:+.4g}{pct} |")
        else:
            print(f"| {name} | {bv} | {av} | - |")
    print()
    print("Notes: deltas are neutral. laplacian_var falling can mean defects were")
    print("removed (banding/speckle/blowout). Verify each fix by the region/metric")
    print("it targeted, not by global sharpness.")

if __name__ == "__main__":
    main()
