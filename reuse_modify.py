"""
Reuse Modify Tool - Automation Script

This script processes Excel files with "New" and "Old" sheets containing panel specifications.
It matches new panel requirements with old inventory for reuse, modification, or new purchase decisions.

Features:
- AS-IS reuse matching (exact dimensions and base code)
- Alternative base code matching (ALT)
- Vertical/Horizontal swap matching (VV)
- RK tolerance matching (length adjustments)
- Modify/Cut operations with remainder tracking
- Location-based summary breakdown
- Highlighted output sheets showing matched items

Author: Automation Tool
Updated: Final touchup version
"""
import sys
import time
from collections import defaultdict
import pandas as pd

RK_MAX = 50  # mm (RK tolerance for length adjustments)

def clean_code_raw(s):
    if pd.isna(s):
        return ""
    t = str(s).strip().upper()
    for ch in ["–", "—", "_", ".", "-"]:
        t = t.replace(ch, "")
    if t in {"", "NA", "N/A", ".", "-"}:
        return ""
    if t.startswith("NSP"):
        t = t[3:]
    return t

def base_code(s):
    t = clean_code_raw(s)
    if t in {"CC", "CCL", "CCR"}:
        return "CC"
    if t in {"D", "DE", "SB", "SBE"}:
        return "D"
    if t in {"EC", "ECH", "CA"}:
        return "EC"
    if t == "EB":
        return "EB"
    if t == "MB":
        return "MB"
    if t in {"IC", "ICB", "ICK", "ICR", "ICT", "NSP", "BIC"}:
        return "IC"
    if t in {"K", "KC", "KCE", "KIC"}:
        return "K"
    if t in {"PC", "PCE", "BHH"}:
        return "PC"
    if t in {"PH", "CP", "CPP", "CPPP"}:
        return "PH"
    if t in {"SX", "SXC", "SXCE"}:
        return "SX"
    if t in {"SL", "SC", "SLWL", "SLR"}:
        return "SL"
    if t == "T":
        return "T"
    if t == "B":
        return "B"
    if t in {"W", "WRB", "WRBS"}:
        return "W"
    if t in {"XBS", "LSC", "LSCY", "LSCZ"}:
        return "XBS"
    if t in {"LS", "SIU", "SIJ", "SIA", "SIF", "SCF"}:
        return "LS"
    if t == "BHH":
        return "BHH"
    if t in {"SC", "SCE", "SCI", "SIC", "SCY", "SCZ"}:
        return "SC"
    if t == "DP":
        return "DP"
    if t == "PLB":
        return "PLB"
    if t == "RK":
        return "RK"
    if t in {"WE", "WSE"}:
        return "WE"
    if t == "WS":
        return "WS"
    if t in {"WX", "WXE"}:
        return "WX"
    if t in {"HCC", "JOINTBAR", "SPD"}:
        return t
    return t

def is_alt_bridge(bn, bo):
    pairs = {
        ("WS", "WX"), ("WX", "WS"), ("WS", "T"), ("T", "WS"),
        ("WS", "B"), ("B", "WS"), ("WS", "D"), ("D", "WS"),
        ("WS", "PC"), ("PC", "WS"), ("WX", "T"), ("T", "WX"),
        ("WX", "B"), ("B", "WX"), ("WX", "D"), ("D", "WX"),
        ("WX", "PC"), ("PC", "WX"),
    }
    return (bn, bo) in pairs

def add_alt_bases_for_modify(b):
    bases = {b}
    if b == "WX":
        bases.update({"WE", "T", "B", "D", "PC", "WS"})
    elif b == "WE":
        bases.update({"WX", "T"})
    elif b == "T":
        bases.update({"WX", "WE", "WS", "B", "D", "PC"})
    elif b == "W":
        bases.update({"WS", "WX", "T", "B", "D", "PC"})
    elif b == "WS":
        bases.update({"W", "WX", "T", "B", "D", "PC"})
    elif b == "CC":
        bases.update({"SL", "LS"})
    elif b == "SL":
        bases.update({"CC", "LS"})
    elif b == "LS":
        bases.update({"CC", "SL"})
    return bases

def area(wl, wr, LL, LR):
    try:
        return (float(wl) + float(wr)) * (float(LL) + float(LR)) / 1_000_000.0
    except Exception:
        return 0.0

def read_dims(series):
    return pd.to_numeric(series, errors="coerce").fillna(0).round().astype(int)

def build_col_map(df):
    cmap = {}
    for c in df.columns:
        if c is None:
            continue
        key = str(c).strip().lower()
        cmap[key] = c
    return cmap

def find_col(cmap, candidates):
    for cand in candidates:
        k = cand.strip().lower()
        if k in cmap:
            return cmap[k]
    return None

