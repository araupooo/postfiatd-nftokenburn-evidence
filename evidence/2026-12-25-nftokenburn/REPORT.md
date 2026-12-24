# Postfiatd NFTokenBurn evidence pack

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`. [FAKTA] Every source claim below
was read at that commit in a local checkout and cited by
file and line. [ANALISIS] The harness is a synthetic branch
model of those citations; it does not execute postfiatd.
[ESTIMASI] No live-network quantities are estimated.

Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`. NFTokenBurn.cpp/.h,
NFTokenUtils.cpp/.h, and Transactor.cpp/.h are
transactor-detail files unless pathed.

## A1. Transactor, format, flags, feature gate

[FAKTA] `ttNFTOKEN_BURN` is transaction type 26, delegatable,
gated on `featureNonFungibleTokensV1`, marked
`changeNFTCounts`, with `sfNFTokenID` required and
`sfOwner` optional
(`include/xrpl/protocol/detail/transactions.macro:353-360`).
The class derives from `Transactor`, uses a `Normal`
consequences factory, and declares only `preflight`,
`preclaim`, and `doApply` (`NFTokenBurn.h:27-44`).
[FAKTA] The gate runs before the transactor's own
preflight: `invokePreflight` returns `temDISABLED` when the
transaction type's feature is not enabled, then when
`checkExtraFeatures` fails, then flag-mask preflight, then
`T::preflight` (`Transactor.h:412-431`). NFTokenBurn
declares no `checkExtraFeatures` override
(`NFTokenBurn.h:27-44`), so the base implementation
returning `true` applies (`Transactor.h:375-379`).
[ANALISIS] There is therefore no second amendment gate in
preflight; `fixNonFungibleTokensV1_2` changes preclaim and
apply behaviour instead (A3, A5), it does not gate the
transaction type. `featureNonFungibleTokensV1` is declared
supported, obsolete (`features.macro:141` in
`include/xrpl/protocol/detail/`), and
`fixNonFungibleTokensV1_2` supported, default-yes
(`features.macro:89`); those declarations alone do not
establish enablement on any live network.
[FAKTA] There are no NFTokenBurn-specific flags: the class
declares no `getFlagsMask` override (`NFTokenBurn.h:27-44`),
so the base `Transactor::getFlagsMask` returning
`tfUniversalMask` applies (`Transactor.cpp:303-306`).
[FAKTA] Field numbers: `sfNFTokenID` is UINT256 field 10,
`sfOwner` ACCOUNT field 2, `sfNFTokenMinter` ACCOUNT
field 9, `sfBurnedNFTokens` UINT32 field 44
(`include/xrpl/protocol/detail/sfields.macro:112,194,325,332`).
[FAKTA] Token-ID layout used here: flags are the first
2 bytes big-endian, with `flagBurnable` = 0x0001
(`include/xrpl/protocol/nft.h:53,59-65`); the issuer
AccountID starts at byte offset 4 (`nft.h:119-123`).

## A2. NFToken page and offer objects

[FAKTA] Tokens live in `ltNFTOKEN_PAGE` (0x0050) objects
with optional `sfPreviousPageMin`/`sfNextPageMin`, required
`sfNFTokens` array, and required previous-transaction
fields (`include/xrpl/protocol/detail/ledger_entries.macro:108-114`).
A page holds at most `dirMaxTokensPerPage` = 32 tokens
(`include/xrpl/protocol/Protocol.h:66`; split check at
`NFTokenUtils.cpp:94-98`).
[FAKTA] Offers are `ltNFTOKEN_OFFER` (0x0037) objects with
required `sfOwner`, `sfNFTokenID`, `sfAmount`,
`sfOwnerNode`, `sfNFTokenOfferNode`, and optional
`sfDestination`/`sfExpiration`
(`ledger_entries.macro:45-55`).
[FAKTA] The offer-cleanup bound is
`maxDeletableTokenOfferEntries` = 500, commented as the
maximum offers in an offer directory for a token to be
burnable (`Protocol.h:74-75`).

## A3. Preflight and preclaim: existence, authorization, offer cap

