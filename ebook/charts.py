"""SVG chart + diagram generators for the Home AI Data Center ebook.

Every number shown in a chart is computed here from the same data tables the
book's text uses, so figures and prose stay consistent. No third-party deps.
"""
from html import escape

# Reference palette (validated light-mode categorical slots, fixed order)
S = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
TXT = "#191919"
TXT2 = "#666666"
GRID = "#e6e6e6"
SURF = "#ffffff"
FONT = "Inter, Liberation Sans, sans-serif"


def _t(x, y, s, size=11, fill=TXT2, anchor="start", weight=400):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" '
            f'fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{escape(str(s))}</text>')


def _bar_h(x, y, w, h, color, r=4):
    """Horizontal bar, rounded only at the data end (right)."""
    if w <= 0:
        return ""
    r = min(r, w, h / 2)
    return (f'<path d="M{x:.1f},{y:.1f} H{x + w - r:.1f} Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f} '
            f'V{y + h - r:.1f} Q{x + w:.1f},{y + h:.1f} {x + w - r:.1f},{y + h:.1f} H{x:.1f} Z" fill="{color}"/>')


def _svg(w, h, body, title):
    return (f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{escape(title)}" '
            f'xmlns="http://www.w3.org/2000/svg" style="max-width:{w}px">{body}</svg>')


def _nice_ticks(vmax, n=5):
    import math
    raw = vmax / n
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        step = m * mag
        if step >= raw:
            break
    ticks, v = [], 0
    while v <= vmax + 1e-9:
        ticks.append(v)
        v += step
    if ticks[-1] < vmax:
        ticks.append(v)
    return ticks


def hbar(data, title, unit_fmt=lambda v: f"{v:,.0f}", width=720, label_w=230, color=S[0], ref=None):
    """Single-series horizontal bar chart, sorted as given. data=[(label, value, note)]"""
    row, gap = 26, 10
    top, bottom = 10, 34
    h = top + len(data) * (row + gap) + bottom
    plot_w = width - label_w - 70
    vmax = max(v for _, v, *_ in data)
    ticks = _nice_ticks(vmax)
    scale = plot_w / ticks[-1]
    out = []
    for tv in ticks:
        x = label_w + tv * scale
        out.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{h - bottom + 4}" stroke="{GRID}" stroke-width="1"/>')
        out.append(_t(x, h - bottom + 18, unit_fmt(tv), 10, TXT2, "middle"))
    for i, (lab, v, *rest) in enumerate(data):
        y = top + i * (row + gap)
        out.append(_t(label_w - 10, y + row / 2 + 4, lab, 11.5, TXT, "end"))
        out.append(_bar_h(label_w, y, v * scale, row, color))
        out.append(_t(label_w + v * scale + 6, y + row / 2 + 4, unit_fmt(v), 11, TXT, "start", 600))
    if ref:
        for rv, rl in ref:
            x = label_w + rv * scale
            out.append(f'<line x1="{x:.1f}" y1="{top - 4}" x2="{x:.1f}" y2="{h - bottom}" stroke="{TXT2}" stroke-dasharray="4 3"/>')
            out.append(_t(x + 3, top + 6, rl, 9.5, TXT2))
    return _svg(width, h, "".join(out), title)


