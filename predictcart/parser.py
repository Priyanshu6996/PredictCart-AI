from __future__ import annotations

import re
from collections.abc import Iterable

from .models import Filters

_COLOURS = {"black": "black", "white": "white", "red": "red", "blue": "blue", "green": "green", "yellow": "yellow", "grey": "grey", "gray": "grey", "brown": "brown", "pink": "pink", "purple": "purple", "orange": "orange", "kaala": "black", "safed": "white", "neela": "blue"}
_CATEGORY_ALIASES = {"shoe": "shoes", "shoes": "shoes", "sneaker": "shoes", "sneakers": "shoes", "running": "running shoes", "rain": "running shoes", "shirt": "shirt", "tshirt": "shirt", "t-shirt": "shirt", "jeans": "jeans", "phone": "phone", "mobile": "phone", "laptop": "laptop", "headphone": "headphones", "headphones": "headphones", "watch": "watch"}
_NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "twenty": 20, "hundred": 100, "thousand": 1000, "hazaar": 1000}


def normalise(value: object) -> str:
    return re.sub(r"\s+", " ", str(value).strip().lower())


def vocabulary(catalogue: Iterable[dict[str, object]], field: str) -> set[str]:
    return {normalise(row[field]) for row in catalogue if row.get(field) not in (None, "")}


def _number(tokens: list[str]) -> float | None:
    cleaned = [token.strip(".,").lower() for token in tokens]
    # Speech recognition often mixes digits and words: "4 thousand". Apply
    # the following scale before returning the numeric token.
    for index, token in enumerate(cleaned):
        direct = re.fullmatch(r"\d+(?:\.\d+)?", token.replace(",", ""))
        if direct:
            value = float(direct.group(0))
            next_token = cleaned[index + 1] if index + 1 < len(cleaned) else ""
            if next_token in {"thousand", "hazaar"}:
                return value * 1000
            if next_token == "hundred":
                return value * 100
            return value
    values = [_NUMBER_WORDS[t] for t in tokens if t in _NUMBER_WORDS]
    if not values:
        return None
    total, current = 0, 0
    for value in values:
        if value == 1000:
            total += max(current, 1) * value
            current = 0
        elif value == 100:
            current = max(current, 1) * value
        else:
            current += value
    return float(total + current)


class IntentParser:
    def __init__(self, catalogue: list[dict[str, object]]):
        self.categories = vocabulary(catalogue, "category")
        self.brands = vocabulary(catalogue, "brand")

    def parse(self, text: str) -> tuple[Filters, int]:
        # Speech services commonly emit prices as "4,000". Remove only commas
        # between digits so the amount remains one numeric token.
        cleaned = re.sub(r"(?<=\d),(?=\d)", "", normalise(text))
        tokens = re.findall(r"[\w.-]+|₹", cleaned)
        corrections = [i for i, token in enumerate(tokens) if token in {"no", "instead", "rather", "except", "sorry", "actually"}]
        colour = self._colours(tokens, corrections)
        brand = self._brand(tokens)
        return Filters(category=self._category(tokens), colour=colour, size=self._sizes(tokens, corrections), brand=brand, max_price=self._budget(tokens)), len(corrections)

    @staticmethod
    def _colours(tokens: list[str], corrections: list[int]) -> str | tuple[str, ...] | None:
        hits = [(index, _COLOURS[token]) for index, token in enumerate(tokens) if token in _COLOURS]
        if not hits:
            return None

        # A correction replaces earlier colours; ordinary connectors such as
        # "or", "and", and "maybe" mean that either colour is acceptable.
        if corrections:
            last_correction = corrections[-1]
            corrected = [value for index, value in hits if index > last_correction]
            return corrected[-1] if corrected else hits[-1][1]

        values: list[str] = []
        for _, value in hits:
            if value not in values:
                values.append(value)
        return values[0] if len(values) == 1 else tuple(values)

    def _category(self, tokens: list[str]) -> str | tuple[str, ...] | None:
        phrase = " ".join(tokens)
        exact = [c for c in self.categories if c in phrase]
        if exact:
            return max(exact, key=len)
        aliases = [_CATEGORY_ALIASES[t] for t in tokens if t in _CATEGORY_ALIASES]
        if not aliases:
            return None
        alias = aliases[-1]
        # A generic request such as "shoes" should match catalogue categories
        # such as "running shoes" and "casual shoes", not a nonexistent exact
        # category named only "shoes".
        family = sorted(category for category in self.categories if alias in category.split())
        if family:
            return family[0] if len(family) == 1 else tuple(family)
        return alias

    def _brand(self, tokens: list[str]) -> str | None:
        phrase = " ".join(tokens)
        matches = [brand for brand in self.brands if brand in phrase and not _is_negated(brand, tokens)]
        return max(matches, key=lambda brand: phrase.rfind(brand)) if matches else None

    @staticmethod
    def _sizes(tokens: list[str], corrections: list[int]) -> str | tuple[str, ...] | None:
        marker = next((index for index, token in enumerate(tokens) if token in {"size", "uk", "us"}), None)
        if marker is None:
            return None
        boundary = next(
            (index for index in range(marker + 1, len(tokens)) if tokens[index] in {"under", "below", "within", "budget", "andar", "for"}),
            len(tokens),
        )
        hits: list[tuple[int, str]] = []
        for index in range(marker + 1, boundary):
            token = tokens[index]
            if re.fullmatch(r"\d+(?:\.\d+)?", token):
                hits.append((index, token.rstrip("0").rstrip(".") if "." in token else token))
            elif token in _NUMBER_WORDS and 1 <= _NUMBER_WORDS[token] <= 20:
                hits.append((index, str(_NUMBER_WORDS[token])))
        if not hits:
            return None
        relevant_corrections = [index for index in corrections if marker < index < boundary]
        if relevant_corrections:
            corrected = [value for index, value in hits if index > relevant_corrections[-1]]
            return corrected[-1] if corrected else hits[-1][1]
        values: list[str] = []
        for _, value in hits:
            if value not in values:
                values.append(value)
        return values[0] if len(values) == 1 else tuple(values)

    @staticmethod
    def _budget(tokens: list[str]) -> float | None:
        latest = None
        for index, token in enumerate(tokens):
            if token in {"under", "below", "within", "budget", "andar"}:
                value = _number(tokens[index + 1 : index + 5])
                if value is not None:
                    latest = value
        # A later explicit budget replaces the earlier value, which is how
        # spoken corrections such as "under 6000, no wait, under 4000" behave.
        return latest


def _is_negated(value: str, tokens: list[str]) -> bool:
    words = value.split()
    return any(tokens[i : i + len(words)] == words and i > 0 and tokens[i - 1] in {"not", "no", "without"} for i in range(len(tokens) - len(words) + 1))