def process_excel(in_path, out_path, progress_callback=None, tolerance=10, cut_mode='Both', operation_mode='Both'):
    """
    Main processing function for reuse/modify automation.
    
    Args:
        in_path: Path to input Excel file (must have "New" and "Old" sheets)
        out_path: Path to output Excel file
        progress_callback: Optional callback function(percent, message) for progress updates
        tolerance: Tolerance in mm for modify operations (default: 10)
        cut_mode: Cut mode - 'Length', 'Width', or 'Both' (default: 'Both')
        operation_mode: Operation mode - 'Both', 'REUSE Only', or 'MODIFY Only' (default: 'Both')
    
    Returns:
        None (writes results to out_path)
    """
    def update_progress(p, msg=""):
        if progress_callback:
            progress_callback(p, msg)

    t0 = time.time()
    update_progress(0, "Reading Excel sheets...")

    # Read sheet names and find case-insensitive matches
    xl = pd.ExcelFile(in_path)
    sheet_names = xl.sheet_names
    new_sheet = next((s for s in sheet_names if s.lower() == "new"), None)
    old_sheet = next((s for s in sheet_names if s.lower() == "old"), None)
    
    if not new_sheet or not old_sheet:
        raise ValueError("Excel file must contain sheets named 'New' and 'Old' (case-insensitive).")
    
    new = pd.read_excel(in_path, sheet_name=new_sheet, dtype=str)
    old = pd.read_excel(in_path, sheet_name=old_sheet, dtype=str)

    update_progress(10, "Preparing data...")

    cmap_new = build_col_map(new)
    cmap_old = build_col_map(old)

    new_spec_col = find_col(cmap_new, ["spec", "specification", "description"])
    new_flat_col = find_col(cmap_new, ["flat", "flat ", "flatname"])
    new_part_col = find_col(cmap_new, ["part", "parttype", "part type", "part_name"])
    new_qty_col = find_col(cmap_new, ["qty", "quantity", "qnty"])
    new_unit_col = find_col(cmap_new, ["unit", "unitname", "unit area", "unit_area"])
    # Location / flat name column (if present)
    new_loc_col = find_col(cmap_new, ["location", "loc", "locn"])

    old_spec_col = find_col(cmap_old, ["spec", "specification", "description"])
    old_qty_col = find_col(cmap_old, ["qty", "quantity", "qnty"])
    old_unit_area_col = find_col(cmap_old, ["unit area", "unitarea", "unit_area", "unit"])
    old_loc_col = find_col(cmap_old, ["location", "loc", "locn"])

    wl_col_new = find_col(cmap_new, ["wl", "widthleft", "width_l", "w_l"])
    wr_col_new = find_col(cmap_new, ["wr", "widthright", "width_r", "w_r"])
    ll_col_new = find_col(cmap_new, ["ll", "lengthleft", "length_l", "l_l"])
    lr_col_new = find_col(cmap_new, ["lr", "lengthright", "length_r", "l_r"])
    code_col_new = find_col(cmap_new, ["code", "code ", "type", "code_name", "c_o_d_e"])

    wl_col_old = find_col(cmap_old, ["wl", "widthleft", "width_l", "w_l"])
    wr_col_old = find_col(cmap_old, ["wr", "widthright", "width_r", "w_r"])
    ll_col_old = find_col(cmap_old, ["ll", "lengthleft", "length_l", "l_l"])
    lr_col_old = find_col(cmap_old, ["lr", "lengthright", "length_r", "l_r"])
    code_col_old = find_col(cmap_old, ["code", "code ", "type", "code_name", "c_o_d_e"])

    # Handle missing columns by creating synthetic columns and updating references
    synthetic_counter = 0
    col_mappings = [
        ("wl_col_new", wl_col_new, "0", new), ("wr_col_new", wr_col_new, "0", new),
        ("ll_col_new", ll_col_new, "0", new), ("lr_col_new", lr_col_new, "0", new),
        ("code_col_new", code_col_new, "", new),
        ("wl_col_old", wl_col_old, "0", old), ("wr_col_old", wr_col_old, "0", old),
        ("ll_col_old", ll_col_old, "0", old), ("lr_col_old", lr_col_old, "0", old),
        ("code_col_old", code_col_old, "", old)
    ]
    
    for var_name, col_key, default_val, df in col_mappings:
        if col_key is None:
            if default_val == "":
                synthetic = "CODE_SYNTHETIC"
            else:
                synthetic_counter += 1
                synthetic = f"NUM_SYNTH_{int(time.time()*1000)}_{synthetic_counter}"
            df[synthetic] = default_val
            # Update the variable to point to the synthetic column
            if var_name == "wl_col_new":
                wl_col_new = synthetic
            elif var_name == "wr_col_new":
                wr_col_new = synthetic
            elif var_name == "ll_col_new":
                ll_col_new = synthetic
            elif var_name == "lr_col_new":
                lr_col_new = synthetic
            elif var_name == "code_col_new":
                code_col_new = synthetic
            elif var_name == "wl_col_old":
                wl_col_old = synthetic
            elif var_name == "wr_col_old":
                wr_col_old = synthetic
            elif var_name == "ll_col_old":
                ll_col_old = synthetic
            elif var_name == "lr_col_old":
                lr_col_old = synthetic
            elif var_name == "code_col_old":
                code_col_old = synthetic

    # Fallback to default column names if still None
    wl_col_new = wl_col_new or "WL"
    wr_col_new = wr_col_new or "WR"
    ll_col_new = ll_col_new or "LL"
    lr_col_new = lr_col_new or "LR"
    code_col_new = code_col_new or "CODE"

    wl_col_old = wl_col_old or "WL"
    wr_col_old = wr_col_old or "WR"
    ll_col_old = ll_col_old or "LL"
    lr_col_old = lr_col_old or "LR"
    code_col_old = code_col_old or "CODE"

    for col in [wl_col_new, wr_col_new, ll_col_new, lr_col_new]:
        if col not in new.columns:
            new[col] = "0"
        new[col] = read_dims(new[col])

    for col in [wl_col_old, wr_col_old, ll_col_old, lr_col_old]:
        if col not in old.columns:
            old[col] = "0"
        old[col] = read_dims(old[col])

    if code_col_new not in new.columns:
        new[code_col_new] = ""
    new[code_col_new] = new[code_col_new].fillna("").astype(str).apply(clean_code_raw)

    if code_col_old not in old.columns:
        old[code_col_old] = ""
    old[code_col_old] = old[code_col_old].fillna("").astype(str).apply(clean_code_raw)

    new["BASE"] = new[code_col_new].map(base_code)
    old["BASE"] = old[code_col_old].map(base_code)

    reuse_idx = defaultdict(list)
    mod_idx = defaultdict(list)
    for idx, r in old.reset_index().iterrows():
        wl, wr, LL, LR = int(r[wl_col_old]), int(r[wr_col_old]), int(r[ll_col_old]), int(r[lr_col_old])
        base = r.BASE
        reuse_idx[(wl, wr, base, LL, LR)].append(idx)
        mod_idx[(wl, wr, base)].append(idx)

    used_old = [False] * len(old)

    reuse_rows, modify_rows, none_rows, unused_rows = [], [], [], []
    rk_reuse_rows = []

    reuse_new_indices = set()
    reuse_old_indices = set()
    rk_new_indices = set()
    rk_old_indices = set()
    modify_new_indices = set()
    modify_old_indices = set()

    alt_map_remark = defaultdict(list)
    def add_alts(b, alts, remark="ALT"):
        for a in alts:
            alt_map_remark[b].append((a, remark))
    add_alts("WS", ["WX", "T", "B", "D", "PC"])
    add_alts("W", ["WS", "WX", "T", "B", "D", "PC"])
    add_alts("T", ["WS", "WX", "B", "D", "PC"])
    add_alts("ICT", ["ICX", "ICK"])
    add_alts("ICK", ["IC", "ICX"])
    add_alts("ICB", ["IC", "ICX", "ICK"])
    add_alts("WX", ["T", "WS", "B", "D", "PC"])
    add_alts("WX", ["T", "WX"])
    add_alts("WX", ["WX"])
    add_alts("WX", ["T"])
    add_alts("WXE", ["WSE", "TE"])
    add_alts("BIC", ["IC", "ICX", "ICK"])
    add_alts("CC", ["SL", "LS"])
    add_alts("SC", ["XBS"])
    add_alts("SCE", ["XBSE"])
    alt_map_remark["DE"].append(("D", "(+EC)"))
    alt_map_remark["DE"].append(("PC", "(+EC)"))
    add_alts("DE", ["SBE"])
    add_alts("PH", ["CP", "CPP", "CPPP"])
    add_alts("SX", ["JLX", "JRX"])
    add_alts("BHH", ["PCE", "DE"])
    alt_map_remark["BHH"].append(("D", "+RK"))
    alt_map_remark["BHH"].append(("PC", "+RK"))
    add_alts("PLB", [])
    add_alts("LSS", ["CC", "SL", "LS"])
    add_alts("SL", ["CC", "LS", "LSS"])
    add_alts("D", ["PC"])
    add_alts("LS", ["CC", "SL", "LSS", "IC"])
    add_alts("XBS", ["SC"])
    add_alts("XBSE", ["SCE"])
    add_alts("KIC", ["KC"])
    add_alts("PC", ["D"])
    add_alts("B", ["WX", "WS"])
    alt_map_remark["DG"].append(("D", "+G"))

    rk_map = defaultdict(list)
    rk_map["WS"].append(("W", +RK_MAX, "-RK"))
    for b in ["WS", "WX", "T", "B", "D", "PC"]:
        rk_map["W"].append((b, -RK_MAX, "+RK"))
    rk_map["T"].append(("W", +RK_MAX, "-RK"))
    rk_map["WE"].append(("WSE", -RK_MAX, "+RK"))
    rk_map["WSE"].append(("WE", +RK_MAX, "-RK"))
    rk_map["WX"].append(("W", +RK_MAX, "-RK"))
    rk_map["B"].append(("W", +RK_MAX, "-RK"))

    vv_map = {
        "T": {"T"},
        "WX": {"WX", "T"},
        "B": {"B"},
        "D": {"D"},
    }

    total = len(new)

    inv_list = []
    for idx_old, ro in old.reset_index().iterrows():
        inv_list.append({
            "old_idx": idx_old,
            "WL": int(ro[wl_col_old]),
            "WR": int(ro[wr_col_old]),
            "LL": int(ro[ll_col_old]),
            "LR": int(ro[lr_col_old]),
            "CODE": ro[code_col_old],
            "BASE": ro.BASE,
            "USED": False
        })

    def get_new_meta(r):
        spec = r.get(new_spec_col, "") if new_spec_col else ""
        flat = r.get(new_flat_col, "") if new_flat_col else r.get("FLAT", "") if "FLAT" in r else ""
        loc = r.get(new_loc_col, "") if new_loc_col else ""
        part = r.get(new_part_col, "") if new_part_col else ""
        qty = r.get(new_qty_col, "") if new_qty_col else ""
        unit = r.get(new_unit_col, "") if new_unit_col else ""
        return (
            (spec if pd.notna(spec) else ""),
            int(r[wl_col_new]), int(r[wr_col_new]), (r[code_col_new] if pd.notna(r[code_col_new]) else ""),
            int(r[ll_col_new]), int(r[lr_col_new]),
            (flat if pd.notna(flat) else ""),
            (loc if pd.notna(loc) else ""),
            (part if pd.notna(part) else ""),
            (qty if pd.notna(qty) else ""),
            (unit if pd.notna(unit) else "")
        )

    def get_old_meta_by_idx(idx):
        ro = old.reset_index().iloc[idx]
        spec = ro.get(old_spec_col, "") if old_spec_col else ""
        qty = ro.get(old_qty_col, "") if old_qty_col else ""
        unit_area = ro.get(old_unit_area_col, "") if old_unit_area_col else ""
        loc = ro.get(old_loc_col, "") if old_loc_col else ""
        return (
            (spec if pd.notna(spec) else ""),
            int(ro[wl_col_old]), int(ro[wr_col_old]), (ro[code_col_old] if pd.notna(ro[code_col_old]) else ""),
            int(ro[ll_col_old]), int(ro[lr_col_old]),
            (loc if pd.notna(loc) else ""),
            (qty if pd.notna(qty) else ""),
            (unit_area if pd.notna(unit_area) else "")
        )

    # -------- STAGE 1: REUSE SWEEP (AS-IS -> ALT -> VV -> RK) -----------
    # Skip REUSE stage if operation_mode is 'MODIFY Only'
    if operation_mode != 'MODIFY Only':
        for i, r in new.reset_index().iterrows():
            wlN, wrN, LLN, LRN = int(r[wl_col_new]), int(r[wr_col_new]), int(r[ll_col_new]), int(r[lr_col_new])
            baseN = r.BASE
            codeN = r[code_col_new]
            matched = False

            new_meta = get_new_meta(r)

            for idx_old in reuse_idx.get((wlN, wrN, baseN, LLN, LRN), []):
                if not used_old[idx_old]:
                    old_meta = get_old_meta_by_idx(idx_old)
                    reuse_rows.append(
                        list(new_meta) + list(old_meta) + [
                            area(wlN, wrN, LLN, LRN),
                            area(old_meta[1], old_meta[2], old_meta[4], old_meta[5]),
                            f"AS-IS ({baseN})",
                        ]
                    )
                    used_old[idx_old] = True
                    reuse_new_indices.add(i)
                    reuse_old_indices.add(idx_old)
                    for inv in inv_list:
                        if inv["old_idx"] == idx_old:
                            inv["USED"] = True
                            break
                    matched = True
                    break
            if matched:
                continue

            if baseN in alt_map_remark:
                for alt_base, remark in alt_map_remark[baseN]:
                    for idx_old in reuse_idx.get((wlN, wrN, alt_base, LLN, LRN), []):
                        if not used_old[idx_old]:
                            old_meta = get_old_meta_by_idx(idx_old)
                            reuse_rows.append(
                                list(new_meta) + list(old_meta) + [
                                    area(wlN, wrN, LLN, LRN),
                                    area(old_meta[1], old_meta[2], old_meta[4], old_meta[5]),
                                    f"{remark} ({baseN}↔{alt_base})" if remark != "ALT" else f"ALT ({baseN}↔{alt_base})",
                                ]
                            )
                            used_old[idx_old] = True
                            reuse_new_indices.add(i)
                            reuse_old_indices.add(idx_old)
                            for inv in inv_list:
                                if inv["old_idx"] == idx_old:
                                    inv["USED"] = True
                                    break
                            matched = True
                            break
                    if matched:
                        break
            if matched:
                continue

            if baseN in vv_map:
                vv_candidates = vv_map[baseN]
                for cand_base in vv_candidates:
                    # VV: swap width and length dimensions (wl,wr,LL,LR) -> (LL,LR,wl,wr)
                    for idx_old in reuse_idx.get((LLN, LRN, cand_base, wlN, wrN), []):
                        if not used_old[idx_old]:
                            old_meta = get_old_meta_by_idx(idx_old)
                            reuse_rows.append(
                                list(new_meta) + list(old_meta) + [
                                    area(wlN, wrN, LLN, LRN),
                                    area(old_meta[1], old_meta[2], old_meta[4], old_meta[5]),
                                    f"VV ({baseN}↔{cand_base})",
                                ]
                            )
                            used_old[idx_old] = True
                            reuse_new_indices.add(i)
                            reuse_old_indices.add(idx_old)
                            for inv in inv_list:
                                if inv["old_idx"] == idx_old:
                                    inv["USED"] = True
                                    break
                            matched = True
                            break
                    if matched:
                        break
            if matched:
                continue

            if baseN in rk_map:
                for (old_base, diff, remark) in rk_map[baseN]:
                    for idx_old in mod_idx.get((wlN, wrN, old_base), []):
                        if used_old[idx_old]:
                            continue
                        ro = old.iloc[idx_old]
                        LLO = int(ro[ll_col_old])
                        if LLO == LLN + diff:
                            old_meta = get_old_meta_by_idx(idx_old)
                            rk_reuse_rows.append(
                                list(new_meta) + list(old_meta) + [
                                    area(wlN, wrN, LLN, LRN),
                                    area(old_meta[1], old_meta[2], old_meta[4], old_meta[5]),
                                    f"RK ({remark}) {baseN}\u2194{old_base}",
                                ]
                            )
                            used_old[idx_old] = True
                            rk_new_indices.add(i)
                            rk_old_indices.add(idx_old)
                            for inv in inv_list:
                                if inv["old_idx"] == idx_old:
                                    inv["USED"] = True
                                    break
                            matched = True
                            break
                    if matched:
                        break

            if (i + 1) % 10 == 0 or (i + 1) == len(new):
                percent = 10 + int(((i + 1) / len(new)) * 70)
                update_progress(percent, f"Processing REUSE {i + 1}/{len(new)}")

    # If we are running in REUSE Only mode, capture all remaining NEW rows
    # (i.e. not matched in REUSE / RK) into the Balance (Not Reused/Modified)
    # bucket so that SUMMARY and the "Not Reuse & Modify" sheet reflect the
    # full New sheet area.
    if operation_mode == 'REUSE Only':
        for i, r in new.reset_index().iterrows():
            if i in reuse_new_indices or i in rk_new_indices:
                continue
            new_meta = get_new_meta(r)
            none_rows.append(
                list(new_meta) + [
                    area(new_meta[1], new_meta[2], new_meta[4], new_meta[5])
                ]
            )
