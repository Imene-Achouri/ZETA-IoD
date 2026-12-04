"""
ZETA -- Supplementary Material S1: cost model of Section 6 (Performance analysis).

Every number of Tables 2 and 4-6 and Figs. 8-10 of the article is produced by this
script from timings.csv.  To use other measurements, edit the cycle counts and
clock frequencies in timings.csv and run
    python3 costs.py
Outputs (written in the current folder): results.json, tables.tex (LaTeX rows),
and perf-computation, perf-communication, perf-commenergy (.tex sources and
.pdf figures, compiled with pdflatex and pgfplots).
"""
import csv, json, os, subprocess

# ------------------------------------------------------------------ timings (ms)
T = {}
for r in csv.DictReader(l for l in open("timings.csv") if not l.startswith("#")):
    T[(r["primitive"], r["platform"])] = int(r["cycles"]) / (int(r["clock_mhz"]) * 1e3)
for p in ("dev", "srv"):
    T[("FE", p)] = T[("SM", p)]            # fuzzy extractor / fuzzy commitment ~ one scalar multiplication
    T[("PA", p)] = 0.04 * T[("SM", p)]     # point addition = 4% of a scalar multiplication (Xia et al.)
    T[("PUF", p)] = 0.4e-3                 # PUF evaluation: 0.4 us (Li et al., 2026)

SYM = {"KG": "T_{kg}", "EN": "T_{en}", "DE": "T_{de}", "EN768": "T_{en}'", "DE768": "T_{de}'",
       "SG44": "T_{sg}", "VF44": "T_{vf}", "SG65": "T_{sg}'", "VF65": "T_{vf}'",
       "SM": "T_{sm}", "PA": "T_{pa}", "FE": "T_{fe}", "PUF": "T_{puf}",
       "AES": "T_{aes}", "AEAD": "T_{as}", "KDF": "T_{xof}"}
ORDER = list(SYM)

# --------------------------------- operation counts per entity: (user, server, drone)
# None: the entity does not take part in the protocol.
OPS = {
 "Xia":    (None, {"DE": 1, "PA": 1}, {"EN": 1, "SM": 1, "PA": 1}),            # as reported (online ops)
 "Ahmed":  (None, {"EN768": 1, "DE768": 1, "SG65": 1, "VF65": 2, "AES": 1},   # GCS
                  {"EN768": 1, "DE768": 1, "SG65": 1, "VF65": 2, "AES": 1}),  # AAV
 "KyAKE":  ({"KG": 1, "EN": 1, "DE": 2}, None, {"EN": 2, "DE": 1}),
 "KEMTLS": ({"KG": 1, "DE": 2, "EN": 1, "VF44": 1}, None, {"EN": 2, "DE": 1, "VF44": 1}),
 "ZETA":   ({"FE": 1, "EN": 1, "KG": 1, "DE": 1, "KDF": 8, "AEAD": 5},       # ZL + DA
            {"DE": 1, "KDF": 4, "AEAD": 4},
            {"PUF": 1, "EN": 1, "KDF": 5, "AEAD": 5}),
 "ZETA-DA": ({"KG": 1, "DE": 1, "KDF": 2, "AEAD": 2}, {}, {"PUF": 1, "EN": 1, "KDF": 5, "AEAD": 5}),
}
NAME = {"Xia": r"\citet{xia2024quantum}", "Ahmed": r"\citet{ahmed2026quantum}",
        "KyAKE": r"Kyber.AKE \citep{bos2018kyber}", "KEMTLS": r"KEMTLS \citep{schwabe2020kemtls}",
        "ZETA": "ZETA", "ZETA-DA": "ZETA, change of drone"}
FIG = {"Xia": "Xia et al. 2024", "Ahmed": "Ahmed et al. 2026", "KyAKE": "Kyber.AKE",
       "KEMTLS": "KEMTLS", "ZETA": "ZETA"}
KEYS = ["Xia", "Ahmed", "KyAKE", "KEMTLS", "ZETA"]

def cost(c, plat):
    return None if c is None else sum(n * T[(p, plat)] for p, n in c.items())
res = {}
for k, (u, s, d) in OPS.items():
    r = {"user": cost(u, "dev"), "server": cost(s, "srv"), "drone": cost(d, "dev")}
    r["total"] = sum(v for v in r.values() if v is not None)
    res[k] = r
V, I = 3.3, 2.5                                        # V, A (8.25 W)
for r in res.values():
    r["E_drone_uJ"] = V * I * r["drone"] * 1e3         # W x ms = mJ -> uJ
    r["E_user_uJ"] = None if r["user"] is None else V * I * r["user"] * 1e3

