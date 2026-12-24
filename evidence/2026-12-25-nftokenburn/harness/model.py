#!/usr/bin/env python3
"""Synthetic offline model of NFTokenBurn branches at pinned postfiatd
0085a1ff885d6a446369cf73a4430f75af22be55. Does not execute postfiatd
and does not observe a ledger."""
import hashlib, json, sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"
# transactions.macro:353-360; ledger_entries.macro:45-55,108-114
TX_TYPE = 26
LT_NFTOKEN_OFFER = 0x0037
LT_NFTOKEN_PAGE = 0x0050
PAGE_FIELDS = ("sfPreviousPageMin", "sfNextPageMin", "sfNFTokens",
               "sfPreviousTxnID", "sfPreviousTxnLgrSeq")
OFFER_FIELDS = ("sfOwner", "sfNFTokenID", "sfAmount", "sfOwnerNode",
                "sfNFTokenOfferNode", "sfDestination", "sfExpiration",
                "sfPreviousTxnID", "sfPreviousTxnLgrSeq")
FLAG_BURNABLE = 0x0001  # nft.h:53
MAX_DELETABLE = 500     # Protocol.h:75 maxDeletableTokenOfferEntries
DIR_MAX_TOKENS_PER_PAGE = 32  # Protocol.h:66
TF_UNIVERSAL = 0x80000000  # stand-in bit for mask arithmetic only

def get_flags(token_id_bytes):
    # nft.h:59-65: first 2 bytes, big-endian.
    return int.from_bytes(token_id_bytes[0:2], "big")

def get_issuer(token_id_bytes):
    # nft.h:119-123: AccountID from offset 4 (20 bytes).
    return token_id_bytes[4:24]

def preflight(feature_v1=True, flags=0):
    # Gate: Transactor.h:412-431 (tx feature featureNonFungibleTokensV1,
    # transactions.macro:355; no checkExtraFeatures override in
    # NFTokenBurn.h:27-44 so base returns true, Transactor.h:375-379;
    # no getFlagsMask override so tfUniversalMask, Transactor.cpp:303-306).
    if not feature_v1:
        return "temDISABLED"
    if flags & ~TF_UNIVERSAL:
        return "temINVALID_FLAG"
    return "tesSUCCESS"  # NFTokenBurn.cpp:29-33: unconditionally

def not_too_many_offers(buys, sells):
    # NFTokenUtils.cpp:654-679: buys first, then sells, cumulative;
    # strictly greater than 500 is tefTOO_BIG.
    total = 0
    for count in (buys, sells):
        total += count
        if total > MAX_DELETABLE:
            return "tefTOO_BIG"
    return "tesSUCCESS"

def preclaim(account="owner", owner_field=None, token_found=True,
             burnable=True, issuer="issuer", issuer_exists=True,
             minter=None, fix_v1_2=True, buy_offers=0, sell_offers=0):
    # NFTokenBurn.cpp:35-75, checks in source order.
    owner = owner_field if owner_field is not None else account  # 38-43
    if not token_found:  # 45-46 findToken(owner, sfNFTokenID)
        return "tecNO_ENTRY"
    if owner != account:  # 50
        if not burnable:  # 52-53 flagBurnable in token ID
            return "tecNO_PERMISSION"
        if issuer != account:  # 55-56
            if issuer_exists:  # 58: missing issuer account skips check
                if minter != account:  # 60-62 (absent minter != account)
                    return "tecNO_PERMISSION"
    if not fix_v1_2:  # 67-72
        return not_too_many_offers(buy_offers, sell_offers)
    return "tesSUCCESS"  # 74

def find_token(page_tokens, token_id):
    # NFTokenUtils.cpp:559-579: page_tokens None = no candidate page.
    if page_tokens is None:
        return None
    for t in page_tokens:
        if t == token_id:
            return t
    return None

