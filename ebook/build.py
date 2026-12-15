"""Build the ebook: compute every number, draw every chart, fill the template.

Usage:  python3 build.py            -> writes build/book.html
        node render.js              -> writes the PDF (two passes for TOC page numbers)
"""
import json
import re
from pathlib import Path

import charts as C

HERE = Path(__file__).parent
OUT = HERE / "build"
OUT.mkdir(exist_ok=True)

# --------------------------------------------------------------------------- BOMs
# (category, component, specification / notes, qty, unit USD) -- est. US street, Dec 2026
CATS = ["GPU", "Compute", "Storage", "Power & UPS", "Network", "Enclosure & misc"]

BOMS = {
    "Starter": [
        ("GPU", "NVIDIA GeForce RTX 3090 24 GB (used, tested)", "936 GB/s; 350 W. Upgrade path: RTX 5090 32 GB (+$1,550)", 1, 850),
        ("Compute", "AMD Ryzen 9 9900X (12-core)", "AM5; low idle power; integrated graphics for console", 1, 380),
        ("Compute", "X870 / B650E ATX motherboard", "PCIe 5.0 x16 slot, 2.5 GbE, 4 DIMM slots", 1, 250),
        ("Compute", "64 GB DDR5-6000 (2 × 32 GB)", "Leaves 2 slots free for 128 GB later", 1, 350),
        ("Compute", "Tower air cooler (dual fan)", "Quiet; no pump to fail", 1, 60),
        ("Storage", "2 TB NVMe Gen4 SSD", "OS + model files (fast model loads)", 1, 150),
        ("Storage", "8 TB NAS-grade HDD", "Mirrored pair (ZFS/mdadm) for documents & backups", 2, 170),
        ("Power & UPS", "1000 W 80 PLUS Gold PSU (ATX 3.1)", "Native 12V-2x6 GPU connector", 1, 160),
        ("Power & UPS", "1500 VA line-interactive UPS, pure sine", "USB/NIC for automatic clean shutdown", 1, 250),
        ("Network", "Firewall mini-PC (4 × 2.5 GbE) for OPNsense", "VLANs, VPN, IDS", 1, 250),
        ("Network", "8-port 2.5 GbE managed switch", "802.1Q VLAN support", 1, 120),
        ("Enclosure & misc", "High-airflow mid-tower case", "Mesh front, 3+ intake fans", 1, 120),
        ("Enclosure & misc", "Extra 140 mm fans", "Positive pressure, dust filters", 2, 20),
        ("Enclosure & misc", "Cables, labels, thermal paste, surge strip", "", 1, 50),
    ],
    "Professional": [
        ("GPU", "NVIDIA GeForce RTX 5090 32 GB", "1,792 GB/s; 575 W (power-limit to ~450 W); 2-slot cards preferred", 2, 2400),
        ("Compute", "AMD Threadripper 9960X (24-core)", "TRX50; 48+ PCIe 5.0 lanes -> both GPUs at x16", 1, 1500),
        ("Compute", "TRX50 workstation motherboard", "Two x16 slots with 3-slot spacing, IPMI preferred, 10 GbE", 1, 850),
        ("Compute", "128 GB DDR5 ECC RDIMM (4 × 32 GB)", "ECC: silent memory errors corrupt data", 1, 1000),
        ("Compute", "TR5 / sTR5 CPU cooler (4U-compatible)", "", 1, 130),
        ("Storage", "4 TB NVMe Gen4 SSD (mirror pair)", "OS, models, vector DB", 2, 280),
        ("Storage", "TrueNAS storage node (2U, 4 × 12 TB HDD)", "RAIDZ1 ~33 TB usable; snapshots; backup target", 1, 1500),
        ("Power & UPS", "1600 W 80 PLUS Titanium PSU", "Dual 12V-2x6; ATX 3.1", 1, 450),
        ("Power & UPS", "3 kVA rackmount UPS, pure sine", "~10 min runtime at 1.5 kW; network card", 1, 1300),
        ("Power & UPS", "Metered rack PDU", "See real draw per outlet", 1, 150),
        ("Network", "10 GbE managed switch (8-12 port)", "SFP+/RJ45 mix; VLANs", 1, 450),
        ("Network", "Firewall appliance (OPNsense, 4 × 2.5/10 GbE)", "", 1, 450),
        ("Network", "Wi-Fi 6E/7 access point (VLAN-aware)", "Separate SSIDs per VLAN", 1, 180),
        ("Enclosure & misc", "4U GPU-capable rackmount chassis + rails", "8 x 120 mm fan positions, EATX", 1, 350),
        ("Enclosure & misc", "18U enclosed server rack (lockable)", "Perforated doors, 600 x 1000 mm", 1, 500),
        ("Enclosure & misc", "Patch panel, Cat6A, labels, velcro", "", 1, 150),
    ],
    "Business": [
        ("GPU", "NVIDIA RTX PRO 6000 Blackwell Max-Q 96 GB", "1,792 GB/s; 300 W blower; ECC VRAM; room for 4", 2, 8500),
        ("Compute", "4U GPU server barebone (AMD SP5)", "4 double-width slots, redundant PSUs, IPMI/BMC", 1, 4500),
        ("Compute", "AMD EPYC 9355P (32-core)", "128 PCIe 5.0 lanes; 12 memory channels", 1, 3000),
        ("Compute", "384 GB DDR5-6400 ECC RDIMM (12 × 32 GB)", "One DIMM per channel for full bandwidth", 1, 3600),
        ("Storage", "3.84 TB enterprise NVMe (U.2/E1.S)", "Power-loss protection; 1+ DWPD", 4, 650),
        ("Storage", "TrueNAS server (8 × 16 TB, RAIDZ2)", "~85 TB usable; 10/25 GbE", 1, 4000),
        ("Power & UPS", "5 kVA online double-conversion UPS + rails", "Zero transfer time; extended battery option", 1, 3000),
        ("Power & UPS", "Switched/metered rack PDU", "A + B feeds for redundant PSUs", 2, 500),
        ("Power & UPS", "Dedicated 240 V / 30 A circuit (licensed electrician)", "Permit + install; varies by region", 1, 1200),
        ("Network", "25 GbE switch (SFP28)", "Server + NAS on 25 GbE, users on 1/2.5 GbE", 1, 1500),
        ("Network", "Firewall appliance (HA-capable)", "", 1, 1200),
        ("Enclosure & misc", "42U server rack (1070 mm deep)", "", 1, 1000),
        ("Enclosure & misc", "Environmental sensors (temp/humidity/water)", "Alerts before hardware suffers", 1, 200),
        ("Enclosure & misc", "Cabling, DAC/fiber, patch panels", "", 1, 400),
    ],
}
TIER_DESC = {
    "Starter": "1–10 users · 8B–32B models · one GPU · desk-side tower",
    "Professional": "10–50 users · up to 70B dense / 120B MoE models · two GPUs · 18U rack",
    "Business": "50–200 users · 120B–235B models, many concurrent agents · 42U rack",
}
VRAM = {"Starter": 24, "Professional": 64, "Business": 192}
POWER = {  # idle, typical average, peak  (watts, whole rack incl. network/NAS)
    "Starter": (90, 250, 650),
    "Professional": (220, 600, 1700),
    "Business": (450, 1400, 2600),
}


