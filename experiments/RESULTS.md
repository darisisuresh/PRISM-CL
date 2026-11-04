# Protocol and result interpretation

The matrix has 65 configurations × 20 seeds = 1,300 runs:
12 core, 8 ablations, 3 matched no-attack controls, 12 additional-attack,
6 quorum, 9 additional heterogeneity, 3 larger-dimension, 3 correlated-outage,
and 9 budget configurations. Main dimension is 12; the larger variant uses 48.
Heterogeneity multipliers are 0, 1 (core), 2 and 4; quorums are 3 through 8.

All sites generate 400 records: 320 train and 80 form site-specific tests.
A separate 2,400-record centered holdout is shared across the matched methods.
No medical dataset is loaded. Data and network RNG streams are documented in code.

Quantization-only and no-clipping controls saturate each coordinate at ±0.20:
the fixed quantizer cannot represent an arbitrary full-precision range.
Screening requires four arrivals. Quorum 3 allows three screened survivors,
but three arrivals are insufficient to invoke screening. The no-post-quorum
ablation retains this four-arrival requirement.

The adaptive attack is a 17-point omniscient same-round finite search. It sees
honest updates and the filter but never common-holdout labels. It largely evades
screening without necessarily destroying clean ranking. It is not a worst-case attack.
Backdoor ASR is measured on triggered common-holdout negatives at threshold 0.5.
No-attack triggered controls are essential because the synthetic trigger itself often
causes positive predictions. Untrained constant predictions at quorum 7/8 must not
be interpreted as successful attack classification.

Equal budgets impose: 10 successful rounds (300-attempt cap), 13,248 modeled
message bytes, or 4.75 modeled seconds. The latter assumes parallel computation,
10 ms local compute and capped synthetic upload delay. CPU execution seconds are
recorded separately. Neither is a hospital-network measurement.

Bytes include attempted value payload plus 64 metadata bytes, including deadline failures.
They omit key exchange, encryption/proofs, TLS/IP framing and retransmissions.
Rates in the source are Mb/s, serialization converts bits to seconds.
Budget checks include indivisible whole rounds, so different methods leave different slack.

AUROC averages tied prediction ranks. AUPRC is grouped-threshold average precision.
ECE uses ten equal-width probability bins. Site gaps are max-minus-min within a run.
Screening rejection rates condition on received vectors; quorum failure alone is
not called detection. Calibration and subgroup values are descriptive synthetic metrics.
All summaries use seed-level means and sample standard deviations; no result is
presented as a clinical finding or preregistered confirmatory comparison.

The SQLite helper uses WAL and FULL synchronous transactions. Abrupt subprocess
exit before commit exposes no new checkpoint; exit after commit preserves it.
This tests a local database boundary, not power-failure durability, cryptographic
authentication, distributed consensus, DP accounting, or full training recovery.