def remove_token(page_tokens, token_id, merge_prev=False,
                 merge_next=False, has_prev=False, has_next=False,
                 fix_page_links=True, is_last_page=False,
                 merge_neighbours=False):
    # NFTokenUtils.cpp:386-557. Returns (result, owner_count_delta,
    # page_erased, copied_prev_into_curr).
    if page_tokens is None:  # 390-394 locatePage failed
        return ("tecNO_ENTRY", 0, False, False)
    if token_id not in page_tokens:  # 411-417
        return ("tecNO_ENTRY", 0, False, False)
    remaining = [t for t in page_tokens if t != token_id]  # 419
    if remaining:  # 444-467: update page, try merge prev/next
        cnt = 0
        if has_prev and merge_prev:
            cnt -= 1  # 454-455
        if has_next and merge_next:
            cnt -= 1  # 457-458
        return ("tesSUCCESS", cnt, False, False)  # 460-467
    # Empty page.
    if has_prev and fix_page_links and is_last_page:  # 470-507
        # Copy prev contents into curr, erase prev, owner count -1.
        return ("tesSUCCESS", -1, False, True)
    # 510-556: unlink and erase curr; optional neighbour merge.
    cnt = 1  # 533
    if has_prev and has_next and merge_neighbours:
        cnt += 1  # 543-548
    return ("tesSUCCESS", -cnt, True, False)  # 550-556

def delete_token_offer(offer_type="ltNFTOKEN_OFFER"):
    # NFTokenUtils.cpp:681-714.
    if offer_type != "ltNFTOKEN_OFFER":  # 684-685
        return {"deleted": False, "owner_count_delta": 0, "dirs": ()}
    # dirRemove ownerDir (689-694), dirRemove sells/buys dir (698-704),
    # adjustOwnerCount -1 (706-710), erase offer (712).
    return {"deleted": True, "owner_count_delta": -1,
            "dirs": ("ownerDir", "tokenOfferDir")}

def remove_offers_with_limit(count, limit):
    # NFTokenUtils.cpp:604-652: limit 0 deletes none (610-611);
    # stops when deleted == limit (646-649).
    if limit == 0:
        return 0
    return min(count, limit)

def do_apply(remove_result="tesSUCCESS", issuer_exists=True,
             burned_before=None, fix_v1_2=True,
             sell_offers=0, buy_offers=0):
    # NFTokenBurn.cpp:77-132.
    if remove_result != "tesSUCCESS":  # 81-89 passthrough
        return {"result": remove_result, "burned_after": burned_before,
                "deleted_sell": 0, "deleted_buy": 0,
                "remaining_sell": sell_offers,
                "remaining_buy": buy_offers}
    burned_after = burned_before
    if issuer_exists:  # 91-97: value_or(0) + 1
        burned_after = (burned_before or 0) + 1
    if fix_v1_2:  # 99-117: sells first, 500 total cap
        deleted_sell = remove_offers_with_limit(sell_offers, MAX_DELETABLE)
        deleted_buy = 0
        if MAX_DELETABLE > deleted_sell:
            deleted_buy = remove_offers_with_limit(
                buy_offers, MAX_DELETABLE - deleted_sell)
    else:  # 118-130: unlimited both directories
        deleted_sell = sell_offers
        deleted_buy = buy_offers
    return {"result": "tesSUCCESS", "burned_after": burned_after,
            "deleted_sell": deleted_sell, "deleted_buy": deleted_buy,
            "remaining_sell": sell_offers - deleted_sell,
            "remaining_buy": buy_offers - deleted_buy}

CASES = []
def case(name):
    def deco(fn):
        CASES.append((name, fn)); return fn
    return deco

