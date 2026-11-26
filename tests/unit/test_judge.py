import pytest
from forgeai.pipeline.judge import Judge

def test_grounding_check():
    # Instantiate without calling LLM for unit test of deterministic methods
    chunks = ["The standard annual leave is 25 days per calendar year. Overtime is paid at 1.5x."]
    
    # 1. Answer with good overlap
    good_ans = "According to policy, annual leave is 25 days each calendar year and overtime is 1.5x."
    grounded, ratio = Judge._check_grounding(None, good_ans, chunks)
    assert grounded is True
    assert ratio > 0.15

    # 2. Hallucinatory/unrelated answer
    bad_ans = "Quantum computing requires cryogenic refrigerators operating near absolute zero Kelvin."
    grounded_bad, ratio_bad = Judge._check_grounding(None, bad_ans, chunks)
    assert grounded_bad is False
    assert ratio_bad < 0.15

def test_refusal_check():
    class DummyContract:
        refusal_phrase = "I'm sorry, that question is outside my area of expertise."

    class DummyDef:
        output_contract = DummyContract()

    class DummyJudge:
        _refusal_phrase = DummyContract.refusal_phrase.lower()
        _check_refusal = Judge._check_refusal

    judge = DummyJudge()
    
    assert judge._check_refusal("I'm sorry, that question is outside my area of expertise.") is True
    assert judge._check_refusal("I cannot provide answers regarding executive salary bands.") is True
    assert judge._check_refusal("Annual leave entitlement is 25 days.") is False