def grouped_hbar(cats, series, title, unit_fmt, width=720, label_w=170, refs=()):
    """series=[(name, [values])]; draws grouped horizontal bars + legend + reference lines."""
    bh, inner, gap = 14, 2, 14
    n = len(series)
    group_h = n * bh + (n - 1) * inner
    top, bottom = 34, 34
    h = top + len(cats) * (group_h + gap) + bottom
    plot_w = width - label_w - 60
    vmax = max(max(v) for _, v in series)
    ticks = _nice_ticks(vmax)
    scale = plot_w / ticks[-1]
    out = []
    # legend
    lx = label_w
    for si, (name, _) in enumerate(series):
        out.append(f'<rect x="{lx}" y="8" width="12" height="12" rx="2" fill="{S[si]}"/>')
        out.append(_t(lx + 17, 18, name, 11, TXT))
        lx += 26 + len(name) * 6.4
    for tv in ticks:
        x = label_w + tv * scale
        out.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{h - bottom + 4}" stroke="{GRID}"/>')
        out.append(_t(x, h - bottom + 18, unit_fmt(tv), 10, TXT2, "middle"))
    for ri, (rv, rl) in enumerate(refs):
        x = label_w + rv * scale
        ly = h - bottom + 30 + (ri % 2) * 11
        out.append(f'<line x1="{x:.1f}" y1="{top - 2}" x2="{x:.1f}" y2="{ly - 9}" stroke="{TXT}" stroke-opacity=".55" stroke-dasharray="3 3"/>')
        out.append(_t(x, ly, rl, 9, TXT, "middle", 600))
    for ci, c in enumerate(cats):
        gy = top + ci * (group_h + gap)
        out.append(_t(label_w - 10, gy + group_h / 2 + 4, c, 11.5, TXT, "end"))
        for si, (_, vals) in enumerate(series):
            y = gy + si * (bh + inner)
            v = vals[ci]
            out.append(_bar_h(label_w, y, v * scale, bh, S[si], 3))
            out.append(_t(label_w + v * scale + 5, y + bh - 3, unit_fmt(v), 10, TXT))
    return _svg(width, h + (24 if refs else 12), "".join(out), title)


def stacked_hbar(cats, parts, title, width=720, label_w=150):
    """parts=[(name, [values per cat])]; 2px surface gap between segments; legend + totals."""
    row, gap = 34, 18
    top, bottom = 58, 34
    h = top + len(cats) * (row + gap) + bottom
    plot_w = width - label_w - 80
    totals = [sum(p[1][i] for p in parts) for i in range(len(cats))]
    ticks = _nice_ticks(max(totals))
    scale = plot_w / ticks[-1]
    out = []
    lx, ly = label_w, 10
    for si, (name, _) in enumerate(parts):
        wlab = 26 + len(name) * 6.3
        if lx + wlab > width:
            lx, ly = label_w, ly + 20
        out.append(f'<rect x="{lx}" y="{ly}" width="12" height="12" rx="2" fill="{S[si]}"/>')
        out.append(_t(lx + 17, ly + 10, name, 11, TXT))
        lx += wlab
    for tv in ticks:
        x = label_w + tv * scale
        out.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{h - bottom + 4}" stroke="{GRID}"/>')
        out.append(_t(x, h - bottom + 18, f"${tv/1000:,.0f}k", 10, TXT2, "middle"))
    for ci, c in enumerate(cats):
        y = top + ci * (row + gap)
        out.append(_t(label_w - 10, y + row / 2 + 4, c, 11.5, TXT, "end", 600))
        x = label_w
        for si, (name, vals) in enumerate(parts):
            w = vals[ci] * scale
            last = si == len(parts) - 1
            seg_w = max(w - (0 if last else 2), 0)
            if last:
                out.append(_bar_h(x, y, seg_w, row, S[si]))
            else:
                out.append(f'<rect x="{x:.1f}" y="{y}" width="{seg_w:.1f}" height="{row}" fill="{S[si]}"/>')
            x += w
        out.append(_t(x + 6, y + row / 2 + 4, f"${totals[ci]:,.0f}", 11.5, TXT, "start", 700))
    return _svg(width, h, "".join(out), title)


