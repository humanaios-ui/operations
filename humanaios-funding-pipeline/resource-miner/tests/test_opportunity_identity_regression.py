"""Synthetic regression for #1037 / #1579. No external sources."""
import copy
import tempfile
import unittest
from pathlib import Path
from resource_miner.models import ResourceMine
from resource_miner.normalize import normalize_generic, stable_resource_id
from resource_miner.mines import bind_opportunity
from resource_miner.store import dedupe
from resource_miner.miner import enrich
from resource_miner.reconcile import apply_receipt, reconcile_rows
from resource_miner.proposition import propositions_from_candidates
from resource_miner.opportunity_claim import claims_from_propositions

URL = "https://example.org/benefits"
MINE = ResourceMine("MINE-TEST", "Synthetic", "PROGRAM_PLATFORM", URL, "synthetic")

def candidate(identity="", kind="credit", url=URL, bound=True):
    row = normalize_generic(title=identity or "default", url=url, source_name="Synthetic",
        discovery_method="test", opportunity_identity=identity, opportunity_kind=kind,
        observed_at="2026-12-14T00:00:00Z")
    return bind_opportunity(MINE, row, opportunity_source_kind="synthetic") if bound else row

def receipt(row, **extra):
    return dict(receipt_id="R-1", resource_id=row["resource_id"], observed_at="2026-12-14T01:00:00Z",
        observation_type="CURRENTNESS", source_kind="PRIMARY_SOURCE", to_status="CLOSED", **extra)

class OpportunityIdentityRegression(unittest.TestCase):
    def test_distinct_children_survive_all_paths_both_orders(self):
        for order in (("alpha","beta"), ("beta","alpha")):
            rows = [candidate(x) for x in order]
            self.assertEqual(len({x.opportunity_id for x in rows}), 2)
            self.assertEqual(len({x.resource_id for x in rows}), 2)
            self.assertEqual(len(dedupe(copy.deepcopy(rows))), 2)
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp)/"needs.json"; p.write_text("[]")
                self.assertEqual(len(enrich(copy.deepcopy(rows), p)), 2)
            out, _ = reconcile_rows([x.to_dict() for x in rows], [])
            self.assertEqual({x["opportunity_id"] for x in out}, {x.opportunity_id for x in rows})

    def test_propositions_and_claims_preserve_distinct_opportunities(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"needs.json"; p.write_text("[]")
            rows = enrich([candidate("alpha"),candidate("beta")],p)
            propositions = propositions_from_candidates(rows)
            claims = claims_from_propositions(rows,propositions)
            ids = {x.opportunity_id for x in rows}
            self.assertEqual({p.opportunity_id for p in propositions},ids)
            self.assertEqual({c.opportunity_id for c in claims},ids)
            self.assertEqual(len({c.claim_id for c in claims}),len(claims))

    def test_repeated_identity_merges_even_after_url_change(self):
        a, b = candidate("alpha"), candidate(" ALPHA ", url=URL+"/new")
        self.assertEqual(a.opportunity_id, b.opportunity_id)
        self.assertEqual(a.resource_id, b.resource_id)
        self.assertEqual(len(dedupe([a,b])), 1)

    def test_missing_identity_uses_url_but_distinct_kinds_do_not_collapse(self):
        a,b = candidate(kind="credit"),candidate(kind="training")
        self.assertEqual(a.opportunity_identity, URL)
        self.assertNotEqual(a.resource_id,b.resource_id)
        self.assertEqual(len(dedupe([a,b])),2)

    def test_conflicting_bound_identity_fails_closed(self):
        a,b=candidate("alpha"),candidate("beta")
        b.opportunity_id=a.opportunity_id
        with self.assertRaises(ValueError):
            dedupe([a,b])

    def test_conflicting_rebind_fails_closed(self):
        a=candidate("alpha"); a.opportunity_identity="beta"
        with self.assertRaises(ValueError):
            bind_opportunity(MINE,a,opportunity_source_kind="synthetic")

    def test_unbound_legacy_duplicate_and_bound_row_separate(self):
        a,b=candidate(bound=False),candidate("alpha")
        self.assertEqual(a.resource_id,stable_resource_id(URL))
        self.assertEqual(len(dedupe([a,copy.deepcopy(a),b])),2)

    def test_scoped_receipt_changes_only_target(self):
        a,b=[candidate(x).to_dict() for x in ("alpha","beta")]
        for rows in ([a,b],[b,a]):
            out,audit=reconcile_rows(rows,[receipt(a,opportunity_id=a["opportunity_id"])])
            by={r["opportunity_id"]:r for r in out}
            self.assertEqual(by[a["opportunity_id"]]["status"],"CLOSED")
            self.assertNotEqual(by[b["opportunity_id"]]["status"],"CLOSED")
            self.assertEqual(audit[0]["result"],"APPLIED")
        with self.assertRaises(ValueError):
            apply_receipt(a,receipt(a,opportunity_id=b["opportunity_id"]))

    def test_legacy_collision_preserved_and_unscoped_receipt_held(self):
        a,b=[candidate(x).to_dict() for x in ("alpha","beta")]
        a["resource_id"]=b["resource_id"]=stable_resource_id(URL)
        for rows in ([a,b],[b,a]):
            out,audit=reconcile_rows(rows,[receipt(a)])
            self.assertEqual({r["opportunity_id"] for r in out},{a["opportunity_id"],b["opportunity_id"]})
            self.assertTrue(all(r["status"]!="CLOSED" for r in out))
            self.assertEqual(audit[0]["result"],"AMBIGUOUS_RESOURCE_ID")
        out,audit=reconcile_rows([a],[receipt(a)])
        self.assertEqual(audit[0]["result"],"OPPORTUNITY_ID_REQUIRED")
        self.assertNotEqual(out[0]["status"],"CLOSED")
        with self.assertRaises(ValueError):
            apply_receipt(a,receipt(a))

    def test_legacy_collision_exact_scope_selects_only_one(self):
        a,b=[candidate(x).to_dict() for x in ("alpha","beta")]
        a["resource_id"]=b["resource_id"]=stable_resource_id(URL)
        out,audit=reconcile_rows([a,b],[receipt(a,opportunity_id=a["opportunity_id"])])
        self.assertEqual(audit[0]["result"],"APPLIED")
        self.assertEqual([r["opportunity_id"] for r in out if r["status"]=="CLOSED"],[a["opportunity_id"]])

    def test_unknown_scope_does_not_bind_even_singleton(self):
        a=candidate("alpha").to_dict()
        out,audit=reconcile_rows([a],[receipt(a,opportunity_id="OPP-other")])
        self.assertEqual(audit[0]["result"],"OPPORTUNITY_ID_MISMATCH")
        self.assertNotEqual(out[0]["status"],"CLOSED")

    def test_legacy_resource_id_not_silently_reassigned(self):
        a=candidate("alpha").to_dict()
        old=dict(a,resource_id=stable_resource_id(URL))
        out,audit=reconcile_rows([a],[receipt(old)])
        self.assertEqual(audit[0]["result"],"RESOURCE_NOT_IN_SNAPSHOT")
        self.assertNotEqual(out[0]["status"],"CLOSED")
