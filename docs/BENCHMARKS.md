# Benchmark evidence

Run `python3 benchmarks/measure.py` for a bounded 1,000-sample deterministic
routing microbenchmark. [Recorded local result](benchmark-local.json) measures
in-process median/p95 latency, process peak RSS and source storage. These are
helper overhead observations, not subscription savings or end-to-end app idle
measurements. Source size includes the supplied logo and documentation.

No routing-only model call, paid API request or background FNZ process is needed.
A temporary native discovery subprocess was explicitly terminated. Native Codex
quality/tokens/allowance baseline remains unavailable. Unknown is recorded as null.

Pending equivalent-task scenarios: native Codex, SOLO, ECONOMY, BALANCED,
PERFORMANCE, skills, optional knowledge, full system and compensated Overseer.
Use identical starting repo/model/effort/task/acceptance criteria; record correctness,
regressions, retries, latency, observable tokens, real API charges, CPU/RAM/storage,
interventions, retrieval/discovery overhead and recovery. Separate model changes
from orchestration effects. Do not run expensive comparisons without a bounded
budget. Establish thresholds from actual comparable baselines, not invented targets.
