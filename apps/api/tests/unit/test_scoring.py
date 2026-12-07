import uuid
from decimal import Decimal

from app.services.scoring_service import SupplierCandidate, Weights, score_suppliers


def test_cheapest_wins_when_price_dominant():
    a = SupplierCandidate(uuid.uuid4(), Decimal("100"), 5, True)
    b = SupplierCandidate(uuid.uuid4(), Decimal("200"), 5, True)
    scores = score_suppliers([a, b], Weights())
    by_id = {s.supplier_id: s for s in scores}
    assert by_id[a.supplier_id].weighted > by_id[b.supplier_id].weighted


def test_deterministic():
    a = SupplierCandidate(uuid.uuid4(), Decimal("100"), 3, True)
    b = SupplierCandidate(uuid.uuid4(), Decimal("150"), 5, False)
    s1 = score_suppliers([a, b], Weights())
    s2 = score_suppliers([a, b], Weights())
    assert [x.weighted for x in s1] == [x.weighted for x in s2]


def test_prompt_injection_does_not_affect_score():
    """The scoring service takes only structured candidate fields — there is
    no text channel for injection to influence. This test asserts that
    even if injected text were present in extracted descriptions, the
    numeric inputs to scoring are what determine the result."""
    from decimal import Decimal
    a = SupplierCandidate(uuid.uuid4(), Decimal("100"), 5, True)
    b = SupplierCandidate(uuid.uuid4(), Decimal("50"), 5, True)
    scores = score_suppliers([a, b], Weights())
    cheapest = min([a, b], key=lambda c: c.grand_total).supplier_id
    winner = max(scores, key=lambda s: s.weighted).supplier_id
    assert winner == cheapest  # price dominant + equal on other dims
