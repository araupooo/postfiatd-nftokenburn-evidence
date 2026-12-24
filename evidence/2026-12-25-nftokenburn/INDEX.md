# Claim index — NFTokenBurn

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.
Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`. NFTokenBurn.cpp/.h,
NFTokenUtils.cpp/.h, and Transactor.cpp/.h are
transactor-detail files unless pathed.

| Claim | Citation; harness case | Expected | Status |
|---|---|---|---|
| ttNFTOKEN_BURN=26 delegatable, NFTokenID required, Owner optional (A1) | transactions.macro:353-360; tx_format_type26_delegatable_required_optional | format | verified |
| No specific flags, universal mask only (A1) | NFTokenBurn.h:27-44; Transactor.cpp:303-306; flags_universal_only_mask | temINVALID_FLAG | verified |
| featureNonFungibleTokensV1 off (A1) | transactions.macro:355; Transactor.h:412-420; feature_v1_off_disabled | temDISABLED | verified |
| No checkExtraFeatures gate beyond V1 (A1) | NFTokenBurn.h:27-44; Transactor.h:375-379,422-423; no_extra_feature_gate_beyond_v1 | tesSUCCESS | verified |
| Own preflight always succeeds (A3) | NFTokenBurn.cpp:29-33; preflight_always_success | tesSUCCESS | verified |
| flagBurnable 0x0001 in first 2 ID bytes (A1) | nft.h:53,59-65; token_id_flag_burnable_bit | bit | verified |
| Issuer AccountID at ID offset 4 (A1) | nft.h:119-123; token_id_issuer_offset4 | issuer | verified |
| ltNFTOKEN_PAGE=0x0050 fields (A2) | ledger_entries.macro:108-114; lt_nftoken_page_fields | object | verified |
| ltNFTOKEN_OFFER=0x0037 fields (A2) | ledger_entries.macro:45-55; lt_nftoken_offer_fields | object | verified |
| maxDeletableTokenOfferEntries=500, page cap 32 (A2) | Protocol.h:66,74-75; max_deletable_offer_entries_500 | 500 | verified |
| Owner defaults to sfAccount (A3) | NFTokenBurn.cpp:38-43; preclaim_owner_defaults_to_account | tesSUCCESS | verified |
| sfOwner used for lookup when present (A3) | NFTokenBurn.cpp:38-45; preclaim_owner_field_used_for_lookup | tesSUCCESS | verified |
| Token not in owner directory (A3) | NFTokenBurn.cpp:45-46; TER.h:306; preclaim_token_not_found_no_entry | tecNO_ENTRY | verified |
| Owner burns non-burnable token (A3) | NFTokenBurn.cpp:48-50; preclaim_owner_burns_nonburnable | tesSUCCESS | verified |
| Issuer burns burnable token of another owner (A3) | NFTokenBurn.cpp:50-56; preclaim_issuer_burnable_ok | tesSUCCESS | verified |
| Issuer burns non-burnable token (A3) | NFTokenBurn.cpp:52-53; preclaim_issuer_nonburnable_no_permission | tecNO_PERMISSION | verified |
| Authorized minter burns burnable token (A3) | NFTokenBurn.cpp:55-63; preclaim_minter_burnable_ok | tesSUCCESS | verified |
| Third party, minter is someone else (A3) | NFTokenBurn.cpp:58-62; preclaim_third_party_burnable_no_permission | tecNO_PERMISSION | verified |
| Third party, minter field absent (A3) | NFTokenBurn.cpp:60-62; preclaim_minter_absent_no_permission | tecNO_PERMISSION | verified |
| Issuer account missing skips minter check (A3) | NFTokenBurn.cpp:58-63; preclaim_issuer_account_missing_skips_minter_check | tesSUCCESS | verified |
| Existence checked before authorization (A3) | NFTokenBurn.cpp:45-53; preclaim_existence_before_permission | tecNO_ENTRY | verified |
| Burnable flag checked before minter auth (A3) | NFTokenBurn.cpp:52-62; preclaim_flag_before_minter_authorization | tecNO_PERMISSION | verified |
| V1_2 off, 501 buy offers (A3) | NFTokenBurn.cpp:67-72; NFTokenUtils.cpp:660-665; preclaim_v12_off_501_offers_too_big | tefTOO_BIG | verified |
| V1_2 off, exactly 500 offers (A3) | NFTokenUtils.cpp:654-679; preclaim_v12_off_500_offers_ok | tesSUCCESS | verified |
| V1_2 off, buys+sells cumulative over 500 (A3) | NFTokenUtils.cpp:659-677; preclaim_v12_off_cumulative_buys_plus_sells | tefTOO_BIG | verified |
| V1_2 on, offer count does not block (A3) | NFTokenBurn.cpp:67-74; preclaim_v12_on_many_offers_ok | tesSUCCESS | verified |
| findToken: no candidate page (A4) | NFTokenUtils.cpp:559-569; find_token_no_candidate_page_none | none | verified |
| findToken: candidate page without token (A4) | NFTokenUtils.cpp:571-579; find_token_candidate_page_without_token_none | none | verified |
| removeToken: no page (A4) | NFTokenUtils.cpp:388-394; remove_token_no_page_no_entry | tecNO_ENTRY | verified |
| removeToken: token not in page (A4) | NFTokenUtils.cpp:407-417; remove_token_not_in_page_no_entry | tecNO_ENTRY | verified |
| Remove leaves non-empty page, no merge (A4) | NFTokenUtils.cpp:444-467; remove_token_nonempty_page_no_owner_count_change | owner count 0 | verified |
| Remove, merge with prev page (A4) | NFTokenUtils.cpp:454-465; remove_token_nonempty_merge_prev_owner_count_minus1 | owner count -1 | verified |
| Remove, merge with both neighbours (A4) | NFTokenUtils.cpp:454-465; remove_token_nonempty_merge_both_owner_count_minus2 | owner count -2 | verified |
| Remove empties page, page erased (A4) | NFTokenUtils.cpp:510-556; remove_token_empty_page_erased_owner_count_minus1 | owner count -1 | verified |
| Empty last page, fixNFTokenPageLinks copies prev (A4) | NFTokenUtils.cpp:479-507; remove_token_empty_last_page_fixlinks_copies_prev | copy prev, -1 | verified |
| Empty page plus neighbour merge (A4) | NFTokenUtils.cpp:533-554; remove_token_empty_merge_neighbours_owner_count_minus2 | owner count -2 | verified |
| Apply removal failure passthrough (A5) | NFTokenBurn.cpp:81-89; apply_remove_failure_passthrough | passthrough | verified |
| sfBurnedNFTokens absent increments to 1 (A5) | NFTokenBurn.cpp:91-97; apply_burned_count_from_absent | 1 | verified |
| sfBurnedNFTokens existing increments (A5) | NFTokenBurn.cpp:94-95; apply_burned_count_increment_existing | 42 | verified |
| Issuer account missing: no counter, still success (A5) | NFTokenBurn.cpp:91-97; apply_issuer_account_missing_no_increment | tesSUCCESS | verified |
| V1_2 on: sells first, 500 cap, buys untouched (A5) | NFTokenBurn.cpp:99-117; apply_v12_on_sell_priority_cap500 | 500 sell / 0 buy | verified |
| V1_2 on: 300 sells + 200 of 400 buys (A5) | NFTokenBurn.cpp:105-116; apply_v12_on_sell300_buy400_deletes500_total | 500 total | verified |
| V1_2 on: exactly 500 sells, no buy deletion (A5) | NFTokenBurn.cpp:110-116; apply_v12_on_sell500_no_buy_deletion | 500 / 0 | verified |
| V1_2 off: all offers deleted (A5) | NFTokenBurn.cpp:118-130; apply_v12_off_deletes_all_offers | all | verified |
| deleteTokenOffer dirs + owner count -1 (A5) | NFTokenUtils.cpp:689-713; delete_offer_owner_count_and_directories | -1 | verified |
| deleteTokenOffer wrong object type (A5) | NFTokenUtils.cpp:684-685; delete_offer_wrong_type_false | false | verified |
| removeTokenOffersWithLimit limit 0 (A5) | NFTokenUtils.cpp:610-611,646-649; remove_offers_limit_zero_deletes_none | 0 | verified |
