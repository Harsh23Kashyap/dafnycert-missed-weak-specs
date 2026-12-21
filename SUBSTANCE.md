# Substance

## What an expert learns

From the same 404 detections on the Selection Set, a Chao2 estimate of the weak specifications DafnyCert's mutation search missed ranges from 3.5 to 37.2 against the true 27, depending only on which operators count as capture occasions: 6.9 (nominal 95% 1.9 to 25.5) with all 34 operators, 26.9 (12.0 to 60.2) with the 12 deployed ones, and the deployed set's near hit is a property of that chosen cover, since only 30.9% of 100,000 random 12-operator sets (Wilson 95% 30.6% to 31.2%) have an interval that contains their own missed count.

## Strongest objection

The deployed 12 are the operators the tool actually runs, so the 12-operator estimate of 26.9 against 27 is the one that matters, and the other sets are hypothetical. The package answers this in part. Every superset of the deployed 12 keeps all 404 detections, yet coverage of 27 falls from 100% at 12 operators to 0% at 34, and among random 12-operator sets only 47 of 100,000 (0.047%) come as close as the deployed cover. So a user who adds operators to the deployed set, which changes nothing about what is detected, would usually see the estimate fall: the median Chao2 is 26.9 at 12 operators, 10.0 over all supersets and 6.9 at 34. The package cannot say whether the deployed cover's near hit would recur on another cohort: the held-out Transfer Set test did not run, because 2,922 of 3,355 shipped 12-operator records stop at the first confirmed witness. A second objection stays open as well: operators share inputs and code locations, and in the development-slice simulation heterogeneity alone put the Chao2 interval below the truth in 13% to 36% of replicates, so the 34-operator interval containing the 10 class (a) misses does not show that unreachable methods cause the shortfall.

## Auditor verdict

Accept (fix round 1 auditor, re-check after the bench fix, 12 Dec 2026, 22:30 IST). The operator-set result is new to the paper, traced claim by claim to sealed runs and two second implementations, and stated with its limits: one cohort, nominal intervals conditional on the operator set, the Transfer Set test (Part C) and the 4,401-certificate recheck unrun. Not parked as thin.
