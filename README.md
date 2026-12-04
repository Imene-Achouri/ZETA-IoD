# ZETA: Zone-based edge-assisted ticket authentication for the Internet of Drones

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24833532.svg)](https://doi.org/10.5281/zenodo.24833532)

**Supplementary Material S1: cost model of the performance analysis (Section 6)**

This repository contains the cost model used in the performance analysis of the article

> I. Achouri, Y. Achouri, H. Moumen, M. Babes. *ZETA: Zone-based edge-assisted ticket authentication for the Internet of Drones*. Manuscript under review, 2026.

The script computes every value of Tables 2 and 4–6 and Figs. 8–10 of the article from public benchmark measurements.

## Contents

| File | Description |
|---|---|
| `costs.py` | Cost model. Computes the computation, communication and energy costs of ZETA and of the compared schemes. |
| `timings.csv` | Cycle counts of the cryptographic primitives and clock frequencies of the two platforms. |
| `results.json` | Results obtained with the provided `timings.csv`. |

## Requirements

- Python 3.8 or later (standard library only).
- `pdflatex` with the `pgfplots` package, only to compile the figures.

## Usage

```bash
python3 costs.py
```

The script prints the per-entity costs, writes `results.json` and `tables.tex` (LaTeX rows of Tables 2 and 4–6), and produces `perf-computation.pdf`, `perf-communication.pdf` and `perf-commenergy.pdf` (Figs. 8–10) in the current folder.

To evaluate other platforms, replace the cycle counts and clock frequencies in `timings.csv` and run the script again.

## Source of the timings

Median cycle counts from the eBACS benchmarking project (<https://bench.cr.yp.to>), accessed 14 November 2026:

- `dev` = aarch64-pi3aplus (Raspberry Pi 3 Model A+, ARM Cortex-A53, 1400 MHz), used for the mobile device and the drone;
- `srv` = amd64-samba (Intel Xeon E3-1220 v5, Skylake, 3000 MHz), used for the zone controller and the ground stations.

Hash/XOF: 64-byte input. AEAD: 64-byte message and 64 bytes of associated data.

## Assumptions (identical for all protocols)

- fuzzy extractor / fuzzy commitment = one ECC scalar multiplication (P-256);
- PUF evaluation = 0.4 µs;
- ECC point addition = 4% of a scalar multiplication;
- ML-DSA-65 on the device approximated by ML-DSA-44 (lower bound);
- computational energy E = 3.3 V × 2.5 A × t;
- communication energy: first-order radio model, E_el = 50 nJ/bit, E_fs = 10 pJ/bit/m², d = 100 m.

## Main results

| Scheme | User (ms) | Server (ms) | Drone (ms) | Total (ms) | Bits (messages) | Drone comm. energy (µJ) |
|---|---:|---:|---:|---:|---:|---:|
| Xia et al. (2024) | – | 0.011 | 0.580 | 0.591 | 14,688 (2) | 1456.0 |
| Ahmed et al. (2026) | – | 0.227 | 4.316 | 4.543 | 125,248 (3) | 12552.0 |
| Kyber.AKE | 0.812 | – | 0.638 | 1.450 | 24,960 (2) | 2476.8 |
| KEMTLS | 1.380 | – | 1.206 | 2.586 | 77,376 (4) | 7724.8 |
| **ZETA** (zone login + drone access) | 0.938 | 0.013 | **0.196** | 1.147 | 21,120 (4) | **1395.2** |
| **ZETA**, change of drone | 0.363 | – | **0.196** | 0.559 | 13,952 (2) | **1395.2** |

## How to cite

If you use this material, please cite the article above and this archive:

> I. Achouri, Y. Achouri, H. Moumen, M. Babes. *ZETA: Zone-based edge-assisted ticket authentication for the Internet of Drones -- Supplementary Material S1 (cost model)*, version v1.0.0. Zenodo, 2026. https://doi.org/10.5281/zenodo.24833532

The DOI of all versions is [10.5281/zenodo.24833531](https://doi.org/10.5281/zenodo.24833531). See also `CITATION.cff`.

## License

The code is released under the MIT License (see `LICENSE`). The benchmark measurements in `timings.csv` come from the eBACS project.
