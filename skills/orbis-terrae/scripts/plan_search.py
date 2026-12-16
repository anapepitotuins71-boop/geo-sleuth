#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow"]
# ///
"""Coarse-to-fine geographic search planner and executor over a `prior.py` probability distribution.

Given a geographic prior (`prior.json` + `prior.cells.npz`, or `--board board.json` to compute one first) and a resource
budget (`--max-tiles`, `--max-minutes`, `--max-gb`), schedules cells by optimal Koopman marginal efficiency:

    efficiency(i) = P(target in cell i) / expected_cost(cell i)

Hierarchical coarse-to-fine scaling (`--stages auto|2|3`, default `auto`):
  - Wide priors (`80% HPD > 40,000 km^2` -> 3-stage pyramid):
      Stage 0 (Macro z11, ~76 m/px): cheap landscape/biome CLIP check (~4-6 tiles per 0.25-deg cell), keeping top
        `--stage0-keep` (default 20%) cells.
      Stage 1 (Meso z14, ~9.5 m/px): road/corridor CLIP screening on Stage-0 survivors, keeping top `--keep-frac` (15%).
      Stage 2 (Fine z17, ~1.1 m/px): `sat_scan.py grid` (optional `--multi-scale`) only on surviving sub-windows.
  - Localized priors (`80% HPD <= 40,000 km^2` -> 2-stage pyramid):
      Stage 1 (Coarse z13, ~19 m/px) -> Stage 2 (Fine z17, ~1.1 m/px) on top `--keep-frac` (15%) sub-cells.
  - Optional Ground Stage (`--photo` + `--confirm-sv`): checks `gsv.py near` / `baidu_pano.py near` around top fine hits
      and ranks street-level views with `match.py rank`.

Stopping rule ("stops when the next step no longer pays off"):
  Halts as soon as ANY of these triggers:
  - Marginal lift drops below `--min-lift` times the uniform baseline rate (default 1.5x),
  - Marginal probability gain per 1,000 expected tiles drops below `--min-prob-per-1k-tiles` (default 0.0005 = 0.05%),
  - Cumulative probability reaches `--target-prob` (default 0.85), or
  - Any hard resource cap (`--max-tiles`, `--max-minutes`, `--max-gb`) would be exceeded.

Subcommands (default when omitted is `plan`):
  plan      compute optimal coarse-to-fine schedule, stopping step, cost curve and ready-to-run commands
  execute   run Stage 1 -> Stage 2 (`sat_scan.py`) [-> Stage 3 (`gsv.py`/`match.py`)] on the top planned cells
  evaluate  given `--truth lat,lon`, compute exact tiles-to-truth vs fine-only, country/continent and world baselines

Examples:
  plan_search.py plan --prior prior.json --max-tiles 12000 --max-minutes 10 --out plan.json
  plan_search.py execute --prior prior.json --max-cells 3 --query "aerial view of a rural road between olive groves and pines" --out-dir scan_run/
  plan_search.py evaluate --prior prior.json --truth 41.52,-0.65
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _net import PROXY_HELP  # noqa: E402
import geo  # noqa: E402
import prior as prior_mod  # noqa: E402

UV = os.environ.get("UV") or "uv"
RUN = [UV, "run"] if (os.environ.get("UV") or shutil.which("uv")) else [sys.executable]

TILE_KB = 18.5             # empirical average JPEG satellite tile size (~18.5 KB)
FETCH_SEC_PER_TILE = 0.012 # 16-worker parallel tile fetch wall time per uncached tile
CLIP_SEC_PER_VIEW = 0.018  # batched ViT-B/32 forward pass per 224x224 view (CPU/GPU conservative default)


# ---------------------------------------------------------------- Cost Model

def bbox_tile_and_cell_counts(bbox: list[float], zoom: int, cell_px: int = 320) -> tuple[int, int]:
    """Exact Web Mercator 256x256 tile count and `sat_scan.py grid` cell count for `[s, w, n, e]` at `zoom`."""
    s, w, n, e = bbox
    s = max(-85.0, min(85.0, s))
    n = max(-85.0, min(85.0, n))
    if n <= s:
        n = min(85.0, s + 0.01)
    x0, y0 = geo.ll2px(zoom, n, w)
    x1, y1 = geo.ll2px(zoom, s, e)
    if x1 < x0:
        x1 += 256.0 * (2 ** zoom)
    tx = max(1, int(x1 // 256) - int(x0 // 256) + 1)
    ty = max(1, int(y1 // 256) - int(y0 // 256) + 1)
    n_tiles = tx * ty

    lat_mid = 0.5 * (s + n)
    mpp = 156543.03392 * max(math.cos(math.radians(lat_mid)), 1e-4) / (2 ** zoom)
    step_m = cell_px * mpp * 0.9
    nr = max(1, math.ceil((n - s) * 110574.0 / step_m))
    nc = max(1, math.ceil((e - w) * 111320.0 * max(math.cos(math.radians(lat_mid)), 1e-4) / step_m))
    return n_tiles, nr * nc


def resolve_hierarchy(
    gd: prior_mod.GeopriorData,
    post: np.ndarray,
    stages: str,
    macro_zoom: int,
    coarse_zoom: int | None,
    fine_zoom: int,
    stage0_keep: float,
) -> tuple[int, int | None, int, float]:
    """Choose 2-stage vs 3-stage zoom pyramid based on posterior HPD-80 spread when `stages == 'auto'`."""
    if stages == "2":
        return 2, None, (coarse_zoom if coarse_zoom is not None else 13), 1.0
    if stages == "3":
        return 3, macro_zoom, (coarse_zoom if coarse_zoom is not None else 14), stage0_keep
    # Auto: compute 80% HPD area
    dens = np.where(gd.area_km2 > 0, post / gd.area_km2, -1.0)
    ord_d = np.argsort(-dens)
    csum = np.cumsum(post[ord_d])
    k80 = min(int(np.searchsorted(csum, 0.80)) + 1, len(ord_d))
    hpd80_km2 = float(np.sum(gd.area_km2[ord_d[:k80]]))
    if hpd80_km2 > 40000.0 and coarse_zoom is None:
        return 3, macro_zoom, 14, stage0_keep
    return 2, None, (coarse_zoom if coarse_zoom is not None else 13), 1.0


def cell_hierarchical_cost(
    lat: float,
    lon: float,
    grid_deg: float,
    land_frac: float,
    focus_frac: float,
    macro_zoom: int | None,
    stage0_keep: float,
    coarse_zoom: int,
    fine_zoom: int,
    keep_frac: float,
    cell_px: int = 320,
    multi_scale_fine: bool = True,
) -> dict:
    """Expected tiles, CLIP cells, megabytes and wall seconds for one 0.25-deg cell under 2- or 3-stage coarse->fine scan."""
    half = grid_deg / 2.0
    bb = [lat - half, lon - half, lat + half, lon + half]
    eff_land = max(0.05, min(1.0, land_frac))

    t_m_eff = 0
    n_m_eff = 0
    s0 = 1.0
    if macro_zoom is not None:
        t_m, n_m = bbox_tile_and_cell_counts(bb, macro_zoom, cell_px)
        t_m_eff = max(1, int(round(t_m * eff_land)))
        n_m_eff = max(1, int(round(n_m * eff_land)))
        s0 = max(0.05, min(1.0, stage0_keep))

    t_c, n_c = bbox_tile_and_cell_counts(bb, coarse_zoom, cell_px)
    t_f_full, n_f_full = bbox_tile_and_cell_counts(bb, fine_zoom, cell_px)

    t_c_full = max(1, int(round(t_c * eff_land)))
    n_c_full = max(1, int(round(n_c * eff_land)))
    t_c_exp = max(1, int(round(t_c_full * s0)))
    n_c_exp = max(1, int(round(n_c_full * s0)))

    surv_fine = max(1.0 / max(n_c_full, 1), min(1.0, keep_frac * focus_frac))
    t_f_if_promoted = max(2, int(round(t_f_full * eff_land * surv_fine)))
    t_f_exp = max(1, int(round(t_f_full * eff_land * s0 * surv_fine)))
    n_f_exp = max(1, int(round(n_f_full * eff_land * s0 * surv_fine)))

    tot_tiles = t_m_eff + t_c_exp + t_f_exp
    promoted_true_tiles = t_m_eff + t_c_full + t_f_if_promoted
    fine_only_tiles = max(1, int(round(t_f_full * eff_land)))
    mb = tot_tiles * TILE_KB / 1024.0
    views = n_m_eff + n_c_exp + n_f_exp * (5 if multi_scale_fine else 1)
    sec = tot_tiles * FETCH_SEC_PER_TILE + views * CLIP_SEC_PER_VIEW
    return {
        "bbox": [round(v, 4) for v in bb],
        "macro_tiles": t_m_eff,
        "coarse_tiles_expected": t_c_exp,
        "coarse_cells_full": n_c_full,
        "fine_tiles_expected": t_f_exp,
        "fine_cells_expected": n_f_exp,
        "promoted_true_cell_tiles": promoted_true_tiles,
        "fine_only_tiles": fine_only_tiles,
        "expected_tiles": tot_tiles,
        "expected_mb": round(mb, 4),
        "expected_sec": round(sec, 3),
    }


# ---------------------------------------------------------------- Loading Posterior

def load_posterior_arrays(prior_path: Path | None, board_path: Path | None) -> tuple[prior_mod.GeopriorData, dict, np.ndarray, np.ndarray]:
    """Return (GeopriorData, prior_json_dict, full_posterior_N, full_prior_N)."""
    eng = prior_mod.PriorEngine()
    gd = eng.gd
    N = len(gd.row)
    if prior_path is not None:
        pj = json.loads(prior_path.read_text(encoding="utf-8"))
        npz_rel = pj.get("cells_npz")
        npz_p = (prior_path.parent / npz_rel) if npz_rel else prior_path.with_suffix(".cells.npz")
        post = np.zeros(N, dtype=np.float64)
        p0 = gd.area_km2 / float(np.sum(gd.area_km2))
        if npz_p.is_file():
            z = np.load(npz_p)
            idx = z["cell_index"].astype(np.int32)
            post[idx] = z["prob"].astype(np.float64)
            if "prior" in z:
                p0_s = np.zeros(N, dtype=np.float64)
                p0_s[idx] = z["prior"].astype(np.float64)
                if float(np.sum(p0_s)) > 0:
                    p0 = p0_s / float(np.sum(p0_s))
        else:
            # Reconstruct from top_cells if .cells.npz was omitted
            for c in pj.get("top_cells") or []:
                post[int(c["cell_index"])] = float(c["prob"])
        s = float(np.sum(post))
        if s > 0:
            post /= s
        return gd, pj, post, p0

    if board_path is not None:
        terms, _ = eng.clues_from_board(board_path)
        ev = eng.evaluate(terms)
        regs = eng.summarize_regions(ev, group_by="admin1", top_n=15)
        pj = {
            "grid_deg": gd.grid_deg,
            "primary_level": "admin1",
            "top_regions": [{k: v for k, v in r.items() if not k.startswith("_")} for r in regs],
            "credible_sets": ev["credible_sets"],
        }
        return gd, pj, ev["posterior"], ev["prior"]

    sys.exit("Pass --prior prior.json or --board board.json")


# ---------------------------------------------------------------- Planner Core

def build_search_plan(
    gd: prior_mod.GeopriorData,
    post: np.ndarray,
    p0: np.ndarray,
    *,
    stages: str = "auto",
    macro_zoom: int = 11,
    stage0_keep: float = 0.20,
    coarse_zoom: int | None = None,
    fine_zoom: int = 17,
    keep_frac: float = 0.15,
    focus: str = "full",
    max_tiles: int = 15000,
    max_minutes: float = 15.0,
    max_gb: float = 0.5,
    target_prob: float = 0.85,
    min_lift: float = 1.5,
    min_prob_per_1k_tiles: float = 0.0005,
    cell_px: int = 320,
    multi_scale_fine: bool = True,
) -> dict:
    """Rank all active cells by probability/cost efficiency and apply optimal budget & marginal-payoff stopping."""
    active_idx = np.nonzero(post > 1e-12)[0]
    if len(active_idx) == 0:
        return {"selected_cells": [], "stop_reason": "empty_posterior", "summary": {}}

    n_stages, eff_macro_z, eff_coarse_z, s0_keep = resolve_hierarchy(
        gd, post, stages, macro_zoom, coarse_zoom, fine_zoom, stage0_keep
    )

    lats = gd.lat[active_idx].astype(np.float64)
    lons = gd.lon[active_idx].astype(np.float64)
    probs = post[active_idx]
    lfrac = np.maximum(0.05, gd.land_frac[active_idx].astype(np.float64))

    if focus == "urban":
        ffrac = np.clip(0.15 + 2.5 * gd.lc["lc_urban"][active_idx] + 0.35 * gd.pop_log[active_idx], 0.15, 1.0)
    elif focus == "road":
        ffrac = np.clip(0.20 + np.log1p(gd.road_max[active_idx]) / 9.0, 0.20, 1.0)
    else:
        ffrac = np.ones(len(active_idx), dtype=np.float64)

    # Vectorized cost approximation for fast global sorting across ~300k cells, then exact tile math on top candidates
    cos_lat = np.maximum(np.cos(np.radians(lats)), 0.05)
    if eff_macro_z is not None:
        span_ew_m = (gd.grid_deg / 360.0) * (2 ** eff_macro_z)
        tm_vec = np.maximum(1.0, np.ceil(span_ew_m + 1.0) * np.ceil(span_ew_m / cos_lat + 1.0) * lfrac)
    else:
        tm_vec = np.zeros(len(active_idx), dtype=np.float64)

    span_ew_c = (gd.grid_deg / 360.0) * (2 ** eff_coarse_z)
    span_ns_c = span_ew_c / cos_lat
    tc_full_vec = np.maximum(1.0, np.ceil(span_ew_c + 1.0) * np.ceil(span_ns_c + 1.0) * lfrac)
    tc_vec = np.maximum(1.0, tc_full_vec * s0_keep)

    span_ew_f = (gd.grid_deg / 360.0) * (2 ** fine_zoom)
    span_ns_f = span_ew_f / cos_lat
    tf_full_vec = np.maximum(1.0, (span_ew_f + 1.0) * (span_ns_f + 1.0) * lfrac)
    surv_vec = np.clip(keep_frac * ffrac, 0.03, 1.0)
    tf_if_prom_vec = np.maximum(2.0, tf_full_vec * surv_vec)
    tf_exp_vec = np.maximum(1.0, tf_full_vec * s0_keep * surv_vec)

    exp_tiles_vec = tm_vec + tc_vec + tf_exp_vec
    true_cell_tiles_vec = tm_vec + tc_full_vec + tf_if_prom_vec
    eff_vec = probs / exp_tiles_vec

    # Uniform baseline rate across the entire terrestrial scope (all cells with p0 > 0)
    scope_idx = np.nonzero(p0 > 0)[0]
    s_cos = np.maximum(np.cos(np.radians(gd.lat[scope_idx].astype(np.float64))), 0.05)
    s_lf = np.maximum(0.05, gd.land_frac[scope_idx].astype(np.float64))
    if eff_macro_z is not None:
        span_ew_m = (gd.grid_deg / 360.0) * (2 ** eff_macro_z)
        s_tm = np.maximum(1.0, np.ceil(span_ew_m + 1.0) * np.ceil(span_ew_m / s_cos + 1.0) * s_lf)
    else:
        s_tm = np.zeros(len(scope_idx), dtype=np.float64)
    s_tc = np.maximum(1.0, np.ceil(span_ew_c + 1.0) * np.ceil(span_ew_c / s_cos + 1.0) * s_lf * s0_keep)
    s_tf = np.maximum(1.0, (span_ew_f + 1.0) * (span_ew_f / s_cos + 1.0) * s_lf)
    total_unif_tiles = float(np.sum(s_tm + s_tc + np.maximum(1.0, s_tf * s0_keep * keep_frac)))
    unif_prob_per_tile = 1.0 / max(total_unif_tiles, 1.0)

    order = np.argsort(-eff_vec)
    sorted_global_idx = active_idx[order]

    max_sec = max_minutes * 60.0
    max_mb = max_gb * 1024.0

    selected = []
    cum_prob = 0.0
    cum_tiles = 0
    cum_fine_only_tiles = 0
    cum_mb = 0.0
    cum_sec = 0.0
    stop_reason = "exhausted_all_cells"
    next_rejected = None

    for step_num, idx in enumerate(sorted_global_idx.tolist(), start=1):
        p_i = float(post[idx])
        lf_i = float(gd.land_frac[idx])
        ff_i = float(ffrac[order[step_num - 1]])
        c_info = cell_hierarchical_cost(
            float(gd.lat[idx]), float(gd.lon[idx]), gd.grid_deg, lf_i, ff_i,
            eff_macro_z, s0_keep, eff_coarse_z, fine_zoom, keep_frac, cell_px, multi_scale_fine,
        )
        t_i = c_info["expected_tiles"]
        mb_i = c_info["expected_mb"]
        sec_i = c_info["expected_sec"]

        prob_per_tile = p_i / max(t_i, 1)
        prob_per_1k = prob_per_tile * 1000.0
        lift_vs_unif = prob_per_tile / unif_prob_per_tile

        # Stopping checks:
        if cum_prob >= target_prob:
            stop_reason = f"target_probability_reached ({cum_prob:.1%} >= {target_prob:.0%})"
            next_rejected = {"cell_index": idx, "prob": round(p_i, 6), "expected_tiles": t_i, "prob_per_1k_tiles": round(prob_per_1k, 5), "lift": round(lift_vs_unif, 2)}
            break
        if selected and lift_vs_unif < min_lift:
            stop_reason = f"marginal_lift_below_threshold ({lift_vs_unif:.2f}x < {min_lift:g}x uniform rate)"
            next_rejected = {"cell_index": idx, "prob": round(p_i, 6), "expected_tiles": t_i, "prob_per_1k_tiles": round(prob_per_1k, 5), "lift": round(lift_vs_unif, 2)}
            break
        if selected and prob_per_1k < min_prob_per_1k_tiles:
            stop_reason = f"marginal_gain_below_payoff ({prob_per_1k:.5f} < {min_prob_per_1k_tiles:g} prob / 1k tiles)"
            next_rejected = {"cell_index": idx, "prob": round(p_i, 6), "expected_tiles": t_i, "prob_per_1k_tiles": round(prob_per_1k, 5), "lift": round(lift_vs_unif, 2)}
            break
        if cum_tiles + t_i > max_tiles:
            stop_reason = f"budget_exhausted:tiles ({cum_tiles} + {t_i} > {max_tiles})"
            next_rejected = {"cell_index": idx, "prob": round(p_i, 6), "expected_tiles": t_i, "prob_per_1k_tiles": round(prob_per_1k, 5), "lift": round(lift_vs_unif, 2)}
            break
        if cum_sec + sec_i > max_sec:
            stop_reason = f"budget_exhausted:minutes ({(cum_sec + sec_i)/60:.2f} > {max_minutes:g} min)"
            next_rejected = {"cell_index": idx, "prob": round(p_i, 6), "expected_tiles": t_i, "prob_per_1k_tiles": round(prob_per_1k, 5), "lift": round(lift_vs_unif, 2)}
            break
        if cum_mb + mb_i > max_mb:
            stop_reason = f"budget_exhausted:gb ({(cum_mb + mb_i)/1024:.3f} > {max_gb:g} GB)"
            next_rejected = {"cell_index": idx, "prob": round(p_i, 6), "expected_tiles": t_i, "prob_per_1k_tiles": round(prob_per_1k, 5), "lift": round(lift_vs_unif, 2)}
            break

        cum_prob += p_i
        cum_tiles += t_i
        cum_fine_only_tiles += c_info["fine_only_tiles"]
        cum_mb += mb_i
        cum_sec += sec_i

        cc = gd.meta["countries"][int(gd.country_id[idx])]
        a1 = gd.meta["admin1"][int(gd.admin1_id[idx])]["name"]
        selected.append({
            "step": len(selected) + 1,
            "cell_index": int(idx),
            "row": int(gd.row[idx]),
            "col": int(gd.col[idx]),
            "lat": round(float(gd.lat[idx]), 4),
            "lon": round(float(gd.lon[idx]), 4),
            "country": cc,
            "admin1": a1,
            "prob": round(p_i, 6),
            "cum_prob": round(cum_prob, 5),
            "prob_per_1k_tiles": round(prob_per_1k, 4),
            "marginal_lift": round(lift_vs_unif, 2),
            "cum_tiles": cum_tiles,
            "cum_minutes": round(cum_sec / 60.0, 3),
            "cum_mb": round(cum_mb, 2),
            **c_info,
        })

    # Expected full-distribution search cost E[tiles to find target] across ALL active cells in efficiency order:
    # Preceding false cells spend `exp_tiles_vec`; the true cell itself spends `true_cell_tiles_vec` (full promotion!).
    false_prefix = np.concatenate(([0.0], np.cumsum(exp_tiles_vec[order])[:-1]))
    tot_at_true_vec = false_prefix + true_cell_tiles_vec[order]
    cum_tf_all = np.cumsum(tf_full_vec[order])
    p_sorted = probs[order]
    exp_tiles_to_truth_hier = float(np.sum(p_sorted * tot_at_true_vec))
    exp_tiles_to_truth_fine_only = float(np.sum(p_sorted * cum_tf_all))
    # Uniform scan without prior (expected tiles = 0.5 * total fine tiles across scope)
    total_scope_fine_tiles = float(np.sum(s_tf))
    unif_expected_fine_tiles = 0.5 * total_scope_fine_tiles

    # Sample probability-vs-cost curve checkpoints
    curve = []
    for frac in (0.10, 0.25, 0.50, 0.75, 1.00):
        cap_t = frac * max(cum_tiles, 1)
        hit = next((r for r in reversed(selected) if r["cum_tiles"] <= cap_t + 1e-6), None)
        if hit:
            curve.append({
                "budget_share": frac,
                "tiles": hit["cum_tiles"],
                "minutes": hit["cum_minutes"],
                "cum_prob": hit["cum_prob"],
            })

    summary = {
        "stages": n_stages,
        "macro_zoom": eff_macro_z,
        "stage0_keep": s0_keep if eff_macro_z is not None else None,
        "coarse_zoom": eff_coarse_z,
        "fine_zoom": fine_zoom,
        "keep_frac": keep_frac,
        "focus": focus,
        "budget": {"max_tiles": max_tiles, "max_minutes": max_minutes, "max_gb": max_gb, "target_prob": target_prob},
        "planned_cells": len(selected),
        "expected_prob_covered": round(cum_prob, 5),
        "expected_tiles": cum_tiles,
        "equivalent_fine_only_tiles": cum_fine_only_tiles,
        "hierarchical_tile_savings_factor": round(cum_fine_only_tiles / max(cum_tiles, 1), 2),
        "two_stage_tile_savings_factor": round(cum_fine_only_tiles / max(cum_tiles, 1), 2),
        "expected_minutes": round(cum_sec / 60.0, 2),
        "expected_gb": round(cum_mb / 1024.0, 4),
        "expected_tiles_to_truth_planned": round(exp_tiles_to_truth_hier, 1),
        "expected_tiles_to_truth_prior_fine_only": round(exp_tiles_to_truth_fine_only, 1),
        "expected_tiles_to_truth_uniform_fine": round(unif_expected_fine_tiles, 1),
        "search_speedup_vs_uniform": round(unif_expected_fine_tiles / max(exp_tiles_to_truth_hier, 1.0), 2),
        "stop_reason": stop_reason,
        "next_unscanned_step": next_rejected,
        "coverage_cost_curve": curve,
    }
    return {
        "summary": summary,
        "selected_cells": selected,
        "_full_order_cell_indices": sorted_global_idx,
        "_full_order_expected_false_tiles": exp_tiles_vec[order],
        "_full_order_true_cell_tiles": true_cell_tiles_vec[order],
        "_full_order_fine_tiles": tf_full_vec[order],
    }


# ---------------------------------------------------------------- CLI Commands

def cmd_plan(args) -> dict:
    gd, pj, post, p0 = load_posterior_arrays(Path(args.prior) if args.prior else None, Path(args.board) if args.board else None)
    plan = build_search_plan(
        gd, post, p0,
        stages=args.stages,
        macro_zoom=args.macro_zoom,
        stage0_keep=args.stage0_keep,
        coarse_zoom=args.coarse_zoom,
        fine_zoom=args.fine_zoom,
        keep_frac=args.keep_frac,
        focus=args.focus,
        max_tiles=args.max_tiles,
        max_minutes=args.max_minutes,
        max_gb=args.max_gb,
        target_prob=args.target_prob,
        min_lift=args.min_lift,
        min_prob_per_1k_tiles=args.min_prob_per_1k_tiles,
        cell_px=args.cell,
        multi_scale_fine=not args.no_multi_scale,
    )
    s = plan["summary"]
    cells = plan["selected_cells"]
    cz = s["coarse_zoom"]

    # Build ready-to-run coarse -> fine command templates for the top 3 cells
    q_flag = f'--preset {args.preset}' if args.preset else f'--query "{args.query or "<aerial description of target>"}"'
    sample_cmds = []
    for c in cells[:3]:
        bb_s = ",".join(map(str, c["bbox"]))
        entry = {
            "step": c["step"],
            "cell": f"{c['country']}/{c['admin1']} ({c['lat']},{c['lon']})",
        }
        if s["macro_zoom"] is not None:
            entry["stage0_macro"] = f"uv run {HERE / 'sat_scan.py'} grid --bbox {bb_s} --zoom {s['macro_zoom']} --cell {args.cell} {q_flag} --top 3 --out stage0_s{c['step']:02d}.json"
        entry["stage1_coarse"] = f"uv run {HERE / 'sat_scan.py'} grid --bbox {bb_s} --zoom {cz} --cell {args.cell} {q_flag} --top {max(3, math.ceil(c['coarse_cells_full'] * args.keep_frac))} --out stage1_s{c['step']:02d}.json"
        entry["stage2_fine_note"] = f"Run `sat_scan.py grid --zoom {args.fine_zoom} --multi-scale` only on the top {max(1, math.ceil(c['coarse_cells_full'] * args.keep_frac))} sub-cells of stage1_s{c['step']:02d}.json (or use `plan_search.py execute`)"
        sample_cmds.append(entry)

    payload = {
        "summary": s,
        "commands_preview": sample_cmds,
        "selected_cells": cells,
    }
    if args.out:
        op = Path(args.out)
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=1))
        return payload

    if s["macro_zoom"] is not None:
        pyr = f"3-stage z{s['macro_zoom']} -> top {s['stage0_keep']:.0%} -> z{cz} -> top {s['keep_frac']:.0%} -> z{s['fine_zoom']}"
    else:
        pyr = f"2-stage z{cz} -> top {s['keep_frac']:.0%} -> z{s['fine_zoom']}"
    print(f"Coarse-to-Fine Search Plan ({pyr}, focus={s['focus']})")
    print(f"  Planned steps:        {s['planned_cells']} cells (0.25-deg)")
    print(f"  Expected coverage:    {s['expected_prob_covered']:.1%} of total posterior probability")
    print(f"  Expected cost:        {s['expected_tiles']:,} tiles ({s['expected_minutes']:.2f} min, {s['expected_gb']:.3f} GB)")
    print(f"  Pyramid tile savings: {s['hierarchical_tile_savings_factor']}× fewer tiles than z{s['fine_zoom']}-only ({s['equivalent_fine_only_tiles']:,} tiles)")
    print(f"  Expected search gain: {s['search_speedup_vs_uniform']}× faster to truth than uniform scan ({s['expected_tiles_to_truth_planned']:,.0f} vs {s['expected_tiles_to_truth_uniform_fine']:,.0f} tiles)")
    print(f"  Stopping condition:   {s['stop_reason']}")
    if s["next_unscanned_step"]:
        nx = s["next_unscanned_step"]
        print(f"  Next unscanned cell:  prob {nx['prob']:.4%}, {nx['expected_tiles']} tiles ({nx['prob_per_1k_tiles']:.4f} prob/1k tiles, {nx['lift']}× uniform)")

    if cells:
        print(f"\nScan schedule (top {min(len(cells), args.top)} of {len(cells)} planned cells):")
        print(f"  {'step':>4}  {'location':<26} {'lat,lon':<15} {'prob':>7} {'cum_p':>7} {'tiles':>7} {'p/1k_t':>8} {'lift':>7}")
        for c in cells[: args.top]:
            loc = f"{c['country']} {c['admin1']}"[:26]
            ll = f"{c['lat']:.2f},{c['lon']:.2f}"
            print(f"  {c['step']:>4}  {loc:<26} {ll:<15} {c['prob']:>6.2%} {c['cum_prob']:>6.1%} {c['expected_tiles']:>7} {c['prob_per_1k_tiles']:>8.4f} {c['marginal_lift']:>6.1f}×")

    if args.out:
        print(f"\n-> {args.out}")
    return payload


def _sub_bbox(lat: float, lon: float, zoom: int, size_px: int) -> list[float]:
    mpp = 156543.03392 * max(math.cos(math.radians(lat)), 1e-4) / (2 ** zoom)
    half_m = 0.55 * size_px * mpp
    dy = half_m / 110574.0
    dx = half_m / (111320.0 * max(math.cos(math.radians(lat)), 1e-4))
    return [round(lat - dy, 5), round(lon - dx, 5), round(lat + dy, 5), round(lon + dx, 5)]


def cmd_execute(args) -> dict:
    """Execute Stage 0 (optional macro z11) -> Stage 1 (coarse z13/z14 CLIP via sat_scan.py) -> Stage 2 (fine z17 CLIP on top survivors) -> optional Stage 3 (GSV/Baidu + match.py)."""
    if not args.preset and not args.query:
        sys.exit("execute requires --preset or --query for sat_scan.py CLIP scoring")
    gd, _pj, post, p0 = load_posterior_arrays(Path(args.prior) if args.prior else None, Path(args.board) if args.board else None)
    plan = build_search_plan(
        gd, post, p0,
        stages=args.stages,
        macro_zoom=args.macro_zoom,
        stage0_keep=args.stage0_keep,
        coarse_zoom=args.coarse_zoom,
        fine_zoom=args.fine_zoom,
        keep_frac=args.keep_frac,
        focus=args.focus,
        max_tiles=args.max_tiles,
        max_minutes=args.max_minutes,
        max_gb=args.max_gb,
        target_prob=args.target_prob,
        min_lift=args.min_lift,
        min_prob_per_1k_tiles=args.min_prob_per_1k_tiles,
        cell_px=args.cell,
        multi_scale_fine=not args.no_multi_scale,
    )
    s = plan["summary"]
    mz = s["macro_zoom"]
    cz = s["coarse_zoom"]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = Path(args.cache)

    cells_to_run = plan["selected_cells"][: args.max_cells]
    q_args = (["--preset", args.preset] if args.preset else [])
    for q in args.query or []:
        q_args += ["--query", q]
    for ng in args.neg or []:
        q_args += ["--neg", ng]
    if args.proxy:
        q_args += ["--proxy", args.proxy]

    # Optional Stage 0 macro screening across all `cells_to_run` when in 3-stage mode
    stage0_promoted = cells_to_run
    if mz is not None and len(cells_to_run) > 2:
        scored_s0 = []
        for c in cells_to_run:
            st = c["step"]
            bb_s = ",".join(map(str, c["bbox"]))
            s0_out = out_dir / f"stage0_step{st:02d}.json"
            cmd0 = [
                *RUN, str(HERE / "sat_scan.py"), "grid",
                "--bbox", bb_s, "--zoom", str(mz), "--cell", str(args.cell),
                "--source", args.source, "--cache", str(cache_dir),
                "--top", "3", "--out", str(s0_out), *q_args,
            ]
            print(f"[Stage 0 z{mz}] step {st}/{len(cells_to_run)}: {c['country']}/{c['admin1']} bbox={bb_s} (prior {c['prob']:.2%})...", flush=True)
            r0 = subprocess.run(cmd0, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r0.returncode != 0 or not s0_out.exists():
                continue
            rows0 = [r for r in json.loads(s0_out.read_text(encoding="utf-8")) if not r.get("blank")]
            best0 = max((r.get("score", 0.0) for r in rows0), default=0.0)
            scored_s0.append((c["prob"] * (0.2 + best0), c))
        scored_s0.sort(key=lambda t: -t[0])
        n_prom0 = max(1, math.ceil(len(scored_s0) * args.stage0_keep))
        stage0_promoted = [c for _sc, c in scored_s0[:n_prom0]]

    stage1_survivors = []
    for c in stage0_promoted:
        st = c["step"]
        bb_s = ",".join(map(str, c["bbox"]))
        s1_out = out_dir / f"stage1_step{st:02d}.json"
        n_keep = max(1, math.ceil(c["coarse_cells_full"] * args.keep_frac))
        cmd1 = [
            *RUN, str(HERE / "sat_scan.py"), "grid",
            "--bbox", bb_s,
            "--zoom", str(cz),
            "--cell", str(args.cell),
            "--source", args.source,
            "--cache", str(cache_dir),
            "--top", str(n_keep),
            "--out", str(s1_out),
            *q_args,
        ]
        print(f"[Stage 1 z{cz}] step {st}: {c['country']}/{c['admin1']} bbox={bb_s} (prior {c['prob']:.2%})...", flush=True)
        r1 = subprocess.run(cmd1, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r1.returncode != 0 or not s1_out.exists():
            print(f"  Stage 1 failed on step {st}: {(r1.stderr or r1.stdout).strip()[-240:]}", file=sys.stderr)
            continue
        rows1 = [r for r in json.loads(s1_out.read_text(encoding="utf-8")) if not r.get("blank") and r.get("score", 0) >= args.min_coarse_score]
        for r in rows1[:n_keep]:
            stage1_survivors.append({
                "parent_step": st,
                "country": c["country"],
                "admin1": c["admin1"],
                "prior_prob": c["prob"],
                "coarse_score": r["score"],
                "combined_priority": round(c["prob"] * (0.2 + r["score"]), 8),
                "lat": r["lat"],
                "lon": r["lon"],
                "fine_bbox": _sub_bbox(r["lat"], r["lon"], cz, args.cell),
            })

    stage1_survivors.sort(key=lambda x: -x["combined_priority"])
    stage1_survivors = stage1_survivors[: args.max_fine_windows]

    fine_hits = []
    for k, sv in enumerate(stage1_survivors, start=1):
        bb_f = ",".join(map(str, sv["fine_bbox"]))
        s2_out = out_dir / f"stage2_win{k:02d}.json"
        s2_sheet = out_dir / f"stage2_win{k:02d}.jpg"
        cmd2 = [
            *RUN, str(HERE / "sat_scan.py"), "grid",
            "--bbox", bb_f,
            "--zoom", str(args.fine_zoom),
            "--cell", str(args.cell),
            "--source", args.source,
            "--cache", str(cache_dir),
            "--top", str(args.fine_top),
            "--out", str(s2_out),
            "--sheet", str(s2_sheet),
            *([] if args.no_multi_scale else ["--multi-scale"]),
            *q_args,
        ]
        print(f"[Stage 2 z{args.fine_zoom}] window {k}/{len(stage1_survivors)}: {sv['country']}/{sv['admin1']} bbox={bb_f} (coarse CLIP {sv['coarse_score']:.3f})...", flush=True)
        r2 = subprocess.run(cmd2, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r2.returncode != 0 or not s2_out.exists():
            print(f"  Stage 2 failed on window {k}: {(r2.stderr or r2.stdout).strip()[-240:]}", file=sys.stderr)
            continue
        rows2 = [r for r in json.loads(s2_out.read_text(encoding="utf-8")) if not r.get("blank")]
        for r in rows2[: args.fine_top]:
            fine_hits.append({
                "window": k,
                "country": sv["country"],
                "admin1": sv["admin1"],
                "lat": r["lat"],
                "lon": r["lon"],
                "fine_score": r["score"],
                "coarse_score": sv["coarse_score"],
                "prior_prob": sv["prior_prob"],
                "sheet": str(s2_sheet),
            })

    fine_hits.sort(key=lambda x: -x["fine_score"])

    # Optional Stage 3: ground-level panorama check + match.py ranking on top fine hits
    sv_matches = []
    if args.photo and args.confirm_sv and fine_hits:
        panos_dir = out_dir / "stage3_panos"
        panos_dir.mkdir(exist_ok=True)
        seen_pids: set[str] = set()
        for idx_h, h in enumerate(fine_hits[: args.sv_top_points], start=1):
            script_sv = "baidu_pano.py" if h["country"] == "CN" else "gsv.py"
            near_cmd = [*RUN, str(HERE / script_sv), "near", f"{h['lat']},{h['lon']}", "--radius", "180"]
            if args.proxy:
                near_cmd += ["--proxy", args.proxy]
            rn = subprocess.run(near_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if rn.returncode != 0 or not rn.stdout.strip().startswith("{"):
                continue
            pano = json.loads(rn.stdout)
            pid = pano.get("id") or pano.get("panoid")
            if not pid or pid in seen_pids:
                continue
            seen_pids.add(pid)
            for hd in (0, 90, 180, 270):
                img_p = panos_dir / f"p{idx_h:02d}_{pid}_{hd}.jpg"
                rcmd = [*RUN, str(HERE / script_sv), "render", pid, "--heading", str(hd), "--out", str(img_p)]
                if args.proxy:
                    rcmd += ["--proxy", args.proxy]
                subprocess.run(rcmd, capture_output=True)
        if any(panos_dir.glob("*.jpg")):
            m_out = out_dir / "stage3_match.json"
            m_sheet = out_dir / "stage3_match.jpg"
            mcmd = [
                *RUN, str(HERE / "match.py"), "rank",
                "--query", str(args.photo),
                "--images", str(panos_dir),
                "--refine", "sift",
                "--top", "10",
                "--out", str(m_out),
                "--sheet", str(m_sheet),
            ]
            if args.proxy:
                mcmd += ["--proxy", args.proxy]
            rm = subprocess.run(mcmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if rm.returncode == 0 and m_out.exists():
                sv_matches = json.loads(m_out.read_text(encoding="utf-8"))[:10]

    result = {
        "plan_summary": plan["summary"],
        "cells_scanned_stage1": len(cells_to_run),
        "windows_scanned_stage2": len(stage1_survivors),
        "top_fine_hits": fine_hits[:30],
        "stage3_streetview_matches": sv_matches,
    }
    res_path = out_dir / "search_execution.json"
    res_path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Done: {len(cells_to_run)} Stage-1 cells -> {len(stage1_survivors)} Stage-2 windows -> {len(fine_hits)} ranked hits (-> {res_path})")
    return result


def cmd_evaluate(args) -> dict:
    """Measure exact tile cost to reach ground truth (lat, lon) under the planner vs fine-only, country, continent and global baselines."""
    gd, _pj, post, p0 = load_posterior_arrays(Path(args.prior) if args.prior else None, Path(args.board) if args.board else None)
    t_lat, t_lon = (float(x) for x in args.truth.replace(" ", "").split(","))
    tr = min(gd.n_rows - 1, max(0, int((90.0 - t_lat) / gd.grid_deg)))
    tc = min(gd.n_cols - 1, max(0, int((t_lon + 180.0) / gd.grid_deg)))

    hits = np.nonzero((gd.row == tr) & (gd.col == tc))[0]
    if len(hits) == 0:
        # Snap to nearest active terrestrial cell (e.g. coastal pier 200 m offshore)
        dists = (gd.lat - t_lat) ** 2 + ((gd.lon - t_lon) * math.cos(math.radians(t_lat))) ** 2
        true_idx = int(np.argmin(dists))
    else:
        true_idx = int(hits[0])

    # Run unconstrained ordering (infinite budget) to measure exact rank & tiles-to-truth across the entire planet
    plan_all = build_search_plan(
        gd, post, p0,
        stages=args.stages,
        macro_zoom=args.macro_zoom,
        stage0_keep=args.stage0_keep,
        coarse_zoom=args.coarse_zoom,
        fine_zoom=args.fine_zoom,
        keep_frac=args.keep_frac,
        focus=args.focus,
        max_tiles=10**12,
        max_minutes=10**9,
        max_gb=10**6,
        target_prob=1.01,
        min_lift=0.0,
        min_prob_per_1k_tiles=0.0,
    )
    ord_cells = plan_all["_full_order_cell_indices"]
    t_false_vec = plan_all["_full_order_expected_false_tiles"]
    t_true_vec = plan_all["_full_order_true_cell_tiles"]
    tf_vec = plan_all["_full_order_fine_tiles"]

    pos_arr = np.nonzero(ord_cells == true_idx)[0]
    if len(pos_arr) == 0:
        sys.exit("Ground-truth cell has zero probability under scope mask")
    pos = int(pos_arr[0])

    # Tiles spent up to and including the ground-truth cell:
    # All preceding cells k < pos spend expected false-cell tiles; the true cell `pos` spends full promoted tiles!
    tiles_planned_to_truth = float(np.sum(t_false_vec[:pos])) + float(t_true_vec[pos])
    tiles_prior_fine_to_truth = float(np.sum(tf_vec[: pos + 1]))

    # Area fraction & cumulative probability rank at truth (density-ordered HPD percentile!)
    dens = np.where(gd.area_km2 > 0, post / gd.area_km2, -1.0)
    dens_order = np.argsort(-dens)
    d_pos = int(np.nonzero(dens_order == true_idx)[0][0])
    world_area = float(np.sum(gd.area_km2))
    area_to_truth = float(np.sum(gd.area_km2[dens_order[: d_pos + 1]]))
    prob_to_truth = float(np.sum(post[dens_order[: d_pos + 1]]))
    world_area_frac = area_to_truth / world_area

    # Baselines: expected tiles under uniform random scan (0.5 * total tiles of that baseline scope!)
    s_sum = plan_all["summary"]
    eff_mz = s_sum["macro_zoom"]
    eff_cz = s_sum["coarse_zoom"]
    s0_k = s_sum["stage0_keep"] if eff_mz is not None else 1.0
    cos_all = np.maximum(np.cos(np.radians(gd.lat.astype(np.float64))), 0.05)
    lfrac_all = np.maximum(0.05, gd.land_frac.astype(np.float64))
    span_ew_f = (gd.grid_deg / 360.0) * (2 ** args.fine_zoom)
    tf_all = np.maximum(1.0, (span_ew_f + 1.0) * (span_ew_f / cos_all + 1.0) * lfrac_all)
    if eff_mz is not None:
        span_ew_m = (gd.grid_deg / 360.0) * (2 ** eff_mz)
        tm_all = np.maximum(1.0, np.ceil(span_ew_m + 1.0) * np.ceil(span_ew_m / cos_all + 1.0) * lfrac_all)
    else:
        tm_all = np.zeros(len(gd.row), dtype=np.float64)
    span_ew_c = (gd.grid_deg / 360.0) * (2 ** eff_cz)
    tc_all = np.maximum(1.0, np.ceil(span_ew_c + 1.0) * np.ceil(span_ew_c / cos_all + 1.0) * lfrac_all * s0_k)
    thier_all = tm_all + tc_all + np.maximum(1.0, tf_all * s0_k * args.keep_frac)

    true_cid = int(gd.country_id[true_idx])
    true_cc = gd.meta["countries"][true_cid]
    cc_mask = gd.country_id == true_cid
    cont_codes = next((codes for name, codes in prior_mod.CONTINENT_COUNTRIES.items()
                       if name != "americas" and true_cc in codes), set())
    cont_cids = [i for i, c in enumerate(gd.meta["countries"]) if c in cont_codes]
    cont_mask = np.isin(gd.country_id, cont_cids) if cont_cids else np.ones(len(gd.row), dtype=bool)

    country_area_frac_world = float(np.sum(gd.area_km2[cc_mask])) / world_area if np.any(cc_mask) else 1.0
    cont_area_frac_world = float(np.sum(gd.area_km2[cont_mask])) / world_area
    area_frac_within_continent = area_to_truth / max(float(np.sum(gd.area_km2[cont_mask])), 1.0)

    unif_world_fine = 0.5 * float(np.sum(tf_all))
    unif_world_hier = 0.5 * float(np.sum(thier_all))
    unif_cont_fine = 0.5 * float(np.sum(tf_all[cont_mask]))
    unif_cont_hier = 0.5 * float(np.sum(thier_all[cont_mask]))
    unif_country_fine = 0.5 * float(np.sum(tf_all[cc_mask])) if np.any(cc_mask) else unif_world_fine
    unif_country_hier = 0.5 * float(np.sum(thier_all[cc_mask])) if np.any(cc_mask) else unif_world_hier

    metrics = {
        "truth": [t_lat, t_lon],
        "true_cell_index": true_idx,
        "true_country": true_cc,
        "true_admin1": gd.meta["admin1"][int(gd.admin1_id[true_idx])]["name"],
        "stages": s_sum["stages"],
        "planner_rank_cells": pos + 1,
        "total_active_cells": int(len(ord_cells)),
        "hpd_prob_level_at_truth": round(prob_to_truth, 5),
        "world_area_fraction_at_truth": round(world_area_frac, 6),
        "continent_area_fraction_at_truth": round(area_frac_within_continent, 6),
        "country_only_world_area_fraction": round(country_area_frac_world, 6),
        "continent_only_world_area_fraction": round(cont_area_frac_world, 6),
        "in_top_5pct_world": bool(world_area_frac <= 0.05),
        "in_top_25pct_world": bool(world_area_frac <= 0.25),
        "in_top_5pct_continent": bool(area_frac_within_continent <= 0.05),
        "in_top_25pct_continent": bool(area_frac_within_continent <= 0.25),
        "in_hpd_80": bool(prob_to_truth <= 0.80),
        "tiles_to_truth": {
            "planned_hierarchical": round(tiles_planned_to_truth, 1),
            "planned_2stage": round(tiles_planned_to_truth, 1),
            "prior_fine_only": round(tiles_prior_fine_to_truth, 1),
            "country_uniform_hierarchical": round(unif_country_hier, 1),
            "country_uniform_fine": round(unif_country_fine, 1),
            "continent_uniform_hierarchical": round(unif_cont_hier, 1),
            "continent_uniform_fine": round(unif_cont_fine, 1),
            "world_uniform_hierarchical": round(unif_world_hier, 1),
            "world_uniform_fine": round(unif_world_fine, 1),
        },
        "speedup_factors": {
            "vs_world_fine": round(unif_world_fine / max(tiles_planned_to_truth, 1.0), 2),
            "vs_world_hierarchical": round(unif_world_hier / max(tiles_planned_to_truth, 1.0), 2),
            "vs_continent_fine": round(unif_cont_fine / max(tiles_planned_to_truth, 1.0), 2),
            "vs_continent_hierarchical": round(unif_cont_hier / max(tiles_planned_to_truth, 1.0), 2),
            "vs_country_fine": round(unif_country_fine / max(tiles_planned_to_truth, 1.0), 2),
            "vs_country_hierarchical": round(unif_country_hier / max(tiles_planned_to_truth, 1.0), 2),
        },
    }
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    return metrics


def _common_plan_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--prior", help="prior.json output from prior.py")
    p.add_argument("--board", help="board.json (computes prior directly if --prior is omitted)")
    p.add_argument("--stages", choices=["auto", "2", "3"], default="auto", help="zoom pyramid depth: auto (3-stage when HPD80 > 40k km2, else 2-stage), 2, or 3")
    p.add_argument("--macro-zoom", type=int, default=11, help="Stage-0 macro landscape screening zoom in 3-stage mode (default 11)")
    p.add_argument("--stage0-keep", type=float, default=0.20, help="fraction of Stage-0 0.25-deg cells promoted to Stage 1 in 3-stage mode (default 0.20)")
    p.add_argument("--coarse-zoom", type=int, default=None, help="Stage-1 coarse screening zoom (default 14 in 3-stage mode, 13 in 2-stage mode)")
    p.add_argument("--fine-zoom", type=int, default=17, help="Stage-2 fine target zoom (default 17)")
    p.add_argument("--keep-frac", type=float, default=0.15, help="fraction of Stage-1 coarse cells promoted to Stage 2 (default 0.15)")
    p.add_argument("--focus", choices=["full", "road", "urban"], default="full", help="sub-cell focus weight for Stage 2")
    p.add_argument("--cell", type=int, default=320, help="pixels per sat_scan cell (default 320)")
    p.add_argument("--no-multi-scale", action="store_true", help="disable 5-crop multi-scale CLIP in Stage 2")
    p.add_argument("--max-tiles", type=int, default=15000, help="tile budget cap (default 15000)")
    p.add_argument("--max-minutes", type=float, default=15.0, help="CPU/wall time budget cap in minutes (default 15)")
    p.add_argument("--max-gb", type=float, default=0.5, help="bandwidth/disk budget cap in GB (default 0.5)")
    p.add_argument("--target-prob", type=float, default=0.85, help="stop once cumulative posterior probability reaches this target (default 0.85)")
    p.add_argument("--min-lift", type=float, default=1.5, help="stop when marginal probability/tile drops below this multiple of uniform search (default 1.5)")
    p.add_argument("--min-prob-per-1k-tiles", type=float, default=0.0005, help="stop when marginal probability per 1,000 tiles drops below this floor (default 0.0005)")


def _neg_coords(argv: list[str]) -> list[str]:
    return [" " + a if re.match(r"^-\d[\d.]*(,-?[\d.]+)+$", a) else a for a in argv]


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    pl = sub.add_parser("plan", help="compute optimal coarse-to-fine scan order and stopping point")
    _common_plan_args(pl)
    pl.add_argument("--preset", help="sat_scan preset name for command preview")
    pl.add_argument("--query", help="custom CLIP query for command preview")
    pl.add_argument("--top", type=int, default=15)
    pl.add_argument("--out", help="write plan JSON")
    pl.add_argument("--json", action="store_true")

    ex = sub.add_parser("execute", help="execute Stage 1 -> Stage 2 (sat_scan.py) [-> Stage 3 (match.py)]")
    _common_plan_args(ex)
    ex.add_argument("--preset", help="sat_scan.py preset")
    ex.add_argument("--query", action="append", help="custom positive CLIP prompt (repeatable)")
    ex.add_argument("--neg", action="append", help="custom negative CLIP prompt (repeatable)")
    ex.add_argument("--max-cells", type=int, default=3, help="max planned 0.25-deg cells to execute in this run (default 3)")
    ex.add_argument("--max-fine-windows", type=int, default=6, help="max Stage-1 surviving sub-windows to promote to Stage 2 (default 6)")
    ex.add_argument("--min-coarse-score", type=float, default=0.10, help="minimum Stage-1 CLIP score to advance to Stage 2")
    ex.add_argument("--fine-top", type=int, default=15, help="top hits per Stage-2 window")
    ex.add_argument("--photo", help="query photo path for optional Stage-3 ground confirmation via match.py")
    ex.add_argument("--confirm-sv", action="store_true", help="run Stage-3 Street View / Baidu lookup + match.py on top Stage-2 points")
    ex.add_argument("--sv-top-points", type=int, default=5)
    ex.add_argument("--source", default="google", choices=["google", "esri", "pnoa"])
    ex.add_argument("--proxy", default=os.environ.get("GEO_PROXY"), help=PROXY_HELP)
    ex.add_argument("--cache", default=".geo-cache/tiles")
    ex.add_argument("--out-dir", default="scan_plan_out")

    ev = sub.add_parser("evaluate", help="evaluate exact tiles-to-truth against baselines")
    _common_plan_args(ev)
    ev.add_argument("--truth", required=True, help="ground-truth lat,lon")

    return ap


def main() -> None:
    raw_argv = sys.argv[1:]
    if not raw_argv or raw_argv[0] in ("-h", "--help"):
        build_parser().parse_args(raw_argv)
        return
    if raw_argv[0] not in ("plan", "execute", "evaluate"):
        raw_argv = ["plan", *raw_argv]
    args = build_parser().parse_args(_neg_coords(raw_argv))
    if args.cmd == "execute":
        cmd_execute(args)
    elif args.cmd == "evaluate":
        cmd_evaluate(args)
    else:
        cmd_plan(args)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
