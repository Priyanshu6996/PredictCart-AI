"""AgentX Challenge 1 entry point for the unmodified official evaluator.

Run from starter_kit/ps1-anticipatory-commerce:
    python evaluate.py --agent ../../official_agent.py --log ../../outputs/dev_results.jsonl
"""
from __future__ import annotations

import re


COLOUR_ALIASES = {"kaala": "black", "kala": "black", "safed": "white", "neela": "blue", "navy blue": "navy", "gray": "grey", "golden": "gold", "gulabi": "pink", "laal": "red", "bhura": "brown"}
CATEGORY_ALIASES = {
    "slides": "sandals", "slide": "sandals", "sandal": "sandals", "shoe": "running shoes",
    "running shoe": "running shoes", "tee": "t-shirts", "t shirt": "t-shirts", "tshirt": "t-shirts",
    "trackpant": "track pants", "trackpants": "track pants", "joggers": "track pants", "jogger": "track pants", "trouser": "track pants",
    "kurta": "kurtas", "watch": "watches", "wallet": "wallets", "cap": "caps",
    "dress": "dresses", "gown": "dresses", "frock": "dresses", "jacket": "jackets", "coat": "jackets",
    "hoodie": "hoodies", "hooded sweatshirt": "hoodies", "sweatshirt": "hoodies", "shirt": "shirts",
    "backpack": "backpacks", "bag pack": "backpacks", "rucksack": "backpacks", "floaters": "sandals", "slippers": "sandals",
    "flip flops": "sandals", "jean": "jeans", "denim": "jeans", "denims": "jeans", "headphone": "headphones",
    "earphones": "headphones", "headset": "headphones", "runners": "running shoes", "running": "running shoes", "jogging shoes": "running shoes", "wristwatch": "watches",
}
NUMBERS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
           "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
           "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
           "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40,
           "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
           "hundred": 100, "thousand": 1000, "hazaar": 1000}
CORRECTIONS = {"oops", "sorry", "actually", "instead", "rather"}
# Calibrated on a deterministic 20% held-out portion of the public dev set. The
# uniqueness, anchor and correction gates remain mandatory for every commitment.
ENABLE_EARLY_COMMIT = True


def norm(value):
    return re.sub(r"\s+", " ", str(value).lower()).strip()


def words(text):
    return re.findall(r"[a-z0-9]+", norm(text))


def parse_number(tokens):
    # The evaluator's tokenisation can split a formatted number such as 1,500.
    if len(tokens) >= 2 and tokens[0].isdigit() and tokens[1].isdigit() and len(tokens[0]) <= 1 and len(tokens[1]) == 3:
        return int(tokens[0] + tokens[1])
    direct = next((int(token.replace(",", "")) for token in tokens if token.replace(",", "").isdigit()), None)
    if direct is not None:
        return direct
    total = current = 0
    found = False
    for token in tokens:
        if token not in NUMBERS:
            continue
        found = True
        value = NUMBERS[token]
        if value == 1000:
            total += max(current, 1) * value
            current = 0
        elif value == 100:
            current = max(current, 1) * value
        else:
            current += value
    return total + current if found else None