[FAKTA] `NFTokenBurn::preflight` unconditionally returns
`tesSUCCESS` (`NFTokenBurn.cpp:29-33`); all field-level
rejection happens in the generic gate/flag mask (A1) or in
preclaim.
[FAKTA] Preclaim resolves the owner as `sfOwner` when
present, otherwise `sfAccount` (`NFTokenBurn.cpp:38-43`),
then requires the token to exist in that owner's directory:
`nft::findToken` returning nothing gives `tecNO_ENTRY`
(code 140, `include/xrpl/protocol/TER.h:306`)
(`NFTokenBurn.cpp:45-46`). Existence is checked before
authorization, so a missing token reports `tecNO_ENTRY`
even for an unauthorized caller.
[FAKTA] The owner can always burn: when owner equals
`sfAccount` no flag, issuer, or minter check runs
(`NFTokenBurn.cpp:48-50`), including for a non-burnable
token. When owner differs from `sfAccount`, the token
must carry `flagBurnable` in its ID, else
`tecNO_PERMISSION` (code 139, `TER.h:305`)
(`NFTokenBurn.cpp:50-53`).
[FAKTA] A non-owner caller who is the issuer (from the
token ID, A1) needs no further check
(`NFTokenBurn.cpp:55-56`). Any other non-owner caller
must be the issuer account's `sfNFTokenMinter`: if the
issuer account exists and its minter field (absent counts
as not equal) differs from the caller, the result is
`tecNO_PERMISSION` (`NFTokenBurn.cpp:55-64`).
[ANALISIS] Edge case in that nesting: if the issuer
account does not exist in the view, the minter check is
skipped entirely, so a burnable token can be burned by a
third party who is neither owner, issuer, nor minter
(`NFTokenBurn.cpp:58-63`). This follows from the source
structure; no test in this pack executes it on a ledger.
[FAKTA] Offer-count guard, only without
`fixNonFungibleTokensV1_2`: preclaim returns
`nft::notTooManyOffers` (`NFTokenBurn.cpp:67-72`), which
sums buy-directory then sell-directory page sizes and
returns `tefTOO_BIG` (`TER.h:184`) as soon as the
cumulative total exceeds 500; exactly 500 passes
(`NFTokenUtils.cpp:654-679`). With the fix enabled,
preclaim returns `tesSUCCESS` regardless of offer count
(`NFTokenBurn.cpp:74`).

## A4. Generic page machinery: find and remove

[FAKTA] `findToken` locates the single candidate page via
`locatePage` (first page key strictly greater than the
token's page key, bounded by the owner's page range;
`NFTokenUtils.cpp:37-49,559-569`), then scans that page's
`sfNFTokens` for an exact `sfNFTokenID` match, returning
nothing when the page is absent or holds no match
(`NFTokenUtils.cpp:571-579`).
[FAKTA] `removeToken` returns `tecNO_ENTRY` when no page
is located (`NFTokenUtils.cpp:388-396`) or when the token
is not in the located page (`NFTokenUtils.cpp:407-417`);
otherwise it erases the token from the page array
(`NFTokenUtils.cpp:419`).
[FAKTA] If the page still holds tokens, it is updated and
merges with the previous and next pages are attempted;
each successful merge decrements the owner's owner count
by one, applied only when the total change is non-zero
(`NFTokenUtils.cpp:444-467`). A burn that leaves a
non-empty, unmerged page therefore changes no owner count.
[FAKTA] If the page becomes empty and has a previous page,
under `fixNFTokenPageLinks` (supported, default-yes,
`features.macro:68`) when the empty page is the last page
its contents are replaced by the previous page's contents
and links, the previous page is erased, and owner count
decrements by one (`NFTokenUtils.cpp:470-507`). Otherwise
the empty page is unlinked from its neighbours and erased,
a neighbour merge is attempted, and owner count
decrements by one plus one more if that merge succeeds
(`NFTokenUtils.cpp:510-556`).
[ANALISIS] Reserve effect is page-granular, not
token-granular: burning one token frees owner-reserve
only when a whole page disappears (empty-page erase or
merge); burning from a page that stays non-empty and
unmerged frees nothing. Exact reserve amounts in drops
are fee-schedule state and are not computed here.

