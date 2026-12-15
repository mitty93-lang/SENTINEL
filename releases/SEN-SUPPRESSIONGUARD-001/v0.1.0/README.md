# SuppressionGuard v0.1.0

Check whether a planned single-total aggregate table accidentally makes any suppressed cell exactly inferable from its public total, disclosed cells and public bounds. Reports counts of reconstructable cells, without emitting their identifiers, values, or narrowed bounds. Use this on a release draft before publication.

Run `python -I tool.py example.json` with Python 3.10+. Supply nonoverlapping, exhaustive integer cells and publicly known bounds for hidden cells only. The sample leaves multiple possibilities for both suppressed cells. Tightening one bound makes both exactly inferable and is flagged. Exit 0 nothing uniquely determined in this model, 1 inference risk or inconsistent counts, 2 invalid packet.

This models one sum constraint per table. It does not test cross-table linkage, privacy guarantees, or plausible inference using additional data. Catalogue SEN-OF-18-02, aggregate public accountability extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
