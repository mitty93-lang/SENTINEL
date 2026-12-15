# LotSampleConfidence v0.1.0

Size a uniform, without-replacement receiving-lot sample for a hypothetical number of detectable defects. Returns exact probability of finding at least one defect and the smallest sample meeting the supplied detection target. This is planning arithmetic, not a statement about an actual lot's defect count, inspection quality, or acceptance.

Run `python -I tool.py example.json` with Python 3.10+. Provide the known lot size, assumed number of defective items, proposed sample size, and target in basis points. For two hypothetical defects among twenty items, a sample of ten gives 29/38 (about 76.3%); it meets 75% but not 80%, which needs eleven. Uniform random selection and detection of each sampled defective item are model assumptions. Exit 0 meets modeled target; 1 review; 2 invalid input.

Catalogue SEN-OF-12-01, hardware security review extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