def total(tier):
    return sum(q * p for *_, q, p in BOMS[tier])


def by_cat(tier):
    return [sum(q * p for c, *_, q, p in BOMS[tier] if c == cat) for cat in CATS]


def money(v):
    return f"${v:,.0f}"


def bom_table(tier):
    rows = []
    for cat, item, spec, q, p in BOMS[tier]:
        rows.append(f"<tr><td class='cat'>{cat}</td><td><b>{item}</b>"
                    f"{'<div class=spec>' + spec + '</div>' if spec else ''}</td>"
                    f"<td class='num'>{q}</td><td class='num'>{money(p)}</td><td class='num'>{money(q * p)}</td></tr>")
    sub = by_cat(tier)
    t = total(tier)
    rows.append(f"<tr class='total'><td colspan='4'>Estimated total (before tax & shipping)</td><td class='num'>{money(t)}</td></tr>")
    gpu_share = sub[0] / t * 100
    return ("<table class='bom'><thead><tr><th>Category</th><th>Component &amp; specification</th>"
            "<th class='num'>Qty</th><th class='num'>Unit</th><th class='num'>Line</th></tr></thead><tbody>"
            + "".join(rows) + "</tbody></table>"
            + f"<p class='caption'>GPU share of budget: {gpu_share:.0f}%. Prices are estimated US street prices, December 2026.</p>")


