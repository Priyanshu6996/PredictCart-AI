from __future__ import annotations

from .models import Filters
from .parser import normalise


def canonicalise_catalogue(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    aliases = {"id": ("id", "product_id", "sku"), "name": ("name", "product_name", "title"), "category": ("category", "product_category"), "colour": ("colour", "color"), "size": ("size",), "brand": ("brand", "manufacturer"), "price": ("price", "cost", "mrp")}
    result = []
    for raw in rows:
        lower = {normalise(k): v for k, v in raw.items()}
        row = {field: next((lower[key] for key in names if key in lower), None) for field, names in aliases.items()}
        row["_raw"] = raw
        result.append(row)
    return result


def search(catalogue: list[dict[str, object]], filters: Filters) -> list[dict[str, object]]:
    def match(row: dict[str, object]) -> bool:
        for field in ("category", "colour", "size", "brand"):
            wanted, value = getattr(filters, field), row.get(field)
            if wanted is not None:
                choices = wanted if isinstance(wanted, tuple) else (wanted,)
                if normalise(value) not in {normalise(choice) for choice in choices}:
                    return False
        if filters.max_price is not None:
            try:
                if float(str(row.get("price")).replace(",", "")) > filters.max_price:
                    return False
            except (TypeError, ValueError):
                return False
        return True
    return [row for row in catalogue if match(row)]
