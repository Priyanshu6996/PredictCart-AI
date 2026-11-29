from predictcart.agent import StreamingIntentAgent


CATALOGUE = [
    {"product_id": "a", "product_name": "Black Runner", "category": "shoes", "colour": "black", "size": "9", "brand": "acme", "price": "1800"},
    {"product_id": "b", "product_name": "White Runner", "category": "shoes", "colour": "white", "size": "9", "brand": "acme", "price": "1700"},
    {"product_id": "c", "product_name": "Black Premium", "category": "shoes", "colour": "black", "size": "9", "brand": "acme", "price": "2500"},
]


def test_verified_unique_product_and_early_commit_after_anchor():
    agent = StreamingIntentAgent(CATALOGUE)
    decision = agent.run("black shoes size 9 acme under 2000")
    assert decision.verified
    assert decision.product["id"] == "a"
    assert any(event.committed for event in decision.events)


def test_correction_replaces_colour_and_preserves_category():
    decision = StreamingIntentAgent(CATALOGUE).run("black shoes no wait white size 9 acme under 2000")
    assert decision.verified
    assert decision.product["id"] == "b"
    assert not decision.committed  # correction prevents an irreversible early commit


def test_late_budget_rechecks_candidate():
    decision = StreamingIntentAgent(CATALOGUE).run("black shoes size 9 acme under 2000")
    assert decision.product["id"] == "a"
    assert decision.product["price"] == "1800"


def test_ambiguous_request_does_not_guess():
    decision = StreamingIntentAgent(CATALOGUE).run("black shoes")
    assert not decision.verified
    assert decision.product is None


def test_colour_alternatives_search_all_requested_colours():
    agent = StreamingIntentAgent(CATALOGUE)
    decision = agent.run("black or maybe white shoes size 9 acme under 2000")
    assert decision.filters.colour == ("black", "white")
    assert {row["id"] for row in agent.last_results} == {"a", "b"}
    assert not decision.verified


def test_correction_is_not_treated_as_colour_alternative():
    decision = StreamingIntentAgent(CATALOGUE).run("black shoes no wait white size 9 acme under 2000")
    assert decision.filters.colour == "white"
