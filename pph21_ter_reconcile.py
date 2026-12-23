import csv
import json
import math
import sys
import argparse
from datetime import datetime, timezone

CHECKOUT_URL = "https://forgaming.gumroad.com/l/imcpxc"
CONTACT_EMAIL = "arthurdubois.work@gmail.com"

PTKP_MAP = {
    "TK/0": (54000000, "A"),
    "TK/1": (58500000, "A"),
    "K/0":  (58500000, "A"),
    "TK/2": (63000000, "B"),
    "TK/3": (67500000, "B"),
    "K/1":  (63000000, "B"),
    "K/2":  (67500000, "B"),
    "K/3":  (72000000, "C"),
}

TER_TABLES = {
    "A": [
        (5400000, 0.0), (5650000, 0.0025), (5950000, 0.005), (6300000, 0.0075),
        (6750000, 0.01), (7500000, 0.0125), (8550000, 0.015), (9650000, 0.0175),
        (10050000, 0.02), (10350000, 0.0225), (10700000, 0.025), (11050000, 0.03),
        (11600000, 0.035), (12500000, 0.04), (13750000, 0.05), (15100000, 0.06),
        (16950000, 0.07), (19750000, 0.08), (24150000, 0.09), (26450000, 0.10),
        (28000000, 0.11), (30050000, 0.12), (32400000, 0.13), (35400000, 0.14),
        (39100000, 0.15), (43850000, 0.16), (47800000, 0.17), (51400000, 0.18),
        (56300000, 0.19), (62200000, 0.20), (68600000, 0.21), (77500000, 0.22),
        (89000000, 0.23), (103000000, 0.24), (125000000, 0.25), (157000000, 0.26),
        (206000000, 0.27), (337000000, 0.28), (454000000, 0.29), (550000000, 0.30),
        (695000000, 0.31), (910000000, 0.32), (1400000000, 0.33), (math.inf, 0.34),
    ],
    "B": [
        (6200000, 0.0), (6500000, 0.0025), (6850000, 0.005), (7300000, 0.0075),
        (9200000, 0.01), (10750000, 0.015), (11250000, 0.02), (11600000, 0.025),
        (12600000, 0.03), (13600000, 0.04), (14950000, 0.05), (16400000, 0.06),
        (18450000, 0.07), (21850000, 0.08), (26000000, 0.09), (27700000, 0.10),
        (29350000, 0.11), (31450000, 0.12), (33950000, 0.13), (37100000, 0.14),
        (41100000, 0.15), (45800000, 0.16), (49500000, 0.17), (53800000, 0.18),
        (58500000, 0.19), (64000000, 0.20), (71000000, 0.21), (80000000, 0.22),
        (93000000, 0.23), (109000000, 0.24), (129000000, 0.25), (163000000, 0.26),
        (211000000, 0.27), (374000000, 0.28), (459000000, 0.29), (555000000, 0.30),
        (704000000, 0.31), (957000000, 0.32), (1405000000, 0.33), (math.inf, 0.34),
    ],
    "C": [
        (6600000, 0.0), (6950000, 0.0025), (7350000, 0.005), (7800000, 0.0075),
        (8850000, 0.01), (9800000, 0.0125), (10950000, 0.015), (11200000, 0.0175),
        (12050000, 0.02), (12950000, 0.03), (14150000, 0.04), (15550000, 0.05),
        (17050000, 0.06), (19500000, 0.07), (22700000, 0.08), (26600000, 0.09),
        (28100000, 0.10), (30100000, 0.11), (32600000, 0.12), (35400000, 0.13),
        (38900000, 0.14), (43000000, 0.15), (47400000, 0.16), (51200000, 0.17),
        (55800000, 0.18), (60400000, 0.19), (66700000, 0.20), (74500000, 0.21),
        (83200000, 0.22), (95600000, 0.23), (110000000, 0.24), (134000000, 0.25),
        (169000000, 0.26), (221000000, 0.27), (390000000, 0.28), (463000000, 0.29),
        (561000000, 0.30), (709000000, 0.31), (965000000, 0.32), (1419000000, 0.33),
        (math.inf, 0.34),
    ],
}

def get_ter_rate(cat, gross):
    for cap, rate in TER_TABLES[cat]:
        if gross <= cap:
            return rate
    return 0.34

