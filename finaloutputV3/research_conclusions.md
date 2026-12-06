# Final research conclusion — V3
Research question: Do the throughput benefits identified by Yuan et al. persist under time-varying packet loss?

20 of 22 time-varying conditions show significant positive throughput differences after Holm correction. All ten TCP conditions show measured benefits; ten of twelve QUIC conditions show predicted benefits. QUIC CUBIC at 100 ms, 2% loss, CV 0.25 shows predicted degradation; QUIC BBRv1 at the same setting is inconclusive by the primary paired t-test (Wilcoxon sensitivity differs).

19 of 20 matched comparisons with significant constant-loss benefits also show significant time-varying benefits (95%). This is descriptive; constant baselines are reused for multiple CVs. The result supports persistence in most tested conditions, not universal benefit or equivalence of gains.

TCP splitting is directly measured; QUIC splitting is predicted as the minimum of separately measured segment throughputs. Proxy overhead and interactions are not modeled. Matching configured schedules does not guarantee identical packet drops. The reduced grid limits generalization. Nominal confidence intervals are not multiplicity-adjusted.

Replication: preserve the original presentation's separate assessment (117/120 matched, 112/117 non-significant after Holm, 95/117 individual equivalence tests). These replication counts are from the original deck, not independently recalculated here because original comparison inputs are absent from V2.

No test of increased benefit is required. The former change-in-gain test is supplementary only.
