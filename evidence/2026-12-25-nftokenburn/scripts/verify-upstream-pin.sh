#!/usr/bin/env bash
# Fetch postfiatd at the pinned commit, verify HEAD, and grep anchor
# symbols as spot checks. The greps are anchors only: they do not
# verify every line cited in REPORT.md.
set -euo pipefail
PIN=0085a1ff885d6a446369cf73a4430f75af22be55
WORK="$(mktemp -d)"
git init -q "$WORK"
cd "$WORK"
git remote add origin https://github.com/postfiatorg/postfiatd.git
git fetch -q --depth 1 origin "$PIN"
git checkout -q FETCH_HEAD
HEAD_SHA="$(git rev-parse HEAD)"
echo "$HEAD_SHA"
test "$HEAD_SHA" = "$PIN"
echo "PIN VERIFIED: HEAD == $PIN"
grep -n "NFTokenBurn::preflight" src/xrpld/app/tx/detail/NFTokenBurn.cpp
grep -n "NFTokenBurn::preclaim" src/xrpld/app/tx/detail/NFTokenBurn.cpp
grep -n "NFTokenBurn::doApply" src/xrpld/app/tx/detail/NFTokenBurn.cpp
grep -n "TRANSACTION(ttNFTOKEN_BURN, 26, NFTokenBurn," include/xrpl/protocol/detail/transactions.macro
grep -n "flagBurnable = 0x0001" include/xrpl/protocol/nft.h
grep -n "maxDeletableTokenOfferEntries = 500" include/xrpl/protocol/Protocol.h
grep -n "tecNO_ENTRY = 140" include/xrpl/protocol/TER.h
grep -n "tecNO_PERMISSION = 139" include/xrpl/protocol/TER.h
grep -n "LEDGER_ENTRY(ltNFTOKEN_PAGE, 0x0050" include/xrpl/protocol/detail/ledger_entries.macro
grep -n "removeTokenOffersWithLimit" src/xrpld/app/tx/detail/NFTokenUtils.cpp
echo "UPSTREAM PIN CHECK PASS"