# ------------------------------------------ communication (bits), common sizes
TS, ID, NONCE, HASH, TAG = 32, 128, 128, 256, 128
EK, CT = 800 * 8, 768 * 8                  # ML-KEM-512
SIG44 = 2420 * 8                           # ML-DSA-44 signature
AR, EP, CTR = 64, 32, 32
B = AR + TAG                               # sealed rights
M1 = CT + (ID + CTR + TAG) + TAG           # ZL: ct1, X1, X2
M2 = (ID + B + NONCE + EP) + TAG           # ZL: Y1 = Enc(SID, B, RMS, e)
M3 = ID + B + NONCE + EK + TAG             # DA: SID, B, N_u, ek_u', X3
M4 = NONCE + CT + (ID + ID + B + NONCE) + TAG   # DA: N_d, ct', Y2
CERT = ID + EK + SIG44
MSG = {   # (sender, receiver, bits)
 "Xia":    [("server", "drone", 934 * 8), ("drone", "server", 902 * 8)],                 # as reported
 "Ahmed":  [("drone", "server", 7794 * 8), ("server", "drone", 7794 * 8), ("drone", "server", 68 * 8)],  # as reported
 "KyAKE":  [("user", "drone", ID + EK + CT), ("drone", "user", CT + CT)],
 "KEMTLS": [("user", "drone", EK + NONCE), ("drone", "user", CT + NONCE + CERT),
            ("user", "drone", CT + CERT + HASH), ("drone", "user", CT + HASH)],
 "ZETA":   [("user", "server", M1), ("server", "user", M2), ("user", "drone", M3), ("drone", "user", M4)],
 "ZETA-DA": [("user", "drone", M3), ("drone", "user", M4)],
}
E_EL, E_FS, D = 50e-9, 10e-12, 100.0
comm = {}
for k, msgs in MSG.items():
    sent = {"user": 0, "server": 0, "drone": 0}; rx = tx = 0
    for a, b, n in msgs:
        sent[a] += n
        tx += n if a == "drone" else 0
        rx += n if b == "drone" else 0
    comm[k] = {"msgs": [m[2] for m in msgs], "n": len(msgs), "total": sum(m[2] for m in msgs), "sent": sent,
               "drone_rx": rx, "drone_tx": tx,
               "E_comm_uJ": (tx * (E_EL + E_FS * D * D) + rx * E_EL) * 1e6}
json.dump({"time_ms": {f"{a}|{b}": v for (a, b), v in T.items()}, "comp": res, "comm": comm,
           "zeta_messages_bits": {"M1": M1, "M2": M2, "M3": M3, "M4": M4}},
          open("results.json", "w"), indent=1)

# ------------------------------------------------------------------ LaTeX rows
def fmt(x):
    return "--" if x is None else (f"{x:.4f}" if x < 0.01 else f"{x:.3f}")
def formula(c, v):
    if c is None: return "--"
    t = [(f"{c[p]}" if c[p] > 1 else "") + SYM[p] for p in ORDER if p in c]
    return "$" + " + ".join(t) + f" \\approx {fmt(v)}$"
L = ["%% Table 4 rows"]
for k in KEYS:
    u, s, d = OPS[k]; r = res[k]; c = comm[k]
    L.append(f"{NAME[k]} & {formula(u, r['user'])} & {formula(s, r['server'])} & {formula(d, r['drone'])} & "
             f"{fmt(r['total'])} & {c['total']} ({c['n']})\\\\")
L.append("\n%% Table 5 rows")
for k in KEYS:
    r = res[k]; eu = "--" if r["E_user_uJ"] is None else f"{r['E_user_uJ']:.1f}"
    L.append(f"{NAME[k]} & {r['E_drone_uJ']:.1f} & {eu}\\\\")
L.append("\n%% Table 6 rows")
for k in KEYS:
    c = comm[k]; L.append(f"{NAME[k]} & {c['drone_rx']} & {c['drone_tx']} & {c['E_comm_uJ']:.1f}\\\\")
L.append("\n%% Table 2 rows (us)")
DESC = {"KG": "ML-KEM-512 key generation", "EN": "ML-KEM-512 encapsulation", "DE": "ML-KEM-512 decapsulation",
        "EN768": "ML-KEM-768 encapsulation", "DE768": "ML-KEM-768 decapsulation",
        "SG44": "ML-DSA-44 signature", "VF44": "ML-DSA-44 verification",
        "SG65": "ML-DSA-65 signature$^{b}$", "VF65": "ML-DSA-65 verification$^{b}$",
        "SM": "ECC scalar multiplication (P-256)", "PA": "ECC point addition$^{a}$",
        "FE": "Fuzzy extractor or fuzzy commitment$^{a}$", "PUF": "PUF evaluation$^{a}$",
        "AES": "AES-GCM encryption", "AEAD": "Ascon-AEAD128 encryption", "KDF": "Ascon-CXOF128"}
def us(x):
    v = x * 1e3
    return f"{v:.2f}" if v < 10 else f"{v:.1f}"
for p in ORDER:
    L.append(f"{DESC[p]} & ${SYM[p]}$ & {us(T[(p, 'dev')])} & {us(T[(p, 'srv')])}\\\\")
open("tables.tex", "w").write("\n".join(L) + "\n")

