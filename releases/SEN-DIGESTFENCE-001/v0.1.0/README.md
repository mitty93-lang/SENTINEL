# DigestFence Python Digest Review 0.1.0

DigestFence reviews direct standard-library hashlib calls in Python source you are authorized to inspect. It identifies legacy digest names (MD4, MD5, SHA, SHA-1), unresolved dynamic algorithms and ambiguous bindings. It separately records explicitly declared non-security uses of legacy digests. The program parses but never imports, executes or rewrites the input, and prints the caller location and classified algorithm without copying source lines or literal inputs.

```sh
python -B tool.py example.py.txt > digest-review.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Supply one UTF-8 Python text file up to 1 MiB and 100,000 syntax nodes. Exit 0 means recognized calls passed this narrow policy; 1 means an item needs review or no direct calls were recognized, and 2 means invalid or unsupported input.

DigestFence recognizes direct calls through module-level imports of hashlib, aliases, and named imported digest functions. For hashlib.new and hashlib.file_digest it checks literal algorithm arguments. Detected rebinding anywhere in the syntax tree makes an alias reviewable rather than guessing its actual lexical or runtime meaning. Indirect wrappers, nested-only imports, dynamic module loading, alternate crypto libraries and runtime monkeypatching are outside coverage. A declared non-security use is a record of an explicit keyword, not independent verification of intent or protection.

[Python hashlib documentation](https://docs.python.org/3/library/hashlib.html). Catalogue: SEN-CY-08-04 Secure application code review. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