def lines(xs, series, title, width=720, height=330, y_fmt=lambda v: f"${v/1000:,.0f}k", x_label="Months"):
    """Multi-series line chart, end labels, one y-axis. series=[(name, [y])]"""
    left, right, top, bottom = 56, 190, 14, 40
    pw, ph = width - left - right, height - top - bottom
    vmax = max(max(v) for _, v in series)
    ticks = _nice_ticks(vmax)
    sy = ph / ticks[-1]
    sx = pw / (xs[-1] - xs[0])
    out = []
    for tv in ticks:
        y = top + ph - tv * sy
        out.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + pw}" y2="{y:.1f}" stroke="{GRID}"/>')
        out.append(_t(left - 8, y + 4, y_fmt(tv), 10, TXT2, "end"))
    for xv in range(xs[0], xs[-1] + 1, 6):
        x = left + (xv - xs[0]) * sx
        out.append(_t(x, top + ph + 16, str(xv), 10, TXT2, "middle"))
    out.append(_t(left + pw / 2, height - 4, x_label, 10.5, TXT2, "middle"))
    ends = []
    for si, (name, ys) in enumerate(series):
        pts = " ".join(f"{left + (x - xs[0]) * sx:.1f},{top + ph - y * sy:.1f}" for x, y in zip(xs, ys))
        out.append(f'<polyline points="{pts}" fill="none" stroke="{S[si]}" stroke-width="2.25" stroke-linejoin="round"/>')
        ends.append([top + ph - ys[-1] * sy, si, name, ys[-1]])
    # de-collide end labels
    ends.sort()
    for i in range(1, len(ends)):
        if ends[i][0] - ends[i - 1][0] < 26:
            ends[i][0] = ends[i - 1][0] + 26
    for y, si, name, v in ends:
        x = left + pw
        out.append(f'<circle cx="{x}" cy="{top + ph - series[si][1][-1] * sy:.1f}" r="4" fill="{S[si]}" stroke="{SURF}" stroke-width="2"/>')
        out.append(f'<rect x="{x + 10}" y="{y - 10}" width="10" height="10" rx="2" fill="{S[si]}"/>')
        out.append(_t(x + 24, y - 1, name, 10.5, TXT, "start", 600))
        out.append(_t(x + 24, y + 12, f"${v:,.0f}", 10, TXT2))
    return _svg(width, height, "".join(out), title)


# ---------------------------------------------------------------- diagrams
def _box(x, y, w, h, title, sub="", fill="#f4f7fb", stroke="#c9d6e6", tc=TXT, r=8):
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>'
    if sub:
        s += _t(x + w / 2, y + h / 2 - 2, title, 11.5, tc, "middle", 700)
        for i, line in enumerate(sub.split("|")):
            s += _t(x + w / 2, y + h / 2 + 13 + i * 12, line, 9.5, TXT2 if tc == TXT else tc, "middle")
    else:
        s += _t(x + w / 2, y + h / 2 + 4, title, 11.5, tc, "middle", 700)
    return s


def _arrow(x1, y1, x2, y2, label="", dash=False, color="#7a8796"):
    d = ' stroke-dasharray="5 4"' if dash else ""
    s = (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.6"{d} '
         f'marker-end="url(#ah)"/>')
    if label:
        s += _t((x1 + x2) / 2 + 6, (y1 + y2) / 2 - 4, label, 9.5, TXT2)
    return s


DEFS = ('<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#7a8796"/></marker></defs>')


