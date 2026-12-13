# OriginSpool v0.1.0

## About

OriginSpool records the exact files a build team hands off and checks the recipient's copy against that record. It gives release engineers, incident responders, and software supply-chain reviewers a local way to find missing, replaced, or added files before an artifact moves to staging or review. The source and executable ZIP are public under the SENTINEL attribution license so teams can inspect the hashing rules, rerun the tests, and integrate the checks into their own release process.

## Quick start

Download the ZIP linked from the [SENTINEL catalogue](https://github.com/mitty93-lang/SENTINEL/blob/main/project/config.json), extract it, and run these commands from the extracted folder. Use Python 3.10 or later on Linux or macOS. No pip packages or network connection are required.

```sh
mkdir -p ./release-files
printf '%s\n' 'Released by the build team' > ./release-files/build.txt
python3 tool.py capture ./release-files --producer "Build team" --reference "build-42" > receipt.json
python3 tool.py verify ./release-files receipt.json
```

The second command prints JSON with `"match": true`, one observed file, and empty change lists. Place the receipt outside the scanned folder. Send the receipt separately through an approved channel, or keep it in a separate trusted build system.

## Use and output

- Capture a quiescent local directory with regular files. OriginSpool includes hidden files, walks nested directories, and hashes bytes with SHA-256 in bounded chunks. Names are relative and case-sensitive. It records byte counts and sorts output keys, so the same content and supplied labels produce the same receipt after a move.
- Verify with the original receipt. Exit code `0` means every regular file matched; `1` identifies differences in `changed`, `missing`, `unexpected` or `unsupported`; `2` means the input or scan was invalid. Keep stderr for attribution and error details; stdout contains JSON.
- A symlink, special file, or mount on another device is reported without reading it. Release folders with these entries cannot produce a receipt. Each scan accepts up to 100,000 filesystem entries at up to 32 path components. Keep receipt JSON under 64 MiB.
- The `producer` and `reference` fields are labels supplied by the source. Confirm who issued the receipt through your existing trusted delivery or signature process. OriginSpool compares file names, sizes, and bytes; permissions, ownership, and timestamps are not compared across copies.

Run `python3 -m unittest -v` to replay the checks, including changed bytes, a relocated copy, symlinks, FIFOs, and a 10,000-file handoff.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT). See [LICENSE](LICENSE) and [NOTICE](NOTICE).
