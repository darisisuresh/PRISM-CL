# PRISM-CL

![Visibility](https://img.shields.io/badge/visibility-private-important)
![Python](https://img.shields.io/badge/python-3.14-blue)
![Data](https://img.shields.io/badge/data-synthetic_only-blue)
![License](https://img.shields.io/badge/license-proprietary-lightgrey)

Private reproducibility companion for a proposed federated clinical-learning architecture.
The artifact evaluates a **clear-update synthetic prototype**. Patient records, manuscripts,
review conversations, and raw integrity reports are excluded.

The completed study contains **1,300 runs**, **65 configurations**, and **20 matched seeds**.
It includes fixed and additional poisoning attacks, component ablations, quorum and
heterogeneity sweeps, correlated outages, and equal-resource controls.

## Architecture

![Architecture and trust boundaries](figures/architecture_v3.png)

Solid blue boxes identify simulator functions. Dashed boxes and connections identify
proposed services or unimplemented integrations. The SQLite ledger is tested separately;
it is not integrated into the training path.

## Main results

The following are means over 20 seeds, under combined fixed poisoning, independent
outages, and constrained synthetic bandwidth.

| Method | AUROC | Committed rounds out of 25 | Modeled message bytes |
|---|---:|---:|---:|
| FedAvg | 0.489 | 24.90 | 23,960 |
| ClippedMean | 0.813 | 24.90 | 23,960 |
| PRISM-v2 | 0.841 | 10.05 | 13,178 |

Screening retains discrimination for this fixed attack but reduces training availability.
Adaptive updates largely evade screening, and strong heterogeneity reverses the advantage
over clipping alone. Modeled byte savings do not imply lower bytes per successful round.

These outcomes do not establish clinical efficacy, differential privacy, cryptographic
confidentiality, or production network performance.

## Install and verify

Tested with Python 3.14. From the repository root:

    python -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python scripts/check_privacy.py
    cd experiments
    python -m pytest -q test_experiment.py
    OPENBLAS_NUM_THREADS=1 python verify_artifact.py

Verify the untouched checkout **before** regenerating results. The verifier checks file
hashes and independently reruns every numerical experiment. Recorded CPU timings vary
by machine and are excluded from numerical comparisons.

To regenerate explicitly, from experiments/:

    OPENBLAS_NUM_THREADS=1 python experiment.py

Regeneration changes CPU fields and can invalidate packaged hashes. For figures, from
the repository root:

    python figures/draw_architecture.py
    python figures/make_figures.py

The architecture is the corrected v3 drawing. The other figure script regenerates the
round workflow and quorum plot. No manuscript-rendering tools are required.

## Artifact map

| Location | Contents |
|---|---|
| experiments/experiment.py | Data/event generator, policies, attacks, metrics, and matrix |
| experiments/results_v2.csv | All 1,300 seed-level results |
| experiments/summary_v2.json | All 65 configuration summaries |
| experiments/verify_artifact.py | File integrity and independent numerical verification |
| experiments/recovery.py | Auxiliary local SQLite checkpoint/replay prototype |
| experiments/test_experiment.py | 14 metric, budget, screening, and recovery tests |
| experiments/legacy_* | Earlier 180-run experiment, kept separate |
| experiments/RESULTS.md | Protocol details and interpretation boundaries |
| figures/ | Corrected architecture, workflow, quorum plot, and drawing sources |
| evidence/validation_summary.json | Sanitized validation status and limitations |
| scripts/check_privacy.py | Tracked-file privacy check |

## Validation

- 14 artifact tests passed.
- All 1,300 numerical runs reproduced within tolerance; CPU timing excluded.
- AEGIS source tests: 284 passed.
- Final manuscript scan: low overall risk; 18 of 18 references validated.
- Plagiarism matching remains inconclusive without an independent comparison corpus.
- Automated writing signals do not prove authorship.

The evidence summary contains aggregate statuses only. The manuscript and raw AEGIS
outputs remain outside this repository.

## Access and limitations

This repository is private. GitHub Pages is disabled; no research website is published.
Access is controlled through the owner's GitHub repository settings.

No approved clinical dataset, formal DP accountant, audited secure-aggregation stack,
measured hospital WAN experiment, or integrated private recovery is supplied.

## Citation

    @misc{darisi_prism_cl_artifact,
      author = {Darisi, Suresh kumar},
      title = {PRISM-CL: Synthetic Federated Learning Reproducibility Evidence},
      year = {2026},
      howpublished = {Private research artifact},
      url = {https://github.com/darisisuresh/PRISM-CL}
    }

## Author

**Suresh kumar Darisi**

## License

Proprietary; all rights reserved. See [LICENSE](LICENSE).