# --------------------------------------------------------------------------- sizing math
def vram_gb(params_b, bits, overhead_gb):
    return params_b * bits / 8 * 1.05 + overhead_gb


MODELS = [  # label, params (B), overhead for runtime + ~8k-ctx KV cache (GB)
    ("8B dense", 8, 1.5), ("14B dense", 14, 2), ("32B dense", 32, 3),
    ("70B dense", 70, 5), ("120B MoE (gpt-oss)", 117, 5), ("235B MoE (Qwen3)", 235, 8),
]
Q4 = [round(vram_gb(p, 4.6, o), 1) for _, p, o in MODELS]
Q8 = [round(vram_gb(p, 8.5, o), 1) for _, p, o in MODELS]

HW = [  # name, memory GB, bandwidth GB/s, watts, price
    ("RTX 5090 (32 GB)", 32, 1792, 575, "$2,000 MSRP / ~$2,400 street"),
    ("RTX PRO 6000 Blackwell (96 GB)", 96, 1792, 600, "~$8,500 (Max-Q 300 W same price)"),
    ("RTX 4090 (24 GB)", 24, 1008, 450, "~$1,800 used"),
    ("RTX 3090 (24 GB)", 24, 936, 350, "~$750–900 used"),
    ("Apple M3 Ultra (up to 512 GB)", 512, 819, 270, "$4,000–9,500 (Mac Studio)"),
    ("AMD Radeon AI PRO R9700 (32 GB)", 32, 640, 300, "~$1,300"),
    ("NVIDIA DGX Spark (128 GB)", 128, 273, 240, "~$4,000"),
    ("AMD Ryzen AI Max+ 395 (128 GB)", 128, 256, 140, "~$2,000 (mini-PC)"),
]
MODEL32_Q4_GB = 32 * 4.6 / 8 * 1.05  # bytes read per token, single stream
TPS = [(n, round(bw / MODEL32_Q4_GB * 0.6)) for n, _, bw, *_ in HW]

# --------------------------------------------------------------------------- power
RATES = [0.12, 0.17, 0.30]


def kwh_month(w):
    return w / 1000 * 730


def elec_cost(w, rate, cooling=1.0):
    return kwh_month(w) * rate * cooling


# --------------------------------------------------------------------------- TCO (Professional tier, 25 users)
CAPEX = total("Professional")
E_MONTH = elec_cost(POWER["Professional"][1], 0.17, 1.30)  # +30% for cooling the room
OPEX = {
    "Electricity incl. cooling overhead": E_MONTH,
    "Hardware reserve (5% of capex / yr)": CAPEX * 0.05 / 12,
    "Admin time (4 h / month @ $75/h)": 300.0,
    "Business internet upgrade / static IP": 30.0,
}
OPEX_M = sum(OPEX.values())
ALT = {
    "SaaS AI seats (25 × $30)": 25 * 30,
    "Cloud GPU rental (2 GPUs, 24/7)": 2 * 0.85 * 730,
    "Pay-per-token API (heavy use)": 1500,
}
MONTHS = list(range(0, 37))
home_curve = [CAPEX + OPEX_M * m for m in MONTHS]
alt_curves = [(k, [v * m for m in MONTHS]) for k, v in ALT.items()]


