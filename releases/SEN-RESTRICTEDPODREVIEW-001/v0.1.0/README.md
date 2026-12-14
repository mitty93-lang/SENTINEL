# RestrictedPodReview 0.1.0

Review one locally authored Linux v1 Pod declaration against a documented subset of [Kubernetes Restricted controls](https://kubernetes.io/docs/concepts/security/pod-security-standards/). Covers the privilege-escalation setting, non-root settings, seccomp profile type, capability allow/drop lists and privileged setting for regular, init and ephemeral containers. Pod inheritance applies to non-root and seccomp. This is a bounded static declaration review, not admission control, a full Restricted validation or a running workload test. It neither opens images nor uses clusters. Never supply runtime credentials or secret data.

Run `python tool.py example.json` on Python 3.10+. Exit 0 means the subset passed, 1 identifies review findings, and 2 rejects unsupported input.

SEN-OF-11-02; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