# 🔧 FIX: In MODIFY Only mode, ensure inventory is fully available
    if operation_mode == 'MODIFY Only':
        for inv in inv_list:
            inv["USED"] = False
        used_old = [False] * len(old)

    # -------- STAGE 2: MODIFY SWEEP (only on remaining New rows) ----------
    scrap_pool = []

    def consume_inventory(inv_entry, req_idx, req_row, source_label):
        inv_entry["USED"] = True
        used_old_idx = inv_entry["old_idx"]
        if 0 <= used_old_idx < len(used_old):
            used_old[used_old_idx] = True

        inv_w = inv_entry["WR"]
        inv_l = inv_entry["LL"]
        req_w = int(req_row[wr_col_new])
        req_l = int(req_row[ll_col_new])

        scrap_w = scrap_l = 0
        inv_wl = inv_entry['WL']
        inv_wr = inv_entry['WR']
        inv_ll = inv_entry['LL']
        inv_lr = inv_entry['LR']
        req_wl = int(req_row[wl_col_new])
        req_wr = int(req_row[wr_col_new])
        req_ll = int(req_row[ll_col_new])
        req_lr = int(req_row[lr_col_new])
        if cut_mode == 'Length':
            if inv_wl == req_wl and inv_wr == req_wr:
                diff_ll = inv_ll - req_ll
                if diff_ll >= tolerance:
                    scrap_w = inv_wr
                    scrap_l = diff_ll - tolerance
                else:
                    return None
        elif cut_mode == 'Width':
            if inv_ll == req_ll and inv_lr == req_lr:
                diff_wr = inv_wr - req_wr
                if diff_wr >= tolerance:
                    scrap_w = diff_wr - tolerance
                    scrap_l = inv_ll
                else:
                    return None
        else:
            scrap_w = 0
            scrap_l = 0
            if inv_ll > req_ll:
                scrap_l = inv_ll - req_ll - tolerance
            if inv_wr > req_wr:
                scrap_w = inv_wr - req_wr - tolerance

        if (scrap_w >= 0 and scrap_l >= 0) and (scrap_w > 0 or scrap_l > 0):
            scrap_pool.append({
                'WL': inv_entry["WL"],
                'WR': int(scrap_w),
                'CODE': inv_entry["CODE"],
                'LL': int(scrap_l),
                'LR': inv_entry['LR'],
                'Balance': 1,
                'Origin_Row': req_idx + 1
            })

        is_scrap = (source_label == 'SCRAP')
        details = {
            'Status': 'MODIFY',
            'Source': 'FROM REMAINDER' if is_scrap else 'Inventory',
            'Source_Detail': f"{inv_entry['WR']} {req_row[code_col_new]} {inv_entry['LL']}" if is_scrap else '',
            'Inv_WL': inv_entry['WL'],
            'Inv_WR': inv_entry['WR'],
            'Inv_CODE': inv_entry['CODE'],
            'Inv_LL': inv_entry['LL'],
            'Inv_LR': inv_entry['LR'],
            'Inv_QTY_USED': 1,
            'Remainder': f"{int(scrap_w)} {req_row[code_col_new]} {int(scrap_l)}" if (scrap_w or scrap_l) else None,
            'Remainder_Used': ''
        }
        return details

    if operation_mode != 'REUSE Only':
        for i, r in new.reset_index().iterrows():
            if i in reuse_new_indices or i in rk_new_indices:
                continue

            wlN, wrN, LLN, LRN = int(r[wl_col_new]), int(r[wr_col_new]), int(r[ll_col_new]), int(r[lr_col_new])
            baseN = r.BASE
            codeN = r[code_col_new]

            new_meta = get_new_meta(r)

            details = None
            scrap_candidates_idx = None
            for sidx, s in enumerate(scrap_pool):
                if s.get('CODE') == codeN and s.get('Balance', 0) > 0:
                    if s['WL'] >= wlN and s['WR'] >= wrN and s['LL'] >= LLN and s['LR'] >= LRN:
                        scrap_candidates_idx = sidx
                        break
            if scrap_candidates_idx is not None:
                s = scrap_pool[scrap_candidates_idx]
                s['Balance'] = 0
                details = {
                    'Status': 'MODIFY',
                    'Source': 'FROM REMAINDER',
                    'Source_Detail': f"{s['WR']} {codeN} {s['LL']}",
                    'Inv_WL': s['WL'],
                    'Inv_WR': s['WR'],
                    'Inv_CODE': s['CODE'],
                    'Inv_LL': s['LL'],
                    'Inv_LR': s['LR'],
                    'Inv_QTY_USED': 1,
                    'Remainder': None,
                    'Remainder_Used': ''
                }
                modify_new_indices.add(i)

            if details is None:
                candidate = None
                candidate_bases = add_alt_bases_for_modify(baseN)
                for inv in inv_list:
                    if inv["USED"]:
                        continue
                    if inv["BASE"] not in candidate_bases:
                        continue
                    inv_wl = inv["WL"]
                    inv_wr = inv["WR"]
                    inv_ll = inv["LL"]
                    inv_lr = inv["LR"]
                    if cut_mode == 'Length':
                        if not (inv_wl == wlN and inv_wr == wrN and inv_ll >= LLN + tolerance and inv_lr >= LRN):
                            continue
                    elif cut_mode == 'Width':
                        if not (inv_ll == LLN and inv_lr == LRN and inv_wl >= wlN and inv_wr >= wrN + tolerance):
                            continue
                    else:
                        if not (inv_wl >= wlN and inv_wr >= wrN + tolerance and inv_ll >= LLN + tolerance and inv_lr >= LRN):
                            continue

                    # Check for VV (vertical/horizontal swap) match first if applicable
                    vv_bases = vv_map.get(baseN, set())
                    if inv["BASE"] in vv_bases or baseN in vv_bases:
                        if (inv["LL"] == wlN and inv["LR"] == wrN) and (inv["WL"] >= LLN + tolerance or inv["WR"] >= LRN + tolerance):
                            candidate = inv
                            vv_remark = "VV CUT"
                            break
                        elif (inv["WL"] == LLN and inv["WR"] == LRN) and (inv["LL"] >= wlN + tolerance or inv["LR"] >= wrN + tolerance):
                            candidate = inv
                            vv_remark = "VV CUT"
                            break
                
                    # If no VV match, use regular candidate (size checks already passed above)
                    if candidate is None:
                        candidate = inv
                        break
                if candidate is not None:
                    details = consume_inventory(candidate, i, r, source_label='INVENTORY')
                    modify_new_indices.add(i)
                    modify_old_indices.add(candidate["old_idx"])

            if details is not None:
                if details.get('Inv_WL') is not None and details.get('Inv_WR') is not None:
                    old_idx = None
                    for inv in inv_list:
                        if inv["WR"] == details.get('Inv_WR') and inv["LL"] == details.get('Inv_LL') and inv["WL"] == details.get('Inv_WL') and inv["CODE"] == details.get('Inv_CODE'):
                            old_idx = inv["old_idx"]
                            break
                    if old_idx is None:
                        for idx_old, ro in old.reset_index().iterrows():
                            if int(ro[wl_col_old]) == int(details.get('Inv_WL')) and int(ro[wr_col_old]) == int(details.get('Inv_WR')) and (ro[code_col_old] == details.get('Inv_CODE')):
                                old_idx = idx_old
                                break
                    if old_idx is not None:
                        old_meta = get_old_meta_by_idx(old_idx)
                    else:
                        old_meta = ("", details.get('Inv_WL'), details.get('Inv_WR'), details.get('Inv_CODE'), details.get('Inv_LL'), details.get('Inv_LR'), "", "")
                else:
                    old_meta = ("", 0, 0, "", 0, 0, "", "")

                inv_w_val = int(details.get('Inv_WR')) if details.get('Inv_WR') is not None else 0
                inv_l_val = int(details.get('Inv_LL')) if details.get('Inv_LL') is not None else 0
                area_new_val = area(new_meta[1], new_meta[2], new_meta[4], new_meta[5])
                area_old_val = area(old_meta[1] or 0, inv_w_val or 0, inv_l_val or 0, old_meta[5] or 0)
                modify_rows.append(
                    list(new_meta) + list(old_meta) + [
                        details.get('Remainder'),
                        details.get('Remainder_Used', ''),
                        details.get('Source'),
                        details.get('Source_Detail', ''),
                        area_new_val,
                        area_old_val,
                        f"MODIFY ({details.get('Source')})",
                    ]
                )
                if (i + 1) % 10 == 0 or (i + 1) == len(new):
                    percent = 80 + int(((i + 1) / len(new)) * 15)
                    update_progress(percent, f"Processing MODIFY {i + 1}/{len(new)}")
            else:
                none_rows.append(
                    list(new_meta) + [
                        area(new_meta[1], new_meta[2], new_meta[4], new_meta[5])
                    ]
                )

    for idx, ro in old.reset_index().iterrows():
        if not used_old[idx]:
            wlO, wrO, LLO, LRO = int(ro[wl_col_old]), int(ro[wr_col_old]), int(ro[ll_col_old]), int(ro[lr_col_old])
            unused_rows.append([wlO, wrO, ro[code_col_old], LLO, LRO, area(wlO, wrO, LLO, LRO)])

    new_headers = ["New Spec", "New WL", "New WR", "New CODE", "New LL", "New LR", "New Flat", "New Location", "New Part", "New QTY", "New Unit"]
    old_headers = ["Old Spec", "Old WL", "Old WR", "Old CODE", "Old LL", "Old LR", "Old Location", "Old QTY", "Old Unit Area"]
    tail_headers_reuse = ["Area New (m^2)", "Area Old (m^2)", "Remark"]

    df_reuse = pd.DataFrame(reuse_rows, columns=new_headers + old_headers + tail_headers_reuse) if reuse_rows else pd.DataFrame(columns=new_headers + old_headers + tail_headers_reuse)
    df_rk = pd.DataFrame(rk_reuse_rows, columns=new_headers + old_headers + tail_headers_reuse) if rk_reuse_rows else pd.DataFrame(columns=new_headers + old_headers + tail_headers_reuse)

    df_modify = pd.DataFrame(modify_rows, columns=
                          new_headers + old_headers +
                          ["Remainder", "Remainder_Used", "Source", "Source_Detail",
                           "Area New", "Area Old", "Remark"]) if modify_rows else pd.DataFrame(columns=
                          new_headers + old_headers +
                          ["Remainder", "Remainder_Used", "Source", "Source_Detail",
                           "Area New", "Area Old", "Remark"])

    df_unused = pd.DataFrame(unused_rows, columns=["WL","WR","CODE","LL","LR","Area m^2"])
    df_none = pd.DataFrame(none_rows, columns=["New Spec","New WL","New WR","New CODE","New LL","New LR","New Flat","New Location","New Part","New QTY","New Unit","Area m^2"])
    df_scrap = pd.DataFrame(scrap_pool)

    # Convert New QTY to numeric for proper summing
    df_none['New QTY'] = pd.to_numeric(df_none['New QTY'], errors='coerce').fillna(0).astype(int)

    # Ensure numeric types for area columns to avoid TypeErrors when summing
    if 'Area New' in df_modify.columns:
        df_modify['Area New'] = pd.to_numeric(df_modify['Area New'], errors='coerce').fillna(0.0)
    if 'Area Old' in df_modify.columns:
        df_modify['Area Old'] = pd.to_numeric(df_modify['Area Old'], errors='coerce').fillna(0.0)

    # --- NEW: Build MERGED sheet using MODIFY sheet layout as master ---
    # Master layout (as you confirmed): New headers + Old headers + remainder/source + area + remark
    merged_cols = new_headers + old_headers + ["Remainder", "Remainder_Used", "Status", "Source_Detail", "Area New (m^2)", "Area Old (m^2)", "Remark"]
    merged_rows = []

    def pick(df_row, col_name):
        if col_name in df_row:
            return df_row.get(col_name, "")
        return ""

    # Helper to convert reuse/rk rows (they already match new_headers + old_headers + tail headers)
    def convert_reuse_row(row):
        out = []
        for c in new_headers:
            out.append(pick(row, c))
        for c in old_headers:
            out.append(pick(row, c))
        # Remainder related columns: none for reuse
        out += ["", "", pick(row, "Remark"), ""]  # Remainder, Remainder_Used, Source (we'll use Remark as Source), Source_Detail placeholder
        # Area New, Area Old, Remark - reuse already has Area New (m^2), Area Old (m^2), Remark at the end
        an = pick(row, "Area New (m^2)")
        ao = pick(row, "Area Old (m^2)")
        rem = pick(row, "Remark")
        # Replace the earlier 'Remark' placed into Source; we want Source derived from Remark text and Remark as actual remark
        source = ""
        if isinstance(rem, str):
            if "AS-IS" in rem.upper():
                source = "AS-IS"
            elif "RK" in rem.upper():
                source = "RK REUSE"
            elif "ALT" in rem.upper() or "VV" in rem.upper():
                source = "ALT/AS-IS"
            else:
                source = rem
        else:
            source = rem
        out[-4] = ""  # Remainder
        out[-3] = ""  # Remainder_Used
        out[-2] = source  # Source
        out[-1] = ""  # Source_Detail
        out += [an, ao, rem]
        return out

    # Convert MODIFY rows using the same master layout (new + old + remainder/source + areas + remark)
    def convert_modify_row(row):
        out = []
        for c in new_headers:
            out.append(pick(row, c))
        for c in old_headers:
            out.append(pick(row, c))
        rem_val = pick(row, "Remainder")
        rem_used = pick(row, "Remainder_Used")
        src = pick(row, "Source")
        src_det = pick(row, "Source_Detail")
        an = pick(row, "Area New") or pick(row, "Area New (m^2)")
        ao = pick(row, "Area Old") or pick(row, "Area Old (m^2)")
        remark = pick(row, "Remark") or ""
        out += [rem_val, rem_used, src, src_det, an, ao, remark]
        return out

    # Convert NOT REUSE / NOT MODIFY rows: these have only New... and Area m^2. We will set Old... empty and Remark = NEW
    def convert_none_row(row):
        out = []
        # row is series with new headers plus 'Area m^2'
        for c in new_headers:
            out.append(pick(row, c))
        for c in old_headers:
            out.append("")  # empty old columns
        out += ["", "", "NEW", "", pick(row, "Area m^2"), "", "NEW"]
        return out

    # Append df_reuse rows
    if not df_reuse.empty:
        for _, r in df_reuse.iterrows():
            merged_rows.append(convert_reuse_row(r))
    # Append df_rk rows
    if not df_rk.empty:
        for _, r in df_rk.iterrows():
            merged_rows.append(convert_reuse_row(r))
    # Append df_modify rows
    if not df_modify.empty:
        for _, r in df_modify.iterrows():
            merged_rows.append(convert_modify_row(r))
    # Append df_none (Not Reuse & Modify) rows - mark as NEW
    if not df_none.empty:
        for _, r in df_none.iterrows():
            merged_rows.append(convert_none_row(r))

    df_merged = pd.DataFrame(merged_rows, columns=merged_cols)

    total_new_count = len(new)
    total_new_area = 0.0
    total_new_area += df_reuse['Area New (m^2)'].sum() if not df_reuse.empty and 'Area New (m^2)' in df_reuse.columns else 0.0
    total_new_area += df_rk['Area New (m^2)'].sum() if not df_rk.empty and 'Area New (m^2)' in df_rk.columns else 0.0
    if 'Area New' in df_modify.columns:
        total_new_area += df_modify['Area New'].sum()
    total_new_area += df_none['Area m^2'].sum() if not df_none.empty else 0.0

    total_old_count = len(old)
    total_old_area = 0.0
    total_old_area += df_reuse['Area Old (m^2)'].sum() if not df_reuse.empty and 'Area Old (m^2)' in df_reuse.columns else 0.0
    total_old_area += df_rk['Area Old (m^2)'].sum() if not df_rk.empty and 'Area Old (m^2)' in df_rk.columns else 0.0
    if 'Area Old' in df_modify.columns:
        total_old_area += df_modify['Area Old'].sum()
    total_old_area += df_unused['Area m^2'].sum() if not df_unused.empty else 0.0

    # Calculate combined reuse values
    reuse_count = len(df_reuse) + len(df_rk)
    reuse_area_new = (df_reuse['Area New (m^2)'].sum() if not df_reuse.empty and 'Area New (m^2)' in df_reuse.columns else 0.0) + (df_rk['Area New (m^2)'].sum() if not df_rk.empty and 'Area New (m^2)' in df_rk.columns else 0.0)
    reuse_area_old = (df_reuse['Area Old (m^2)'].sum() if not df_reuse.empty and 'Area Old (m^2)' in df_reuse.columns else 0.0) + (df_rk['Area Old (m^2)'].sum() if not df_rk.empty and 'Area Old (m^2)' in df_rk.columns else 0.0)

    df_summary = pd.DataFrame([
        ["Total Material List Panels", total_new_count, round(total_new_area,2), None],
        ["  Reused", reuse_count, round(reuse_area_new,2), round(reuse_area_old,2)],
        ["  Modified", len(df_modify), round(df_modify['Area New'].sum(),2) if 'Area New' in df_modify.columns else 0.0, round(df_modify['Area Old'].sum(),2) if 'Area Old' in df_modify.columns else 0.0],
        ["  New", len(df_none), round(df_none['Area m^2'].sum(),2) if not df_none.empty else 0.0, None],
        ["", "", "", ""],
        ["Total INV Panels", total_old_count, None, round(total_old_area,2)],
        ["  Used for Reuse", reuse_count, round(reuse_area_new,2), round(reuse_area_old,2)],
        ["  Used for Modify", len(df_modify), round(df_modify['Area New'].sum(),2) if 'Area New' in df_modify.columns else 0.0, round(df_modify['Area Old'].sum(),2) if 'Area Old' in df_modify.columns else 0.0],
        ["  Balance (Unused Stock)", len(df_unused), None, round(df_unused['Area m^2'].sum(),2) if not df_unused.empty else 0.0]
    ], columns=["Category","Quantity","Material List Area(m²)","INV Area(m²)"])

    # --- NEW: Build Flat/Location breakdown (alphabetical) ---
    try:
        # Combine all reuse (REUSE + RK REUSE) for AS-IT-IS area
        df_all_reuse = pd.concat([df_reuse, df_rk], ignore_index=True) if (not df_reuse.empty or not df_rk.empty) else pd.DataFrame(columns=new_headers + old_headers + tail_headers_reuse)

        # group by New Flat
        reuse_group = df_all_reuse.groupby("New Flat")["Area New (m^2)"].sum() if "New Flat" in df_all_reuse.columns else pd.Series(dtype=float)
        modify_group = df_modify.groupby("New Flat")["Area New"].sum() if "New Flat" in df_modify.columns else pd.Series(dtype=float)
        new_group = df_none.groupby("New Flat")["Area m^2"].sum() if "New Flat" in df_none.columns else pd.Series(dtype=float)

        flats = sorted(set(list(reuse_group.index) + list(modify_group.index) + list(new_group.index)))

        loc_rows = []
        for i, fl in enumerate(flats, start=1):
            asi_area = float(reuse_group.get(fl, 0.0)) if not reuse_group.empty else 0.0
            mod_area = float(modify_group.get(fl, 0.0)) if not modify_group.empty else 0.0
            new_area = float(new_group.get(fl, 0.0)) if not new_group.empty else 0.0
            subtotal = asi_area + mod_area + new_area
            loc_rows.append([i, fl, round(asi_area,2), round(mod_area,2), round(new_area,2), round(subtotal,2)])

        total_sub = sum([r[5] for r in loc_rows]) if loc_rows else 0.0
        # Append Total row
        loc_rows.append(["", "Total", "", "", "", round(total_sub,2)])
        # Append Percentage row (percent of total for each column)
        perc_asi = []
        perc_mod = []
        perc_new = []
        for r in loc_rows[:-1]:
            if total_sub > 0:
                perc_asi.append(round((r[2] / total_sub) * 100, 2))
                perc_mod.append(round((r[3] / total_sub) * 100, 2))
                perc_new.append(round((r[4] / total_sub) * 100, 2))
            else:
                perc_asi.append(0.0)
                perc_mod.append(0.0)
                perc_new.append(0.0)
        # build percentage row as a label plus percentages concatenated (for clarity)
        # We'll place percentage for each category in separate columns beneath Sub-Total row
        # For simplicity, create a single Percentage summary cell per category
        if total_sub > 0:
            total_perc_asi = round((sum([r[2] for r in loc_rows[:-1]]) / total_sub) * 100, 2)
            total_perc_mod = round((sum([r[3] for r in loc_rows[:-1]]) / total_sub) * 100, 2)
            total_perc_new = round((sum([r[4] for r in loc_rows[:-1]]) / total_sub) * 100, 2)
        else:
            total_perc_asi = total_perc_mod = total_perc_new = 0.0

        # prepare DataFrame
        df_location = pd.DataFrame(loc_rows, columns=["Sr. No.", "Location", "AS-IT-IS Area", "MODIFY Area", "NEW Area", "Sub-Total"])
        # Add a blank row then a percentage summary row for neatness
        perc_row = ["", "Percentage", f"{total_perc_asi}%", f"{total_perc_mod}%", f"{total_perc_new}%", "100%"]
        # We'll append the percentage row as the last row in df_location
        df_location = pd.concat([df_location, pd.DataFrame([perc_row], columns=df_location.columns)], ignore_index=True)
    except Exception as e:
        df_location = pd.DataFrame(columns=["Sr. No.", "Location", "AS-IT-IS Area", "MODIFY Area", "NEW Area", "Sub-Total"])
        print(f"(Location summary generation failed: {e})")

    # Write all sheets with INFO as first sheet
    with pd.ExcelWriter(out_path, engine="openpyxl") as xw:
        # Create INFO sheet first
        info_data = {"": ["Old = Inventory List", "New = Material List"]}
        df_info = pd.DataFrame(info_data)
        df_info.to_excel(xw, sheet_name="INFO", index=False)
        
        # MERGED next
        df_merged.to_excel(xw, sheet_name="MERGED", index=False)
        df_all_reuse.to_excel(xw, sheet_name="REUSED", index=False)
        df_modify.to_excel(xw, sheet_name="MODIFY", index=False)
        df_unused.to_excel(xw, sheet_name="UNUSED STOCK", index=False)
        # Write summary and location side-by-side in SUMMARY sheet
        df_summary.to_excel(xw, sheet_name="SUMMARY", index=False, startrow=0, startcol=0)
        # compute startcol for location block (leave 2-column gap)
        startcol = df_summary.shape[1] + 2
        try:
            # pandas supports startcol parameter for to_excel
            df_location.to_excel(xw, sheet_name="SUMMARY", index=False, startrow=0, startcol=startcol)
        except Exception:
            # fallback: write in a new sheet if writing to same sheet fails
            df_location.to_excel(xw, sheet_name="LOCATION SUMMARY", index=False)
        df_none.to_excel(xw, sheet_name="NEW", index=False)
        df_scrap.to_excel(xw, sheet_name="SCRAP_POOL", index=False)

    # --- Copy highlighted "New" and "Old" sheets into output file using captured indices ---
    try:
        from openpyxl import load_workbook
        from openpyxl.styles import PatternFill
        # NEW imports for formatting
        from openpyxl.styles import Border, Side, Alignment
        from openpyxl.utils.exceptions import InvalidFileException
        import zipfile, io, tempfile, shutil

        green = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
        yellow = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")

        from io import BytesIO

        def safe_load_workbook(path):
            for attempt in range(3):
                try:
                    with open(path, "rb") as f:
                        data = f.read()
                    return load_workbook(BytesIO(data), data_only=True)
                except (InvalidFileException, KeyError, zipfile.BadZipFile, OSError) as e:
                    if attempt < 2:
                        time.sleep(1.5)
                    else:
                        raise e

        wb_in = safe_load_workbook(in_path)
        wb_out = safe_load_workbook(out_path)
        
        # Format INFO sheet with big bold font
        ws_info = wb_out["INFO"]
        from openpyxl.styles import Font
        
        # Clear default columns and format cells
        ws_info.delete_cols(1)  # Remove the default empty column
        
        # Add text in cells A2 and A3
        ws_info.cell(2, 1, "Old = Inventory List")
        ws_info.cell(3, 1, "New = Material List")
        
        # Format with big bold font
        bold_font = Font(name='Arial', size=18, bold=True)
        ws_info.cell(2, 1).font = bold_font
        ws_info.cell(3, 1).font = bold_font
        
        # Adjust column width
        ws_info.column_dimensions['A'].width = 30
        
        # Add LEGENDS
        ws_info.cell(5, 1, "LEGENDS")
        ws_info.cell(6, 1, "REUSED").fill = green
        ws_info.cell(7, 1, "MODIFY").fill = yellow
        ws_info.cell(8, 1, "NEW")
        
        # Format legend with borders
        thin = Side(border_style='thin', color="000000")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        for r in range(5, 9):
            ws_info.cell(r, 1).border = border
            ws_info.cell(r, 1).font = Font(name='Arial', size=11, bold=True)

        # Copy "New" sheet and apply highlights using the captured new-row indices
        if new_sheet in wb_in.sheetnames:
            ws_in = wb_in[new_sheet]
            out_name = "New (Highlighted)"
            if out_name in wb_out.sheetnames:
                std = wb_out[out_name]
                wb_out.remove(std)
            ws_out = wb_out.create_sheet(out_name)
            for r_idx, row in enumerate(ws_in.iter_rows(values_only=False), start=1):
                for c_idx, cell in enumerate(row, start=1):
                    ws_out.cell(r_idx, c_idx, cell.value)
                if r_idx > 1:
                    new_df_index = r_idx - 2
                    if new_df_index in reuse_new_indices or new_df_index in rk_new_indices:
                        for c in ws_out[r_idx]:
                            c.fill = green
                    elif new_df_index in modify_new_indices:
                        for c in ws_out[r_idx]:
                            c.fill = yellow
            
            # Add legend at column R, row 3
            ws_out.cell(3, 18, "LEGENDS")
            ws_out.cell(4, 18, "REUSED").fill = green
            ws_out.cell(5, 18, "MODIFY").fill = yellow
            ws_out.cell(6, 18, "NEW")
            
            # Apply border to legend cells
            thin = Side(border_style='thin', color="000000")
            border = Border(left=thin, right=thin, top=thin, bottom=thin)
            for r in range(3, 7):
                ws_out.cell(r, 18).border = border

        # Copy "Old" sheet and highlight rows used (used_old list aligns to old.reset_index())
        if old_sheet in wb_in.sheetnames:
            ws_in2 = wb_in[old_sheet]
            out_name2 = "Old (Highlighted)"
            if out_name2 in wb_out.sheetnames:
                std2 = wb_out[out_name2]
                wb_out.remove(std2)
            ws_out2 = wb_out.create_sheet(out_name2)
            for r_idx, row in enumerate(ws_in2.iter_rows(values_only=False), start=1):
                for c_idx, cell in enumerate(row, start=1):
                    ws_out2.cell(r_idx, c_idx, cell.value)
                if r_idx > 1:
                    old_df_index = r_idx - 2
                    if old_df_index in reuse_old_indices or old_df_index in rk_old_indices:
                        for c in ws_out2[r_idx]:
                            c.fill = green
                    elif old_df_index in modify_old_indices:
                        for c in ws_out2[r_idx]:
                            c.fill = yellow
            
            # Add legend at column R, row 3
            ws_out2.cell(3, 18, "LEGENDS")
            ws_out2.cell(4, 18, "REUSED").fill = green
            ws_out2.cell(5, 18, "MODIFY").fill = yellow
            ws_out2.cell(6, 18, "NEW")
            
            # Apply border to legend cells
            thin = Side(border_style='thin', color="000000")
            border = Border(left=thin, right=thin, top=thin, bottom=thin)
            for r in range(3, 7):
                ws_out2.cell(r, 18).border = border

        # --- NEW: Apply thin borders + center/middle alignment to ALL sheets in wb_out ---
        thin = Side(border_style='thin', color="000000")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        align = Alignment(horizontal='center', vertical='center', wrap_text=False)

        for ws in wb_out.worksheets:
            # Determine actual data range by finding last column with header
            max_r = ws.max_row or 1
            # Find last column with data in first row (header row)
            last_data_col = 1
            for c in range(1, ws.max_column + 1):
                if ws.cell(1, c).value is not None and str(ws.cell(1, c).value).strip() != "":
                    last_data_col = c
            
            # Apply formatting only to cells within data range
            for r in range(1, max_r + 1):
                for c in range(1, last_data_col + 1):
                    cell = ws.cell(row=r, column=c)
                    cell.alignment = align
                    cell.border = border

        wb_out.save(out_path)

    except Exception as e:
        print(f"(Highlight copy skipped: {e})")

    update_progress(100, f"Done in {time.time()-t0:.1f}s → {out_path}")
    print(f"Done in {time.time()-t0:.2f}s → {out_path}")