def calc_pasal17(pkp):
    if pkp <= 0:
        return 0
    tiers = [
        (60000000, 0.05),
        (250000000, 0.15),
        (500000000, 0.25),
        (5000000000, 0.30),
        (math.inf, 0.35),
    ]
    tax = 0.0
    prev = 0.0
    for cap, rate in tiers:
        if pkp > prev:
            tax += (min(pkp, cap) - prev) * rate
            prev = cap
        else:
            break
    return int(math.floor(tax))

def reconcile_employee(ptkp_code, monthly_gross, thr_bonus=0, months=12, pension_annual=0, ter_jan_nov=None):
    ptkp, cat = PTKP_MAP[ptkp_code.upper()]
    annual_gross = monthly_gross * months + thr_bonus
    biaya_jab = min(annual_gross * 0.05, 500000 * months)
    neto = max(0, annual_gross - biaya_jab - pension_annual)
    pkp = int(math.floor(max(0, neto - ptkp) / 1000.0) * 1000)
    pph17_annual = calc_pasal17(pkp)

    if ter_jan_nov is None:
        if months <= 1:
            ter_jan_nov = 0
        else:
            pre_dec = months - 1
            reg_months = max(0, pre_dec - 1)
            reg_rate = get_ter_rate(cat, monthly_gross)
            thr_month_gross = monthly_gross + thr_bonus
            thr_rate = get_ter_rate(cat, thr_month_gross)
            ter_jan_nov = int(round(monthly_gross * reg_rate * reg_months + (thr_month_gross * thr_rate if pre_dec >= 1 else 0)))

    dec_due = pph17_annual - ter_jan_nov
    return {
        "ptkp_status": ptkp_code.upper(),
        "ter_category": cat,
        "annual_gross_idr": int(annual_gross),
        "biaya_jabatan_idr": int(biaya_jab),
        "neto_annual_idr": int(neto),
        "ptkp_idr": int(ptkp),
        "pkp_idr": int(pkp),
        "pph21_pasal17_annual_idr": int(pph17_annual),
        "ter_jan_nov_idr": int(ter_jan_nov),
        "pph21_december_trueup_idr": int(dec_due),
        "status": "LEBIH_BAYAR_REFUND" if dec_due < 0 else "KURANG_BAYAR_DESEMBER"
    }

def main():
    parser = argparse.ArgumentParser(description="Indonesian December PPh 21 TER vs Pasal 17 Reconciler (PP 58/2023 & PMK 168/2023)")
    parser.add_argument("--ptkp", default="TK/0", help="PTKP status (TK/0..TK/3, K/0..K/3)")
    parser.add_argument("--gross", type=float, default=15000000, help="Monthly gross salary (IDR)")
    parser.add_argument("--thr", type=float, default=15000000, help="Annual THR/Bonus (IDR)")
    parser.add_argument("--months", type=int, default=12, help="Months worked in 2026 (1-12)")
    parser.add_argument("--pension", type=float, default=3600000, help="Annual employee JHT/pension deduction (IDR)")
    parser.add_argument("--paid-jannov", type=int, default=None, help="Actual Jan-Nov TER withheld (IDR)")
    parser.add_argument("--csv-out", default=r"C:\scouting\pph21-ter-2026-capture-test\samples\sample_pph21_dec2026.csv")
    args = parser.parse_args()

    res = reconcile_employee(args.ptkp, args.gross, args.thr, args.months, args.pension, args.paid_jannov)
    with open(args.csv_out, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(res.keys()))
        writer.writeheader()
        writer.writerow(res)

    print("=" * 76)
    print(f"PPH 21 DESEMBER 2026 TRUE-UP (PP 58/2023 & PMK 168/2023) | {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    print(f"Status PTKP: {res['ptkp_status']} (TER Kategori {res['ter_category']}) | Bruto Setahun: Rp {res['annual_gross_idr']:,}")
    print(f"PPh 21 Setahun (Pasal 17): Rp {res['pph21_pasal17_annual_idr']:,} | TER Jan-Nov: Rp {res['ter_jan_nov_idr']:,}")
    print(f"SELISIH DESEMBER 2026: Rp {res['pph21_december_trueup_idr']:,} [{res['status']}]")
    print(f"Batch Multi-Employee CSV + CI YAML + Lookup Tables ($29): {CHECKOUT_URL}")
    print(f"QRIS / Bank BCA / Integrator Support: {CONTACT_EMAIL}")
    print("=" * 76)

if __name__ == "__main__":
    main()


