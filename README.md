<p align="center">
  <a href="https://eigtrust.acm.org/trust2027/"><img src="assets/acm-trust.png" alt="ACM Conference on Trustworthy and Responsible AI and Computing Systems" width="420"></a>
</p>

<h1 align="center">ATAP-M8</h1>

<p align="center">
  A computational susceptibility map for BAX/BAK-independent salvage<br>in BH3-mimetic-resistant blood cancers
</p>

<p align="center">
  <a href="paper/manuscript_full.md">Draft manuscript</a>,
  <a href="RESULTS_SUMMARY.md">Results summary</a>,
  <a href="MODEL_CARD.md">Model card</a>,
  <a href="docs/LIMITATIONS.md">Limitations</a><br>
  Submitted to <a href="https://eigtrust.acm.org/trust2027/">ACM TRUST 2027</a>
</p>

<p align="center">
  <a href="https://github.com/ImSpxrsh/ATAP/actions/workflows/ci.yml"><img src="https://github.com/ImSpxrsh/ATAP/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
</p>

> [!IMPORTANT]
> This project predicts susceptibility from mechanism, using public data. It contains no ATAP response data, and it shows
> no evidence that ATAP works in blood cancer. See [GUARDRAILS.md](GUARDRAILS.md).

Venetoclax and other BH3-mimetics kill cancer cells by releasing BAX and BAK, the proteins that permeabilize mitochondria.
A tumor that has lost both can resist the whole drug class. ATAP is a peptide from Bfl-1 (BCL2A1 residues 147 to 175) that
forms the mitochondrial pore without them. This repository asks which blood cancers would be rational targets for such an
agent.

<p align="center">
  <img src="outputs/figures/F1_mechanism_schematic.png" alt="BH3-mimetics act through BAX and BAK, while ATAP-M8 forms the pore directly" width="640"><br>
  <sub>The mechanistic rationale, from published biology.</sub>
</p>

## Main result

The score has two parts. Dependence on the guardian proteins BCL-2 and MCL-1 tracks measured venetoclax resistance. Loss
of BAX and BAK, the part that motivates ATAP, does not.

<p align="center">
  <img src="outputs/figures/F_ablation_susceptibility.png" alt="Correlation with venetoclax resistance for guardian dependence, executioner deficiency and the combined score" width="640"><br>
  <sub>Correlation with observed venetoclax resistance in cell lines (DepMap) and patient samples (Beat AML).</sub>
</p>

BAX/BAK loss is rare in these cohorts, at about 5% of blood cancer cell lines, and RNA expression is a weak proxy for the
function of these proteins. The data therefore cannot settle the question. A direct test needs functional BH3 profiling
or cell lines engineered without BAX and BAK.

## Results

| Analysis | Data | Result |
|---|---|---|
| Venetoclax score against ex vivo response | Beat AML, 367 patients | ρ = −0.275, permutation p = 0.0005 |
| BCL2 expression alone, same data | Beat AML, 367 patients | ρ = −0.567, stronger than the score |
| Monocytic signature, same data | Beat AML, 367 patients | ρ = +0.721, the strongest predictor |
| Susceptibility score against resistance | DepMap; Beat AML | ρ = 0.34; ρ = 0.23 |
| BAX/BAK loss across 360 specifications | Cell lines | 77% in the expected direction, none significant after FDR correction |
| BAX/BAK loss across BH3-mimetic classes | GDSC | No class-wide association |
| Guardian dependence in single cells | van Galen AML atlas, 3,434 malignant cells | 0.67 in monocytic cells against 0.25 in primitive cells |
| Spatial map | 10x Visium human lymph node | 16% of spots are guardian-dependent with low BAX/BAK expression |
| Survival | Beat AML, 649 patients | Not an independent prognostic marker after adjustment |

The single-cell result recovers known biology: monocytic AML cells rely on MCL-1. The spatial map uses
lymph node tissue, so it demonstrates the method and makes no claim about bone marrow.

## Two implementations

The pipeline was written twice, independently, and both versions reached the conclusion above.

| Track | Location | Covers |
|---|---|---|
| Core | `src/atap/`, `scripts/` | Beat AML validation, confounder tests, glioblastoma spatial analysis |
| Extended | `src/*.py`, `figures/` | DepMap and GDSC, lymph node spatial map, single cells, ablation, survival, synthetic validation |

[ARCHITECTURE.md](ARCHITECTURE.md) describes how each one works.

## Reproduce

```bash
conda env create -f environment.yml    # or: make setup
make test                              # 12 unit tests, no data download
make all                               # download data, run the analyses, build the figures
```

`make all` runs the extended track and downloads several gigabytes. The steps are also available separately as `make data`,
`make harmonize`, `make analysis` and `make figures`. Core-track scripts run on their own:

```bash
python scripts/04_validate_beataml.py    # score against patient response
python scripts/08_discrimination.py      # comparison with simpler predictors
python scripts/11_spec_curve.py          # specification curve
```

[`data/raw/MANIFEST.md`](data/raw/MANIFEST.md) records where each dataset comes from.

## Repository

```
src/atap/       core library
src/            extended-track modules
scripts/        core-track scripts, numbered in order
figures/        figure generators
outputs/        extended-track figures, tables and logs
results/        core-track results
acquisition/    plans for functional data and the bench test
paper/          manuscript and poster
docs/           methods, decisions, limitations and open questions
tests/          unit tests
```

## Open questions

[docs/BLOCKERS.md](docs/BLOCKERS.md) lists what the project still needs: functional BH3-profiling data, a bone-marrow
spatial dataset, one [pre-registered bench test](acquisition/validation_plan_prereg.md), and a review of patent scope.