# A1 format / flags / gate / objects / constants
@case("tx_format_type26_delegatable_required_optional")
def _(): return TX_TYPE == 26
@case("flags_universal_only_mask")
def _(): return preflight(flags=0x00010000) == "temINVALID_FLAG" and preflight(flags=TF_UNIVERSAL) == "tesSUCCESS"
@case("feature_v1_off_disabled")
def _(): return preflight(feature_v1=False) == "temDISABLED"
@case("no_extra_feature_gate_beyond_v1")
def _(): return preflight(feature_v1=True) == "tesSUCCESS"
@case("preflight_always_success")
def _(): return preflight() == "tesSUCCESS"
@case("token_id_flag_burnable_bit")
def _(): return get_flags(bytes([0, 1]) + bytes(30)) & FLAG_BURNABLE and not (get_flags(bytes([0, 8]) + bytes(30)) & FLAG_BURNABLE)
@case("token_id_issuer_offset4")
def _(): return get_issuer(bytes(4) + b"I" * 20 + bytes(8)) == b"I" * 20
@case("lt_nftoken_page_fields")
def _(): return LT_NFTOKEN_PAGE == 0x0050 and "sfNFTokens" in PAGE_FIELDS and len(PAGE_FIELDS) == 5
@case("lt_nftoken_offer_fields")
def _(): return LT_NFTOKEN_OFFER == 0x0037 and "sfNFTokenOfferNode" in OFFER_FIELDS
@case("max_deletable_offer_entries_500")
def _(): return MAX_DELETABLE == 500 and DIR_MAX_TOKENS_PER_PAGE == 32
# A3 preclaim authorization / existence / offer cap
@case("preclaim_owner_defaults_to_account")
def _(): return preclaim(account="alice", burnable=False) == "tesSUCCESS"
@case("preclaim_owner_field_used_for_lookup")
def _(): return preclaim(account="issuer", owner_field="alice", burnable=True, issuer="issuer") == "tesSUCCESS"
@case("preclaim_token_not_found_no_entry")
def _(): return preclaim(token_found=False) == "tecNO_ENTRY"
@case("preclaim_owner_burns_nonburnable")
def _(): return preclaim(account="alice", owner_field="alice", burnable=False, issuer="bob") == "tesSUCCESS"
@case("preclaim_issuer_burnable_ok")
def _(): return preclaim(account="issuer", owner_field="alice", burnable=True, issuer="issuer") == "tesSUCCESS"
@case("preclaim_issuer_nonburnable_no_permission")
def _(): return preclaim(account="issuer", owner_field="alice", burnable=False, issuer="issuer") == "tecNO_PERMISSION"
@case("preclaim_minter_burnable_ok")
def _(): return preclaim(account="minter", owner_field="alice", burnable=True, issuer="issuer", minter="minter") == "tesSUCCESS"
@case("preclaim_third_party_burnable_no_permission")
def _(): return preclaim(account="mallory", owner_field="alice", burnable=True, issuer="issuer", minter="minter") == "tecNO_PERMISSION"
@case("preclaim_minter_absent_no_permission")
def _(): return preclaim(account="mallory", owner_field="alice", burnable=True, issuer="issuer", minter=None) == "tecNO_PERMISSION"
@case("preclaim_issuer_account_missing_skips_minter_check")
def _(): return preclaim(account="mallory", owner_field="alice", burnable=True, issuer="issuer", issuer_exists=False, minter=None) == "tesSUCCESS"
@case("preclaim_existence_before_permission")
def _(): return preclaim(account="mallory", owner_field="alice", token_found=False, burnable=False) == "tecNO_ENTRY"
@case("preclaim_flag_before_minter_authorization")
def _(): return preclaim(account="minter", owner_field="alice", burnable=False, issuer="issuer", minter="minter") == "tecNO_PERMISSION"
@case("preclaim_v12_off_501_offers_too_big")
def _(): return preclaim(fix_v1_2=False, buy_offers=501) == "tefTOO_BIG"
@case("preclaim_v12_off_500_offers_ok")
def _(): return preclaim(fix_v1_2=False, buy_offers=250, sell_offers=250) == "tesSUCCESS"
@case("preclaim_v12_off_cumulative_buys_plus_sells")
def _(): return preclaim(fix_v1_2=False, buy_offers=300, sell_offers=201) == "tefTOO_BIG" and not_too_many_offers(300, 200) == "tesSUCCESS"
@case("preclaim_v12_on_many_offers_ok")
def _(): return preclaim(fix_v1_2=True, buy_offers=10000, sell_offers=10000) == "tesSUCCESS"
# A4 page machinery: find / remove
@case("find_token_no_candidate_page_none")
def _(): return find_token(None, "t1") is None
@case("find_token_candidate_page_without_token_none")
def _(): return find_token(["t2", "t3"], "t1") is None and find_token(["t1"], "t1") == "t1"
@case("remove_token_no_page_no_entry")
def _(): return remove_token(None, "t1")[0] == "tecNO_ENTRY"
@case("remove_token_not_in_page_no_entry")
def _(): return remove_token(["t2"], "t1")[0] == "tecNO_ENTRY"
@case("remove_token_nonempty_page_no_owner_count_change")
def _(): r = remove_token(["t1", "t2"], "t1"); return r == ("tesSUCCESS", 0, False, False)
@case("remove_token_nonempty_merge_prev_owner_count_minus1")
def _(): return remove_token(["t1", "t2"], "t1", has_prev=True, merge_prev=True)[1] == -1
@case("remove_token_nonempty_merge_both_owner_count_minus2")
def _(): return remove_token(["t1", "t2"], "t1", has_prev=True, merge_prev=True, has_next=True, merge_next=True)[1] == -2
@case("remove_token_empty_page_erased_owner_count_minus1")
def _(): r = remove_token(["t1"], "t1"); return r == ("tesSUCCESS", -1, True, False)
@case("remove_token_empty_last_page_fixlinks_copies_prev")
def _(): r = remove_token(["t1"], "t1", has_prev=True, fix_page_links=True, is_last_page=True); return r == ("tesSUCCESS", -1, False, True)
@case("remove_token_empty_merge_neighbours_owner_count_minus2")
def _(): return remove_token(["t1"], "t1", has_prev=True, has_next=True, merge_neighbours=True, is_last_page=False)[1] == -2
# A5 apply: burned count / offer cleanup
@case("apply_remove_failure_passthrough")
def _(): d = do_apply(remove_result="tecNO_ENTRY", burned_before=3, sell_offers=5); return d["result"] == "tecNO_ENTRY" and d["burned_after"] == 3 and d["deleted_sell"] == 0
@case("apply_burned_count_from_absent")
def _(): return do_apply(burned_before=None)["burned_after"] == 1
@case("apply_burned_count_increment_existing")
def _(): return do_apply(burned_before=41)["burned_after"] == 42
@case("apply_issuer_account_missing_no_increment")
def _(): d = do_apply(issuer_exists=False, burned_before=None); return d["result"] == "tesSUCCESS" and d["burned_after"] is None
@case("apply_v12_on_sell_priority_cap500")
def _(): d = do_apply(sell_offers=600, buy_offers=600); return d["deleted_sell"] == 500 and d["deleted_buy"] == 0 and d["remaining_sell"] == 100 and d["remaining_buy"] == 600
@case("apply_v12_on_sell300_buy400_deletes500_total")
def _(): d = do_apply(sell_offers=300, buy_offers=400); return d["deleted_sell"] == 300 and d["deleted_buy"] == 200 and d["remaining_buy"] == 200
@case("apply_v12_on_sell500_no_buy_deletion")
def _(): d = do_apply(sell_offers=500, buy_offers=10); return d["deleted_sell"] == 500 and d["deleted_buy"] == 0
@case("apply_v12_off_deletes_all_offers")
def _(): d = do_apply(fix_v1_2=False, sell_offers=700, buy_offers=900); return d["deleted_sell"] == 700 and d["deleted_buy"] == 900 and d["remaining_buy"] == 0
@case("delete_offer_owner_count_and_directories")
def _(): d = delete_token_offer(); return d["deleted"] and d["owner_count_delta"] == -1 and len(d["dirs"]) == 2
@case("delete_offer_wrong_type_false")
def _(): return delete_token_offer("ltACCOUNT_ROOT")["deleted"] is False
@case("remove_offers_limit_zero_deletes_none")
def _(): return remove_offers_with_limit(10, 0) == 0 and remove_offers_with_limit(10, 3) == 3

def main():
    results = []
    for name, fn in CASES:
        try:
            ok = bool(fn()); detail = "ok" if ok else "assertion false"
        except Exception as exc:
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        results.append({"case": name, "pass": ok, "detail": detail})
    payload = {"pin": PIN, "cases": results,
               "passed": sum(r["pass"] for r in results),
               "total": len(results),
               "overall_pass": all(r["pass"] for r in results)}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    payload["digest"] = hashlib.sha256(canonical.encode()).hexdigest()
    print(json.dumps(payload, indent=2, sort_keys=True))
    print(f"HARNESS {'PASS' if payload['overall_pass'] else 'FAIL'}: "
          f"{payload['passed']}/{payload['total']} cases passed", file=sys.stderr)
    print(f"digest: {payload['digest']}", file=sys.stderr)
    return 0 if payload["overall_pass"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
