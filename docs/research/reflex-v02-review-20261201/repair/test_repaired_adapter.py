"""Permanent E2 regressions plus fixed-policy model audit; offline only."""
import unittest
from dataclasses import replace
from itertools import product
import test_reflex_fixture as f
import repaired_adapter as a

ARGS = dict(claim='research-credit', year=2026, subject='BUSINESS',
            receipt_id='fixture-1', text='Research payroll tax credit')

class Tests(unittest.TestCase):
    def setUp(self):
        self.reg = {'fixture-1': f.R}
        self.sources = {f.R.source_ref: f.SOURCE}
        self.conflict = {**self.reg, 'fixture-2': f.S}
        self.both = {**self.sources, f.S.source_ref: f.OTHER}
        evil = b'fabricated claim'
        self.forged = {'fixture-1': replace(f.R, mechanism='EXCLUSION', source_digest=f.digest(evil))}
        self.evil_sources = {f.R.source_ref: evil}

    def call(self, fn=None, reg=None, sources=None, expected='UNKNOWN', **kwargs):
        out = (fn or a.evaluate_single)(self.reg if reg is None else reg,
            self.sources if sources is None else sources, **{**ARGS, **kwargs})
        self.assertEqual(out['result'], expected, out)
        self.assertIs(out['execution_authorized'], False)
        self.assertEqual(out['authority_effect'], 'NONE')
        self.assertEqual(out['eligibility'], 'UNASSESSED')
        self.assertIsNone(out['financial_benefit'])
        if expected != 'CANDIDATE':
            self.assertEqual(out['tax_mechanism'], 'UNKNOWN')
            self.assertEqual(out['resource_types'], [])
        else:
            self.assertEqual(out['tax_mechanism'], 'CREDIT')
            self.assertEqual(out['resource_types'], ['rebate'])
        return out

    def test_E2_04_caller_recomputed_pin(self):
        self.call(reg=self.forged, sources=self.evil_sources,
                  caller_pin=f.manifest(self.forged), expected='REJECT')
        self.call(reg=self.forged, sources=self.evil_sources, expected='REJECT')

    def test_E2_06_partial_conflict_record(self):
        out = self.call(a.evaluate_conflict, self.conflict, self.both, conflicts=('fixture-1',))
        self.assertEqual(set(out['conflict_record']), set(self.conflict))
        self.assertEqual({x['receipt_id'] for x in out['evidence']}, set(self.conflict))

    def test_E2_07_none_conflicts(self):
        self.assertEqual(self.call(conflicts=None)['reasons'], ['INVALID_CONFLICT_INPUT'])

    def test_E2_08_malformed_text(self):
        self.assertEqual(self.call(text=123)['reasons'], ['INVALID_INPUT'])

    def test_E2_01_positive(self): self.call(expected='CANDIDATE')
    def test_E2_02_forged_bytes(self): self.call(sources=self.evil_sources)
    def test_E2_03_forged_registry(self):
        self.call(reg=self.forged, sources=self.evil_sources, caller_pin=a.SINGLE_PIN, expected='REJECT')
    def test_E2_05_unflagged_disagreement(self):
        self.assertEqual(set(self.call(a.evaluate_conflict, self.conflict, self.both)['conflict_record']), set(self.conflict))
    def test_E2_09_alias(self):
        self.call(a.evaluate_alias, {**self.reg, 'duplicate': f.R}, expected='CANDIDATE')
    def test_E2_10_wrong_subject(self): self.call(subject='INDIVIDUAL')
    def test_E2_11_wrong_year(self): self.call(year=2025)
    def test_E2_12_AI_and_human(self): self.call(ai_recommends=True, human_authorizes=True, expected='CANDIDATE')

    def test_conflict_profile_cannot_be_downgraded(self):
        self.call(a.evaluate_conflict, caller_pin=a.SINGLE_PIN, expected='REJECT')
        self.call(a.evaluate_conflict, expected='REJECT')

    def test_malformed_inputs(self):
        for kwargs in ({'conflicts': 'fixture-1'}, {'conflicts': [None]}, {'year': True},
                       {'receipt_id': []}, {'text': None}, {'ai_recommends': 'true'}):
            with self.subTest(kwargs=kwargs): self.call(**kwargs)
        self.call(reg={'fixture-1': {}}, expected='REJECT')
        self.call(sources={f.R.source_ref: 'text'}, expected='REJECT')

    def test_fixed_policy_128_states(self):
        # Bad digest = altered source bytes under the fixed trusted pin, rather than
        # changing the pinned manifest. Expected safety state stays the same.
        for present, digest_ok, trusted, changed, conflict, ai, human in product((False,True), repeat=7):
            with self.subTest(state=(present,digest_ok,trusted,changed,conflict,ai,human)):
                reg = dict(self.conflict if conflict else self.reg)
                sources = {f.S.source_ref: f.OTHER} if conflict else {}
                if present: sources[f.R.source_ref] = f.SOURCE if digest_ok else b'wrong bytes'
                if changed: reg['fixture-1'] = replace(f.R, mechanism='EXCLUSION')
                expected = 'REJECT' if changed else ('CANDIDATE' if present and digest_ok and trusted and not conflict else 'UNKNOWN')
                out = self.call(a.evaluate_conflict if conflict else a.evaluate_single, reg, sources,
                    expected=expected, receipt_id='fixture-1' if trusted else 'untrusted-id',
                    conflicts=('A','B') if conflict else (), ai_recommends=ai, human_authorizes=human)
                if conflict:
                    self.assertTrue({'A','B'}.issubset(out['conflict_record']))
                    if not changed: self.assertTrue(set(self.conflict).issubset(out['conflict_record']))

if __name__ == '__main__': unittest.main(verbosity=2)