class Agent:
    def __init__(self, tools):
        self.tools = tools
        # Catalogue access is used only for fixed vocabulary; product lookup goes through tools.search.
        from search import load_catalogue
        catalogue = load_catalogue()
        self.vocab = {field: sorted({norm(row[field]) for row in catalogue if row[field]}, key=len, reverse=True)
                      for field in ("category", "colour", "brand")}
        self.sizes = {norm(row["size"]): row["size"] for row in catalogue if row["size"]}

    def start(self, request_id):
        self.request_id = request_id
        self.stream = []
        self.last_filters = None
        self.last_hits = []
        self.last_query_filters = None
        self.had_correction = False

    def observe(self, word):
        self.stream.append(word)
        filters = self._filters(" ".join(self.stream))
        if self._correction_seen():
            self.had_correction = True
        # Do not spend searches on vague prefixes. Search when category and brand
        # provide a meaningful remote-store query, then only if filters change.
        ready = filters.get("category") and filters.get("brand") and (filters.get("colour") or filters.get("size") or filters.get("max_price") is not None)
        if ready and self.last_query_filters is None:
            self.last_hits = self.tools.search(" ".join(self.stream), filters, k=2)
            self.last_query_filters = dict(filters)
        confidence = self._confidence(filters)
        output = {"filters": filters, "confidence": confidence}
        # Corrections and absent price/brand anchors are deliberately never committed early.
        if ENABLE_EARLY_COMMIT and ready and not self.had_correction and len(self.last_hits) == 1 and self._anchored(filters) and confidence >= 0.9:
            output["commit"] = self.last_hits[0]["product_id"]
        return output

    def finish(self):
        filters = self._filters(" ".join(self.stream))
        if filters != self.last_query_filters:
            self.last_hits = self.tools.search(" ".join(self.stream), filters, k=1)
            self.last_query_filters = dict(filters)
        if self.last_hits:
            return self.last_hits[0]["product_id"]
        # Preserve baseline-level recall when an optional filter has no exact match.
        for drop in ("max_price", "size", "brand", "colour", "category"):
            relaxed = dict(filters)
            relaxed.pop(drop, None)
            hits = self.tools.search(" ".join(self.stream), relaxed, k=1)
            if hits:
                return hits[0]["product_id"]
        return None

    def _filters(self, text):
        clean = norm(text)
        tokens = words(text)
        result = {}
        for field in ("category", "colour", "brand"):
            matches = [(clean.rfind(value), value) for value in self.vocab[field] if re.search(rf"\b{re.escape(value)}\b", clean)]
            if matches:
                result[field] = max(matches)[1]
        for phrase, value in {**CATEGORY_ALIASES, **COLOUR_ALIASES}.items():
            if re.search(rf"\b{re.escape(phrase)}\b", clean):
                field = "colour" if value in self.vocab["colour"] else "category"
                result[field] = value
        # Prefer specific compound terms to their generic final word (for example
        # 't shirt' must not collapse to 'shirts').
        if re.search(r"\b(?:t shirt|tshirt|tee)\b", clean):
            result["category"] = "t-shirts"
        if re.search(r"\b(?:denim|denims)\b", clean):
            result["category"] = "jeans"
        if "olive green" in clean:
            result["colour"] = "olive"
        size_matches = list(re.finditer(r"\b(?:size|uk|waist)\s+([a-z0-9]+)\b|\b([a-z0-9]+)\s+(?:size|uk)\b", clean))
        if size_matches:
            token = size_matches[-1].group(1) or size_matches[-1].group(2)
            requested = {"small": "s", "medium": "m", "large": "l", "eight": "8", "nine": "9", "ten": "10", "eleven": "11"}.get(token, token)
            if requested in self.sizes:
                result["size"] = self.sizes[requested]
        for phrase, shorthand in (("double extra large", "xxl"), ("extra large", "xl"), ("extra small", "xs"), ("small", "s"), ("medium", "m"), ("large", "l")):
            if re.search(rf"\b{phrase}\b", clean) and shorthand in self.sizes:
                result["size"] = self.sizes[shorthand]
                break
        standalone_size = re.search(r"\b(?:tee|tshirt|t-shirt|like)\s+(xs|s|m|l|xl|xxl)\b", clean)
        if standalone_size and standalone_size.group(1) in self.sizes:
            result["size"] = self.sizes[standalone_size.group(1)]
        # Phrases such as "oops, XS" correct a previously stated size without repeating 'size'.
        correction_at = max((i for i, token in enumerate(tokens) if token in CORRECTIONS or (token == "no" and i + 1 < len(tokens) and tokens[i + 1] == "wait")), default=-1)
        if correction_at >= 0:
            standalone = [self.sizes[token] for token in tokens[correction_at + 1:] if token in self.sizes]
            if standalone:
                result["size"] = standalone[-1]
        budget = re.search(r"\b(?:under|below|within|max|budget|upto|up to|less than|not more than|ke andar)\b", clean)
        if budget:
            tail = clean[budget.end():]
            compact = re.search(r"(?:rs\.?\s*|₹\s*)?(\d+(?:\.\d+)?)\s*k\b", tail)
            numeric = re.match(r"\s*(?:rs\.?\s*|₹\s*)?(\d[\d,]*)", tail)
            if compact:
                value = int(float(compact.group(1)) * 1000)
            elif numeric:
                value = int(numeric.group(1).replace(",", ""))
            else:
                amount_words = []
                for token in words(tail):
                    if token not in NUMBERS:
                        break
                    amount_words.append(token)
                value = parse_number(amount_words)
            if value is not None:
                result["max_price"] = value
        return result

    def _correction_seen(self):
        text = norm(" ".join(self.stream))
        return any(marker in words(text) for marker in CORRECTIONS) or "no wait" in text or "i meant" in text

    @staticmethod
    def _anchored(filters):
        return filters.get("brand") is not None and filters.get("max_price") is not None and len(filters) >= 4

    @staticmethod
    def _confidence(filters):
        return min(0.98, 0.35 + 0.13 * len(filters)) if len(filters) >= 3 else 0.0