def breakeven(alt_month):
    if alt_month <= OPEX_M:
        return None
    return CAPEX / (alt_month - OPEX_M)


# --------------------------------------------------------------------------- fill template
def table_hw():
    rows = "".join(
        f"<tr><td><b>{n}</b></td><td class='num'>{m} GB</td><td class='num'>{bw:,} GB/s</td>"
        f"<td class='num'>{w} W</td><td>{p}</td><td class='num'>{t}</td></tr>"
        for (n, m, bw, w, p), (_, t) in zip(HW, TPS))
    return ("<table><thead><tr><th>Accelerator</th><th class='num'>Memory</th><th class='num'>Bandwidth</th>"
            "<th class='num'>Power</th><th>Approx. price</th><th class='num'>Est. tok/s*</th></tr></thead><tbody>"
            + rows + "</tbody></table>")


def table_vram():
    rows = "".join(f"<tr><td>{lab}</td><td class='num'>{p}B</td><td class='num'>{q4} GB</td><td class='num'>{q8} GB</td>"
                   f"<td class='num'>{round(p * 2 * 1.05 + o)} GB</td></tr>"
                   for (lab, p, o), q4, q8 in zip(MODELS, Q4, Q8))
    return ("<table><thead><tr><th>Model class</th><th class='num'>Params</th><th class='num'>4-bit (Q4_K_M)</th>"
            "<th class='num'>8-bit (Q8_0)</th><th class='num'>16-bit (FP16/BF16)</th></tr></thead><tbody>" + rows + "</tbody></table>")


def table_power():
    rows = []
    for t, (idle, avg, peak) in POWER.items():
        costs = " ".join(f"<td class='num'>{money(elec_cost(avg, r))}</td>" for r in RATES)
        rows.append(f"<tr><td><b>{t}</b></td><td class='num'>{idle} W</td><td class='num'>{avg} W</td><td class='num'>{peak:,} W</td>"
                    f"<td class='num'>{peak * 3.412:,.0f}</td><td class='num'>{kwh_month(avg):,.0f}</td>{costs}</tr>")
    return ("<table><thead><tr><th>Tier</th><th class='num'>Idle</th><th class='num'>Typical avg</th><th class='num'>Peak</th>"
            "<th class='num'>Peak heat BTU/h</th><th class='num'>kWh / month</th>"
            + "".join(f"<th class='num'>@ ${r:.2f}/kWh</th>" for r in RATES) + "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>")


def table_tco():
    rows = [f"<tr><td>Up-front hardware (Professional BOM)</td><td class='num'>{money(CAPEX)}</td><td class='num'>—</td></tr>"]
    for k, v in OPEX.items():
        rows.append(f"<tr><td>{k}</td><td class='num'>—</td><td class='num'>{money(v)}</td></tr>")
    rows.append(f"<tr class='total'><td>Total</td><td class='num'>{money(CAPEX)}</td><td class='num'>{money(OPEX_M)} / mo</td></tr>")
    return "<table><thead><tr><th>Cost line</th><th class='num'>One-time</th><th class='num'>Monthly</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>"


def table_breakeven():
    rows = []
    for k, v in ALT.items():
        be = breakeven(v)
        t36 = v * 36
        rows.append(f"<tr><td>{k}</td><td class='num'>{money(v)}</td><td class='num'>{money(t36)}</td>"
                    f"<td class='num'>{'%.0f months' % be if be and be <= 120 else 'not within 10 yrs'}</td></tr>")
    rows.append(f"<tr class='total'><td>Your own Professional build</td><td class='num'>{money(OPEX_M)} + capex</td>"
                f"<td class='num'>{money(home_curve[36])}</td><td class='num'>—</td></tr>")
    return ("<table><thead><tr><th>Alternative</th><th class='num'>Monthly</th><th class='num'>36-month total</th>"
            "<th class='num'>Home build breaks even after</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>")


