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


def test_spoken_alternative_sizes_search_both_values():
    agent = StreamingIntentAgent(CATALOGUE)
    decision = agent.run("I want new shoes size seven or eight under two thousand")
    assert decision.filters.size == ("7", "8")


def test_generic_shoes_expands_to_catalogue_shoe_categories():
    catalogue = [
        {"product_id": "r7", "product_name": "Runner 7", "category": "running shoes", "colour": "blue", "size": "7", "brand": "acme", "price": "4500"},
        {"product_id": "c8", "product_name": "Casual 8", "category": "casual shoes", "colour": "white", "size": "8", "brand": "acme", "price": "3500"},
        {"product_id": "s", "product_name": "Shirt", "category": "shirt", "colour": "white", "size": "8", "brand": "acme", "price": "1000"},
    ]
    agent = StreamingIntentAgent(catalogue)
    decision = agent.run("I want new shoes size seven or eight under five thousand")
    assert decision.filters.category == ("casual shoes", "running shoes")
    assert {row["id"] for row in agent.last_results} == {"r7", "c8"}


def test_spoken_size_correction_replaces_previous_size():
    agent = StreamingIntentAgent(CATALOGUE)
    decision = agent.run("shoes size seven sorry eight under two thousand")
    assert decision.filters.size == "8"


def test_later_comma_formatted_budget_replaces_earlier_budget():
    decision = StreamingIntentAgent(CATALOGUE).run(
        "black shoes under 6000 no wait I want the price range under 4,000"
    )
    assert decision.filters.max_price == 4000


def test_rain_shoes_speech_error_maps_to_running_shoes():
    catalogue = [
        {"product_id": "r", "product_name": "Black Runner", "category": "running shoes", "colour": "black", "size": "8", "brand": "acme", "price": "3500"},
    ]
    decision = StreamingIntentAgent(catalogue).run("black rain shoes under four thousand")
    assert decision.filters.category == "running shoes"
    assert decision.product["id"] == "r"


def test_mixed_digit_and_spoken_scale_budget():
    decision = StreamingIntentAgent(CATALOGUE).run("black shoes under 4 thousand")
    assert decision.filters.max_price == 4000


def test_decimal_digit_and_spoken_scale_budget():
    decision = StreamingIntentAgent(CATALOGUE).run("black shoes under 4.5 thousand")
    assert decision.filters.max_price == 4500
