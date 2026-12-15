# FormLabelReceipt v0.1.0

Review whether a saved HTML form draft has nonempty explicit label text for its inputs, select fields, and textareas. Flags missing or unresolved explicit labels and label targets with ambiguous IDs. Outputs counts, not input values or form contents. It never renders the document, runs scripts, or submits forms.

Run `python -I tool.py example.json` with Python 3.10+. Provide a local JSON wrapper with the static HTML string and opaque document label. The sample passes two explicit labels; changing one target causes one unconfirmed control and one left-over label. Exit 0 controls pass this explicit-label check, 1 review, 2 invalid input. Implicit labels and ARIA names are not assessed; no conclusion about WCAG conformance or rendered content is made.

[W3C explicit label technique H44](https://www.w3.org/WAI/WCAG21/Techniques/html/H44). Catalogue SEN-OF-08-01, web application static assessment extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
