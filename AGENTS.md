# FNZ Swarm implementation

Preserve docs/MASTER_PLAN.md exactly: all 82 IDs and SIOP are frozen. The active
session remains Overseer; start with zero workers and no added API spending.
Use skills/fnz/references/core.md for orchestration work. Delegate a bounded
independent review of substantial changes when available; workers never spawn.
Keep standard-library Python 3.9 compatibility, no mandatory services. Test with
`python3 -m unittest discover -s tests -v` and `python3 scripts/validate.py`.
Use disposable homes for installer tests; global changes need explicit approval.
Do not modify unrelated user configs, installed skills or existing integrations.
Keep private runtime state outside tracked source. Never push protected branches.
