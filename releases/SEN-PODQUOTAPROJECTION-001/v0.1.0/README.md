# PodQuotaProjection 0.1.0

Project explicitly requested CPU and memory for authored Pod JSON and a declared replica count. For each resource the larger of regular container sum and sequential init peak is used, then declared overhead is added. Reference: [Kubernetes effective Pod requests and limits](https://kubernetes.io/docs/concepts/resource-management/effective-pod-requests-limits/). Supports a bounded subset: integer CPU cores or millicores, integer memory bytes or Ki/Mi/Gi, no restartable init sidecars, Pod-level resources, ephemeral containers, admission defaults, or other resources. This projects stated requests, not cluster admission or measured load.

Run `python tool.py example.json`; exit 0 fits, 1 exceeds a stated budget, 2 unsupported input. No API, endpoints, credentials or workload execution.

SEN-OF-11-02; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