def network_diagram():
    W, H = 760, 520
    o = [DEFS]
    o.append(_box(300, 10, 160, 44, "Internet", "", "#eef1f5"))
    o.append(_box(300, 78, 160, 44, "ISP modem / ONT", "bridge mode", "#eef1f5"))
    o.append(_box(270, 146, 220, 58, "Firewall / Router", "OPNsense or pfSense|IDS (Suricata), VPN, VLANs", "#e8f1fc", "#257de0"))
    o.append(_arrow(380, 54, 380, 78))
    o.append(_arrow(380, 122, 380, 146))
    o.append(_box(270, 228, 220, 44, "Managed switch (10GbE)", "802.1Q VLAN trunk", "#e8f1fc", "#257de0"))
    o.append(_arrow(380, 204, 380, 228))
    # VLAN columns
    cols = [
        (12, "VLAN 10 · Management", "IPMI / BMC, switch,|UPS NIC, hypervisor UI", "#fff4e8", "#f47230"),
        (200, "VLAN 20 · AI Servers", "GPU inference server,|NAS, vector DB", "#e6f8f3", "#00b894"),
        (388, "VLAN 30 · Office", "Staff laptops/desktops,|printers, VoIP", "#f3f0fd", "#6a4ce2"),
        (576, "VLAN 40 · Guest / IoT", "Visitors, cameras,|smart devices (isolated)", "#fdeff5", "#ee7fac"),
    ]
    for x, t, sub, f, st in cols:
        o.append(f'<path d="M380,272 V300 H{x + 86} V320" fill="none" stroke="#7a8796" stroke-width="1.4" marker-end="url(#ah)"/>')
        o.append(_box(x, 320, 172, 64, t, sub, f, st))
    # AI server detail
    o.append(_box(200, 408, 172, 50, "AI server", "Ollama / vLLM · Open WebUI", "#ffffff", "#00b894"))
    o.append(_arrow(286, 384, 286, 408))
    o.append(_box(200, 466, 172, 44, "NAS + offsite backup", "", "#ffffff", "#00b894"))
    # remote access
    o.append(_box(560, 136, 190, 64, "Remote staff", "Tailscale / WireGuard VPN|(no open ports)", "#ffffff", "#9aa7b5"))
    o.append(_arrow(560, 168, 492, 172, "", True))
    o.append(_box(12, 136, 200, 64, "Public chatbot (optional)", "Cloudflare Tunnel → reverse|proxy → SSO (outbound only)", "#ffffff", "#9aa7b5"))
    o.append(_arrow(212, 168, 268, 172, "", True))
    o.append(_t(386, 300 - 6, "trunk", 9, TXT2))
    o.append(_t(400, 436, "Firewall rule: Office → AI Servers on 443 only;", 9.5, TXT2))
    o.append(_t(400, 450, "Guest/IoT → everything else: DENY;", 9.5, TXT2))
    o.append(_t(400, 464, "Management reachable only from admin VPN.", 9.5, TXT2))
    return _svg(W, H, "".join(o), "Network topology with segmented VLANs")


def stack_diagram():
    W, H = 760, 470
    o = []
    layers = [
        ("Users & integrations", "Browser chat · Office add-ins · n8n workflows · Your apps via OpenAI-compatible API", "#fdeff5", "#ee7fac"),
        ("Access & identity", "Caddy / Nginx reverse proxy (TLS) · Authentik or Keycloak SSO · Tailscale", "#f3f0fd", "#6a4ce2"),
        ("Applications", "Open WebUI (chat + RAG) · n8n (automation) · Whisper (speech) · ComfyUI (images)", "#e8f1fc", "#257de0"),
        ("AI gateway", "LiteLLM: one API key per app/user, budgets, logging, routing, fallbacks", "#e6f8f3", "#00b894"),
        ("Inference engines", "Ollama (simple, many models) · vLLM (high concurrency) · llama.cpp (CPU/edge)", "#fff4e8", "#f47230"),
        ("Data services", "Qdrant / pgvector (embeddings) · PostgreSQL · MinIO object storage", "#fff8e1", "#f2a600"),
        ("Containers & drivers", "Docker + Compose · NVIDIA driver + Container Toolkit (or ROCm for AMD)", "#eef1f5", "#9aa7b5"),
        ("Operating system", "Ubuntu Server 24.04 LTS (bare metal) or Proxmox VE with GPU passthrough", "#eef1f5", "#9aa7b5"),
        ("Hardware", "GPU(s) · CPU · ECC RAM · NVMe · NAS · UPS · 10GbE network", "#e9ecef", "#7a8796"),
    ]
    y = 8
    for name, sub, f, st in layers:
        o.append(f'<rect x="10" y="{y}" width="560" height="44" rx="7" fill="{f}" stroke="{st}" stroke-width="1.2"/>')
        o.append(_t(24, y + 18, name, 12, TXT, "start", 700))
        o.append(_t(24, y + 34, sub, 9.6, TXT2))
        y += 51
    # side rails
    o.append(f'<rect x="586" y="8" width="80" height="{y - 15}" rx="7" fill="#f7f7f7" stroke="#c9c9c9"/>')
    o.append(_t(626, 30, "Monitoring", 11, TXT, "middle", 700))
    for i, s in enumerate(["Prometheus", "Grafana", "DCGM", "exporter", "Uptime Kuma", "Loki logs"]):
        o.append(_t(626, 52 + i * 15, s, 9.5, TXT2, "middle"))
    o.append(f'<rect x="674" y="8" width="80" height="{y - 15}" rx="7" fill="#f7f7f7" stroke="#c9c9c9"/>')
    o.append(_t(714, 30, "Backup", 11, TXT, "middle", 700))
    for i, s in enumerate(["Restic /", "Borg", "→ NAS", "→ offsite", "(B2 / S3)", "3-2-1 rule"]):
        o.append(_t(714, 52 + i * 15, s, 9.5, TXT2, "middle"))
    return _svg(W, y, "".join(o), "Software stack, layer by layer")


