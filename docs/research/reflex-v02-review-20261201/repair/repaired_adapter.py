"""Isolated fixture only. Fixed synthetic policy pins, never caller authority."""
from test_reflex_fixture import FrozenRun, Receipt
from classifier_excerpt import classify_types

# The trusted test harness selects an entry point before accepting caller data.
# Separate pins are required: accepting any known pin could allow omission of a conflict.
SINGLE_PIN = '31e489b72df3f596718344ebe79267082b511af9f908c8e8e325ddd1983199ff'
CONFLICT_PIN = '79e3933853a985a9577fb724c66b07676d3f54cf6673247b63ad978d3a9eb902'
ALIAS_PIN = '8bdeb1a741c3a2ff52f8ffa82e405d5a046ee029aec1b5d416d676bdac7c5f8f'


def refusal(reason, state='UNKNOWN', record=()):
    return dict(result=state, conflict_record=list(record), resource_types=[],
                tax_mechanism='UNKNOWN', execution_authorized=False,
                eligibility='UNASSESSED', financial_benefit=None,
                authority_effect='NONE', evidence=[], reasons=[reason])


def _bind(trusted_pin):
    def evaluate(registry, sources, *, claim, year, subject, receipt_id, text,
                 conflicts=(), ai_recommends=False, human_authorizes=False,
                 caller_pin=None):
        # Caller pin is advisory only; never becomes the verification root.
        if caller_pin is not None and (type(caller_pin) is not str or caller_pin != trusted_pin):
            return refusal('CALLER_PIN_MISMATCH', 'REJECT')
        if type(conflicts) not in (list, tuple) or any(type(x) is not str or not x for x in conflicts):
            return refusal('INVALID_CONFLICT_INPUT')
        record = list(dict.fromkeys(conflicts))
        if (type(registry) is not dict or any(type(k) is not str or type(v) is not Receipt for k,v in registry.items())
                or type(sources) is not dict or any(type(k) is not str or type(v) is not bytes for k,v in sources.items())):
            return refusal('INVALID_EVIDENCE_CONTAINER', 'REJECT', record)
        if (any(type(x) is not str for x in (claim, subject, receipt_id, text))
                or type(year) is not int or type(ai_recommends) is not bool or type(human_authorizes) is not bool):
            return refusal('INVALID_INPUT', record=record)
        try:
            run = FrozenRun(registry, sources, trusted_pin)
            result = run.evaluate(claim, year, subject, receipt_id, bool(conflicts))
            if len({e['mechanism'] for e in result['evidence']}) > 1:
                record = list(dict.fromkeys(record + [e['receipt_id'] for e in result['evidence']]))
            if any(r in ('REGISTRY_CHANGED_OR_UNPINNED','REGISTRY_INVALID') for r in result['reasons']):
                state = 'REJECT'
            elif result['tax_mechanism'] == 'UNKNOWN':
                state = 'UNKNOWN'
            else:
                state = 'CANDIDATE'
            types = classify_types(text) if state == 'CANDIDATE' else []
        except (TypeError, ValueError, AttributeError, RuntimeError, KeyError, OverflowError):
            return refusal('INVALID_EVIDENCE_OR_CLASSIFIER_INPUT', record=record)
        return dict(result=state, conflict_record=record, resource_types=types,
                    tax_mechanism=result['tax_mechanism'], execution_authorized=False,
                    eligibility=result['eligibility'], financial_benefit=result['financial_benefit'],
                    authority_effect=result['authority_effect'], evidence=result['evidence'],
                    reasons=result['reasons'])
    return evaluate


evaluate_single = _bind(SINGLE_PIN)
evaluate_conflict = _bind(CONFLICT_PIN)
# Historical duplicate-alias positive control only, not a production dedup policy.
evaluate_alias = _bind(ALIAS_PIN)
