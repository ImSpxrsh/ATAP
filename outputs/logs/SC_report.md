# Single-cell layer — guardian/executioner state across AML cell states
(van Galen 2019, GSE116256; pooled 8 diagnosis samples, 6,095 cells, 3,434 malignant).

## Cell-type profile (top by 'bypass' = guardian-high × executioner-low)
| CellType | n | MCL1 | BCL2 | guardian | exec avail | bypass |
|----------|---|------|------|----------|-----------|--------|
| Mono | 564 | 1.12 | 0.03 | 0.61 | 0.49 | 0.312 |
| Mono-like | 1133 | 1.24 | 0.01 | 0.62 | 0.51 | 0.304 |
| cDC | 157 | 0.93 | 0.16 | 0.52 | 0.51 | 0.259 |
| ProMono | 165 | 1.18 | 0.07 | 0.55 | 0.53 | 0.257 |
| ProMono-like | 226 | 1.05 | 0.07 | 0.52 | 0.51 | 0.257 |
| cDC-like | 353 | 0.90 | 0.07 | 0.53 | 0.52 | 0.255 |
| GMP | 193 | 0.86 | 0.12 | 0.49 | 0.47 | 0.253 |
| CTL | 86 | 0.61 | 0.22 | 0.48 | 0.48 | 0.247 |
| T | 536 | 0.45 | 0.40 | 0.46 | 0.47 | 0.241 |
| HSC | 130 | 0.69 | 0.13 | 0.45 | 0.47 | 0.239 |

## Cell-level summary — monocytic vs other MALIGNANT cells (n_mono=1,359, n_other=2,075)
Descriptive only: these Mann-Whitney p-values treat cells as independent and overstate the evidence. Use the donor-level test below for inference.

| feature | monocytic median | primitive median | p |
|---------|------------------|------------------|---|
| MCL1 | 1.454 | 0.000 | 8.40e-64 |
| BCL2 | 0.000 | 0.000 | 9.69e-23 |
| guardian_dependence | 0.671 | 0.251 | 1.41e-69 |
| executioner_availability | 0.451 | 0.451 | 8.43e-01 |
| bypass_score | 0.337 | 0.138 | 6.81e-41 |

## Donor-level test (unit of inference = donor; 6 donors contribute malignant cells, donors with >=10 cells per group evaluable)
Per-donor difference of medians (monocytic − other malignant); exact two-sided Wilcoxon signed-rank across donors on non-zero differences.

| feature | evaluable donors | higher | equal | lower | exact p |
|---------|------------------|--------|-------|-------|---------|
| guardian_dependence | 5 | 4 | 1 | 0 | 0.125 |
| MCL1 | 5 | 3 | 2 | 0 | 0.25 |
| BCL2 | 5 | 0 | 5 | 0 | nan |
| executioner_availability | 5 | 0 | 5 | 0 | nan |
| bypass_score | 5 | 3 | 2 | 0 | 0.25 |

**Reading:** monocytic malignant cells tend to show higher guardian dependence, but with this few donors no comparison reaches significance at the donor level; the pattern is descriptive and hypothesis-generating. Executioner-availability medians are identical within donors, consistent with single-cell dropout of BAX/BAK1 rather than evidence of equal executioner function. Expression-based cell-state map; no efficacy claim.

## Within-donor descriptive table (guardian dependence)
Cell-level p within each donor; descriptive only.

| sample | n_mono | n_other | Δ guardian (mono−other) | cell-level p |
|--------|--------|---------|-------------------------|--------------|
| AML1012-D0 | 310 | 546 | +0.098 | 3.97e-04 |
| AML210A-D0 | 233 | 231 | +0.394 | 1.10e-09 |
| AML328-D0 | 215 | 478 | +0.337 | 1.68e-14 |
| AML329-D0 | 18 | 235 | +0.000 | 2.56e-01 |
| AML419A-D0 | 581 | 487 | +0.219 | 4.79e-35 |