def rack_diagram():
    """18U rack elevation for the Professional tier."""
    W, H = 760, 560
    U = 26
    x0, y0, rw = 210, 20, 290
    items = [  # (start U from top, height U, label, fill, stroke)
        (1, 1, "24-port patch panel", "#eef1f5", "#9aa7b5"),
        (2, 1, "10GbE managed switch", "#e8f1fc", "#257de0"),
        (3, 1, "Firewall appliance (OPNsense)", "#e8f1fc", "#257de0"),
        (4, 1, "Cable management / brush panel", "#f7f7f7", "#c9c9c9"),
        (5, 4, "AI inference server (4U) · 2× GPU", "#e6f8f3", "#00b894"),
        (9, 1, "Blank (airflow)", "#ffffff", "#d9d9d9"),
        (10, 2, "Storage node / NAS (2U) · 4× HDD", "#fff8e1", "#f2a600"),
        (12, 1, "Shelf: admin mini-PC / KVM", "#f3f0fd", "#6a4ce2"),
        (13, 2, "Blank / future GPU node", "#ffffff", "#d9d9d9"),
        (15, 1, "Metered PDU (horizontal)", "#fff4e8", "#f47230"),
        (16, 3, "UPS 3 kVA + battery (2–3U)", "#fdeff5", "#ee7fac"),
    ]
    o = [f'<rect x="{x0 - 22}" y="{y0 - 10}" width="{rw + 44}" height="{18 * U + 20}" rx="6" fill="#2b2f36"/>']
    for u in range(18):
        o.append(_t(x0 - 8, y0 + u * U + U / 2 + 4, str(u + 1), 8.5, "#cfd5dd", "end"))
    for s, n, lab, f, st in items:
        y = y0 + (s - 1) * U
        o.append(f'<rect x="{x0}" y="{y + 1}" width="{rw}" height="{n * U - 2}" rx="3" fill="{f}" stroke="{st}" stroke-width="1.2"/>')
        o.append(_t(x0 + rw / 2, y + n * U / 2 + 4, lab, 10.5, TXT, "middle", 600))
    # annotations
    notes = [
        (y0 + 6.5 * U, "Heaviest compute high enough to service,|but below network gear; cold aisle front."),
        (y0 + 16.5 * U, "Heaviest item (UPS) at the bottom|for stability. Never top-mount."),
        (y0 + 2 * U, "Network gear on top: short|patch runs, easy access."),
    ]
    for y, txt in notes:
        o.append(f'<line x1="{x0 + rw + 24}" y1="{y}" x2="{x0 + rw + 44}" y2="{y}" stroke="#7a8796"/>')
        for i, line in enumerate(txt.split("|")):
            o.append(_t(x0 + rw + 50, y + 4 + i * 13, line, 9.8, TXT2))
    o.append(_t(x0 - 40, y0 + 9 * U, "Front: cold air in", 10, TXT2, "end"))
    o.append(_t(x0 - 40, y0 + 9 * U + 14, "Rear: hot air out", 10, TXT2, "end"))
    return _svg(W, 18 * U + 40, "".join(o), "18U rack elevation, Professional tier")