def main():
    """
    Main entry point for command-line execution.
    
    Usage:
        python reuse_modify.py <input.xlsx> [output.xlsx] [tolerance_mm] [cut_mode]
    
    Args (command line):
        input.xlsx: Required - Input Excel file with "New" and "Old" sheets
        output.xlsx: Optional - Output file path (default: reuse_modify_output_location_summary.xlsx)
        tolerance_mm: Optional - Tolerance in mm for modify operations (default: 10)
        cut_mode: Optional - 'Length', 'Width', or 'Both' (default: 'Both')
    """
    if len(sys.argv) < 2:
        print("Usage: python reuse_modify.py <input.xlsx> [output.xlsx] [tolerance_mm] [cut_mode]")
        print("\nExample:")
        print("  python reuse_modify.py input.xlsx output.xlsx 10 Both")
        sys.exit(1)
    
    in_path = sys.argv[1]
    out_path = sys.argv[2] if len(sys.argv) > 2 else "reuse_modify_output_location_summary.xlsx"
    
    try:
        tol = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    except ValueError:
        print(f"Warning: Invalid tolerance value '{sys.argv[3]}', using default 10mm")
        tol = 10
    
    cut_mode = sys.argv[4] if len(sys.argv) > 4 else 'Both'
    if cut_mode not in ['Length', 'Width', 'Both']:
        print(f"Warning: Invalid cut_mode '{cut_mode}', using default 'Both'")
        cut_mode = 'Both'
    
    operation_mode = sys.argv[5] if len(sys.argv) > 5 else 'Both'
    if operation_mode not in ['Both', 'REUSE Only', 'MODIFY Only']:
        print(f"Warning: Invalid operation_mode '{operation_mode}', using default 'Both'")
        operation_mode = 'Both'
    
    try:
        process_excel(in_path, out_path, tolerance=tol, cut_mode=cut_mode, operation_mode=operation_mode)
    except FileNotFoundError:
        print(f"Error: Input file not found: {in_path}")
        sys.exit(1)
    except Exception as e:
        print(f"Error processing file: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