# ------------------------------------------------- figures (pgfplots, LaTeX style)
PRE = r"""\documentclass[border=2pt]{standalone}
\usepackage{lmodern}
\usepackage{pgfplots}
\pgfplotsset{compat=1.18}
% colour palette (colour-blind safe); a darker shade of each hue is used for the outlines
\definecolor{cblue}{HTML}{257DE0}\definecolor{cbluedk}{HTML}{17508F}
\definecolor{corange}{HTML}{F47230}\definecolor{corangedk}{HTML}{A8481A}
\definecolor{caqua}{HTML}{00B894}\definecolor{caquadk}{HTML}{00705A}
\begin{document}
\begin{tikzpicture}
"""
POST = "\\end{tikzpicture}\n\\end{document}\n"
COMMON = r"""width=8.2cm, height=6.6cm, ymin=0,
  symbolic x coords={%s}, xtick={%s},
  x tick label style={rotate=45, anchor=east, font=\large},
  y tick label style={font=\large}, ylabel style={font=\Large},
  ymajorgrids=true, xmajorgrids=true, grid style={dashed, gray!30},
  enlarge x limits=0.13, scaled y ticks=false,
  yticklabel style={/pgf/number format/fixed, /pgf/number format/1000 sep={}},
"""
coords = ",".join(FIG[k] for k in KEYS)
def single(name, ylabel, vals, fmtv, ymax=None):
    comp = " ".join(f"({FIG[k]},{v:.6g})" for k, v in zip(KEYS, vals) if k != "ZETA")
    zeta = " ".join(f"({FIG[k]},{v:.6g})" for k, v in zip(KEYS, vals) if k == "ZETA")
    lab = ("nodes near coords, nodes near coords style={font=\\small, text=black, "
           "/pgf/number format/fixed, /pgf/number format/fixed zerofill, /pgf/number format/precision=%s, /pgf/number format/1000 sep={}}" % fmtv)
    body = (PRE + "\\begin{axis}[ybar, bar width=12pt, bar shift=0pt, " + lab + ",\n  " + COMMON % (coords, coords) +
            f"  ylabel={{{ylabel}}}, enlarge y limits={{upper, value=0.12}}" + (f", ymax={ymax}" if ymax else "") + "]\n"
            f"\\addplot[draw=corangedk, fill=corange, line width=0.6pt] coordinates {{{comp}}};\n"
            f"\\addplot[draw=caquadk, fill=caqua, line width=0.6pt] coordinates {{{zeta}}};\n\\end{{axis}}\n" + POST)
    open(f"{name}.tex", "w").write(body)
single("perf-computation", "Computation Cost (ms)", [res[k]["total"] for k in KEYS], 3)
single("perf-commenergy", r"Energy Consumption ($\mu$J)", [comm[k]["E_comm_uJ"] for k in KEYS], 0)
# grouped bars: bits sent by each entity
series = [("user", r"sent by $U_i$", "draw=cbluedk, fill=cblue, line width=0.5pt"),
          ("drone", r"sent by $D_j$", "draw=corangedk, fill=corange, line width=0.5pt"),
          ("server", r"sent by server", "draw=caquadk, fill=caqua, line width=0.5pt")]
plots = ""
for e, lab, sty in series:
    pts = " ".join(f"({FIG[k]},{comm[k]['sent'][e]})" for k in KEYS)
    plots += f"\\addplot[{sty}] coordinates {{{pts}}};\n\\addlegendentry{{{lab}}}\n"
body = (PRE + "\\begin{axis}[ybar, bar width=6.5pt,\n  " + COMMON % (coords, coords) +
        "  ylabel={Communication Cost (bits)},\n"
        "  legend pos=north east, ymax=82000, legend style={font=\\large, cells={anchor=west}},\n"
        "  legend image code/.code={\\draw[#1] (0cm,-0.12cm) rectangle (0.1cm,0.2cm);"
        "\\draw[#1] (0.15cm,-0.12cm) rectangle (0.25cm,0.2cm);}]\n" + plots + "\\end{axis}\n" + POST)
open("perf-communication.tex", "w").write(body)
for n in ("perf-computation", "perf-commenergy", "perf-communication"):
    subprocess.run(["pdflatex", "-interaction=nonstopmode", f"{n}.tex"], stdout=subprocess.DEVNULL)
    for ext in (".aux", ".log"):
        if os.path.exists(n + ext):
            os.remove(n + ext)

for k in OPS:
    r, c = res[k], comm[k]
    print(f"{k:8s} U={fmt(r['user']):>7} S={fmt(r['server']):>7} D={fmt(r['drone']):>7} tot={fmt(r['total']):>7} | "
          f"bits={c['total']:6d} ({c['n']}) rx={c['drone_rx']:6d} tx={c['drone_tx']:6d} Ecomm={c['E_comm_uJ']:8.1f} | "
          f"Ed={r['E_drone_uJ']:8.1f} Eu={r['E_user_uJ'] if r['E_user_uJ'] is None else round(r['E_user_uJ'], 1)}")
print("ZETA messages", M1, M2, M3, M4)
