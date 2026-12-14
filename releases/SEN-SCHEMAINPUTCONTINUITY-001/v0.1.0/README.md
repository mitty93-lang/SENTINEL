# SchemaInputContinuity 0.1.0

Compare a local baseline and candidate JSON Schema input contract for backward compatibility: does the candidate still accept every value permitted before? Supports flat objects with `additionalProperties:false`, explicit scalar property types and optional nonempty string enums. Integer-to-number and string enum expansion are compatible. Newly required fields, removal, narrowing and incompatible types flag review. Open objects, references, arrays, nesting and other schema keywords are deliberately rejected. No endpoints, generated requests or validation of user data.

Run `python tool.py example.json` on Python 3.10+. Exit 0 compatible in the supported subset, 1 incompatible, 2 unsupported input.

SEN-OF-08-02; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