## A5. Apply: removal, burned counter, offer cleanup

[FAKTA] `doApply` first calls `nft::removeToken` for the
owner resolved the same way as preclaim (`sfOwner` if
present, else `sfAccount`) and returns its result
unchanged on failure, with the comment that this should
never happen after preclaim (`NFTokenBurn.cpp:80-89`).
[FAKTA] On success, if the issuer account (from the token
ID) exists, its `sfBurnedNFTokens` is set to its current
value (absent read as 0) plus one and the account is
updated (`NFTokenBurn.cpp:91-97`). A missing issuer
account skips the counter and does not fail the burn.
[FAKTA] Offer cleanup with `fixNonFungibleTokensV1_2`
deletes at most 500 offers in total, sell offers first:
`removeTokenOffersWithLimit` on the sells directory with
limit 500, then on the buys directory with the remaining
allowance only when sells deleted fewer than 500
(`NFTokenBurn.cpp:99-117`). Offers beyond the cap remain
in their directories after a successful burn.
[FAKTA] Without the fix, both directories are emptied
with an effectively unlimited limit
(`std::numeric_limits<int>::max()`)
(`NFTokenBurn.cpp:118-130`), matching the preclaim cap
that keeps that deletion bounded (A3). `doApply` then
returns `tesSUCCESS` (`NFTokenBurn.cpp:132`).
[FAKTA] `removeTokenOffersWithLimit` deletes nothing for
limit 0, walks directory pages, reverse-iterates each
page's offer indexes, and stops once the deleted count
reaches the limit (`NFTokenUtils.cpp:604-652`).
[FAKTA] Each deleted offer is removed from its owner's
directory and from the token's sells or buys directory
(by its `tfSellNFToken` flag), the offer owner's owner
count decrements by one, and the offer object is erased;
a non-offer object returns false
(`NFTokenUtils.cpp:681-714`), which the caller turns into
a thrown runtime error (`NFTokenUtils.cpp:638-643`).
[ANALISIS] Offer cleanup therefore also frees one
owner-reserve increment per deleted offer, credited to
each offer's owner, not to the burner (A4 page effect is
separate and credited to the token owner).

## A6. Result codes and negative cases

[FAKTA] Malformed-class (gate/preflight): `temDISABLED`
(feature gate), `temINVALID_FLAG` (non-universal flag)
(A1; declarations at `TER.h:111,114`). NFTokenBurn's own
preflight adds no further malformed codes (A3).
[FAKTA] Claim/apply-class: `tecNO_ENTRY` (140, token not
in the named owner's directory, or removal race),
`tecNO_PERMISSION` (139, non-owner burn of a non-burnable
token, or caller neither issuer nor minter), and
`tefTOO_BIG` (preclaim offer cap without the V1_2 fix)
(`TER.h:184,305-306`; A3, A5).
[ANALISIS] Negative-case summary: token owned by someone
other than the named owner, issuer/minter burn of a
non-burnable token, third-party burn where the issuer
account exists and names a different (or no) minter, and
more than 500 total offers without
`fixNonFungibleTokensV1_2` all fail in preclaim before
any page is modified; with the fix, excess offers do not
block the burn but survive it past the 500-deletion cap.

## What this does not prove

- The harness is a synthetic branch model of the cited
  lines; it does not execute postfiatd, page splitting or
  merging internals beyond the owner-count deltas,
  `adjustOwnerCount` reserve arithmetic in drops, or
  ledger insertion, and does not observe a ledger.
- Amendment enablement (`featureNonFungibleTokensV1`,
  `fixNonFungibleTokensV1_2`, `fixNFTokenPageLinks`) on
  any live network is not established; both branches of
  each are documented from source.
- Delegation permission semantics for a delegatable
  NFTokenBurn and the `changeNFTCounts` invariant checker
  are cited at format level only, not modelled.
- NFTokenMint/Modify/CreateOffer/CancelOffer/AcceptOffer,
  URI/transfer-fee handling, and metadata behaviour are
  out of scope.