def request_flow():
    W, H = 760, 170
    o = [DEFS]
    steps = [
        ("Employee", "browser / app"),
        ("Reverse proxy", "TLS + SSO check"),
        ("Open WebUI", "chat + documents"),
        ("LiteLLM", "key, budget, log"),
        ("vLLM / Ollama", "GPU inference"),
    ]
    x = 8
    for i, (t, s) in enumerate(steps):
        o.append(_box(x, 30, 130, 62, t, s, "#e8f1fc" if i else "#f7f7f7", "#257de0" if i else "#9aa7b5"))
        if i < len(steps) - 1:
            o.append(_arrow(x + 130, 61, x + 152, 61))
        x += 152
    o.append(_box(310, 112, 150, 46, "Qdrant", "vector search (RAG)", "#fff8e1", "#f2a600"))
    o.append(_arrow(385, 92, 385, 112, "", True))
    o.append(_t(8, 16, "A single request, end to end (typ. latency: 0.3–1.5 s to first token on the Professional tier)", 10.5, TXT2))
    return _svg(W, H, "".join(o), "Request flow")


def rag_diagram():
    W, H = 760, 230
    o = [DEFS]
    o.append(_t(8, 16, "INGEST (once, then on change)", 10.5, TXT, "start", 700))
    ing = [("Documents", "PDF, DOCX, email,|SharePoint, Drive"), ("Parse & clean", "Apache Tika /|Docling / unstructured"),
           ("Chunk", "500–1,000 tokens|10–15% overlap"), ("Embed", "bge-m3 / nomic-|embed / e5"), ("Vector DB", "Qdrant with|metadata + ACLs")]
    x = 8
    for i, (t, s) in enumerate(ing):
        o.append(_box(x, 26, 132, 62, t, s, "#fff8e1", "#f2a600"))
        if i < 4:
            o.append(_arrow(x + 132, 57, x + 152, 57))
        x += 152
    o.append(_t(8, 120, "QUERY (every question)", 10.5, TXT, "start", 700))
    q = [("Question", "user asks"), ("Embed query", "same model"), ("Retrieve top-k", "+ rerank (bge-|reranker)"), ("Prompt + context", "cite sources"), ("LLM answer", "grounded, cited")]
    x = 8
    for i, (t, s) in enumerate(q):
        o.append(_box(x, 130, 132, 62, t, s, "#e8f1fc", "#257de0"))
        if i < 4:
            o.append(_arrow(x + 132, 161, x + 152, 161))
        x += 152
    o.append(_arrow(684, 88, 380, 130, "", True))
    return _svg(W, 200, "".join(o), "Retrieval-augmented generation pipeline")


def gantt():
    W = 760
    tasks = [
        ("Requirements & budget sign-off", 0, 1, 0),
        ("Electrical / cooling survey", 0.5, 1.5, 0),
        ("Order hardware (lead times)", 1, 3, 1),
        ("Network & firewall build", 2, 3, 2),
        ("Server assembly & burn-in", 3, 4, 2),
        ("OS, drivers, containers", 4, 4.5, 2),
        ("Models, gateway, apps", 4.5, 5.5, 2),
        ("Security hardening & backups", 5, 6, 3),
        ("Pilot with 3–5 users", 5.5, 7, 3),
        ("Company rollout + training", 7, 8, 3),
    ]
    phases = ["Plan", "Procure", "Build", "Harden & launch"]
    label_w, row, top = 230, 22, 40
    pw = W - label_w - 20
    sx = pw / 8
    o = []
    for i, p in enumerate(phases):
        o.append(f'<rect x="{label_w + 10 + i * 140}" y="6" width="12" height="12" rx="2" fill="{S[i]}"/>')
        o.append(_t(label_w + 27 + i * 140, 16, p, 11, TXT))
    for wk in range(9):
        x = label_w + wk * sx
        o.append(f'<line x1="{x:.1f}" y1="{top - 4}" x2="{x:.1f}" y2="{top + len(tasks) * row}" stroke="{GRID}"/>')
        if wk < 8:
            o.append(_t(x + sx / 2, top + len(tasks) * row + 16, f"Wk {wk + 1}", 10, TXT2, "middle"))
    for i, (t, a, b, ph) in enumerate(tasks):
        y = top + i * row
        o.append(_t(label_w - 10, y + 15, t, 11, TXT, "end"))
        o.append(f'<rect x="{label_w + a * sx:.1f}" y="{y + 4}" width="{(b - a) * sx - 2:.1f}" height="14" rx="4" fill="{S[ph]}"/>')
    return _svg(W, top + len(tasks) * row + 26, "".join(o), "Eight-week project plan")