def main(pages=None):
    tiers = list(BOMS)
    V = {
        "T_STARTER": money(total("Starter")), "T_PRO": money(total("Professional")), "T_BIZ": money(total("Business")),
        "BOM_STARTER": bom_table("Starter"), "BOM_PRO": bom_table("Professional"), "BOM_BIZ": bom_table("Business"),
        "OPEX_M": money(OPEX_M), "E_MONTH": money(E_MONTH), "HOME36": money(home_curve[36]),
        "BE_API": f"{breakeven(ALT['Pay-per-token API (heavy use)']):.0f}",
        "BE_GPU": f"{breakeven(ALT['Cloud GPU rental (2 GPUs, 24/7)']):.0f}",
        "BE_SAAS": f"{breakeven(ALT['SaaS AI seats (25 × $30)']):.0f}",
        "TABLE_HW": table_hw(), "TABLE_VRAM": table_vram(), "TABLE_POWER": table_power(),
        "TABLE_TCO": table_tco(), "TABLE_BE": table_breakeven(),
        "TPS_5090": str(dict(TPS)["RTX 5090 (32 GB)"]), "TPS_SPARK": str(dict(TPS)["NVIDIA DGX Spark (128 GB)"]),
        "CHART_VRAM": C.grouped_hbar([m[0] for m in MODELS], [("4-bit quantized", Q4), ("8-bit quantized", Q8)],
                                     "Memory needed per model size", lambda v: f"{v:,.0f} GB",
                                     refs=[(24, "24 GB Starter"), (64, "64 GB Pro"), (192, "192 GB Business")]),
        "CHART_TPS": C.hbar(sorted(TPS, key=lambda r: -r[1]), "Estimated single-user tokens per second, 32B model at 4-bit",
                            lambda v: f"{v:,.0f}", label_w=250, ref=[(10, "≈ reading speed")]),
        "CHART_BOM": C.stacked_hbar(tiers, [(c, [by_cat(t)[i] for t in tiers]) for i, c in enumerate(CATS)],
                                    "Cost breakdown by tier"),
        "CHART_POWER": C.grouped_hbar(tiers, [(f"${r:.2f}/kWh", [round(elec_cost(POWER[t][1], r)) for t in tiers]) for r in RATES],
                                      "Monthly electricity by tier and rate", lambda v: f"${v:,.0f}", label_w=120),
        "CHART_TCO": C.lines(MONTHS, [("Own Professional build", home_curve)] + alt_curves, "Cumulative 36-month cost"),
        "DIAG_NET": C.network_diagram(), "DIAG_STACK": C.stack_diagram(), "DIAG_RACK": C.rack_diagram(),
        "DIAG_FLOW": C.request_flow(), "DIAG_RAG": C.rag_diagram(), "DIAG_GANTT": C.gantt(),
    }
    for t in tiers:
        V[f"DESC_{t.upper()}"] = TIER_DESC[t]
    for key in [f"{i:02d}" for i in range(17)] + list("ABCD"):
        V[f"PG_{key}"] = str((pages or {}).get(key, "00"))
    html = (HERE / "book.html").read_text()
    missing = set(re.findall(r"\{\{([A-Z0-9_]+)\}\}", html)) - set(V)
    if missing:
        raise SystemExit(f"Unfilled placeholders: {sorted(missing)}")
    html = re.sub(r"\{\{([A-Z0-9_]+)\}\}", lambda m: V[m.group(1)], html)
    (OUT / "book.html").write_text(html)
    summary = {t: total(t) for t in tiers} | {"opex_month": round(OPEX_M), "home36": round(home_curve[36]),
                                             "breakeven": {k: breakeven(v) for k, v in ALT.items()}, "tps": TPS, "q4": Q4}
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    import sys
    main(json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else None)
