# FirmwareFloorReceipt v0.1.0

Review saved administrative firmware release floor declarations for both active and recovery slots. The offline report distinguishes absent receipts from submitted counters below the approved floor. It does not read firmware, inspect devices, write counters, or measure whether a device enforces the policy.

Run `python -I tool.py example.json` on Python 3.10+. Supply a JSON packet in the bundled shape. Compare only counters from the same approved component/versioning scheme; these are declared nonnegative security counters, not dotted firmware versions. Null means no evidence. Exit 0 all counters at or above floor, exit 1 review, exit 2 invalid. The example active/recovery counters 45/42 both meet floor 42; change recovery to 41 to see a review result.

Catalogue SEN-OF-12-02, firmware security assessment extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
