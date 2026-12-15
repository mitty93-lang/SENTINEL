# QuorumZoneReview v0.1.0

Cloud architecture reviewers can check an exported or manually declared voting group for a single-zone availability risk before signing off on a topology. The report separates the healthy baseline from the members remaining after each individual zone is removed. It keeps the majority threshold tied to configured voters, including unhealthy ones.

Run `python -I tool.py example.json` after extracting. Python 3.10+, standard library only. The fixture has three healthy voters in separate zones; any single-zone loss leaves two voters and a majority. Moving the third voter into the first zone leaves only one after loss of that zone, reported as `zone_loss_below_majority`.

Input is JSON: integer `schema: 1`, a nonempty `groups` array, and for each group a `group` identifier and a `members` array. Each voting member has a unique local `id`, `zone` identifier, and Boolean `healthy` receipt. Use only voting members; do not include learners or witnesses that do not vote. Use a coherent point-in-time inventory. Reports contain group/zone labels but never voter IDs.

Exit 0: every group retains majority in all declared single-zone scenarios. Exit 1: baseline or zone-loss review needed. Exit 2: malformed input. Static count review only: no cluster access, state change or protocol simulation; it does not establish election behavior or failover performance.

Catalogue: SEN-OF-11-03, Cloud architecture assessment (existing coverage extension). Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
