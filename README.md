# Postfiatd NFTokenBurn evidence pack

NFTokenBurn transactor rules at a pinned commit: transaction
format and featureNonFungibleTokensV1 gate, universal-only
flags, unconditional preflight, preclaim token existence
and owner/issuer/minter authorization (burnable flag,
missing-issuer edge case), offer-count cap without
fixNonFungibleTokensV1_2, apply page removal and
owner-count effects, burned-token counter, sell-first
500-offer cleanup cap with the fix (unlimited without),
and result codes.
Evidence: `evidence/2026-12-25-nftokenburn/` (REPORT.md,
INDEX.md, harness/model.py, scripts/verify-upstream-pin.sh,
unedited logs, MANIFEST.sha256, clean-clone transcript
archived in repo; the clean-clone check also runs in
CI). CI: harness, upstream pin, manifest, tamper
detection, clean clone; separate tamper-abort
expected-failure workflow. `ci-evidence.md` at the
repository root archives the verification evidence for
this pack: harness result and digest, manifest and
tamper checks, and clean-clone evidence.
