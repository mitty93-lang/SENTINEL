# DisruptionFloorReview v0.1.0

Review whether a proposed Kubernetes PodDisruptionBudget arithmetic target meets a workload owner’s policy floor. Uses saved replica counts and one declared minAvailable or maxUnavailable value per workload. Rounds percentage values upward as documented. It does not inspect selectors, controller support, healthy pods, or live eviction behavior and does not access a cluster.

Run `python -I tool.py example.json` with Python 3.10+. At 3 replicas, maxUnavailable 33% rounds to one, leaving two; 34% rounds to two, leaving one and falling below the fixture’s floor of two. Exit 0 no policy mismatch, 1 review, 2 invalid input.

[Kubernetes PodDisruptionBudget documentation](https://kubernetes.io/docs/tasks/run-application/configure-pdb/). Catalogue SEN-OF-11-02, container security review extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
