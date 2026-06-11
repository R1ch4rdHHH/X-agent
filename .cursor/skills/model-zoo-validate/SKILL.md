---
name: model-zoo-validate
description: Validation ladder L0-L4 for Model Zoo v2 catalog bundles.
---

# Model Zoo Validate

| Level | Check |
|-------|--------|
| L0 | AST + security; train.py only whitelisted functions changed |
| L1 | py_compile model.py + train.py |
| L2 | train.py --dry_run |
| L3 | TaskContractVerifier — uplift needs treatment + evaluation layout |
| L4 | QiniSanityVerifier — shard probe for treatment columns |

Fail → repair (bounded) or on_exceed reject.
