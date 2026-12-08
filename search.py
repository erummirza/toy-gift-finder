"""Product search for the Gift Finder: synonyms, plurals, weighted relevance."""
import json
import re

# ---- Synonym groups: any word in a group matches products about that topic ----
SYNONYM_GROUPS = [
    {"dinosaur", "dino", "t rex", "trex", "tyrannosaurus", "jurassic", "raptor",
     "triceratops", "fossil", "prehistoric"},
    {"robot", "coding", "programming", "code", "ai"},
    {"car", "vehicle", "truck", "rc", "remote control", "racing", "monster truck",
     "gaari", "gadi"},
    {"science", "experiment", "chemistry", "lab", "volcano", "scientist"},
    {"art", "drawing", "painting", "craft", "colouring", "coloring", "creative",
     "crayon", "sketch"},
    {"music", "piano", "instrument", "keyboard", "singing", "musical"},
    {"doll", "dolls", "dollhouse", "doll house", "barbie", "pretend play",
     "gudiya", "pretend"},
    {"building", "blocks", "construction", "lego", "builder"},
    {"football", "soccer", "sports", "sport", "ball", "outdoor"},
    {"puzzle", "jigsaw", "brain teaser"},
    {"teddy", "plush", "soft toy", "stuffed", "bear", "stuffed animal"},
    {"board game", "family game", "strategy", "adventure"},
    {"stem", "learning", "educational", "logic"},
]


def norm(text):
    """Lowercase, turn punctuation/hyphens into spaces, collapse spaces."""
    return re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()


def stem(word):
    """Very light plural handling: dinosaurs -> dinosaur, puzzles -> puzzle."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def stem_phrase(text):
    return " ".join(stem(w) for w in norm(text).split())


# Build lookup: stemmed term -> set of all stemmed terms in its group(s)
_GROUPS = [{stem_phrase(t) for t in g} for g in SYNONYM_GROUPS]
_LOOKUP = {}
for g in _GROUPS:
    for term in g:
        _LOOKUP.setdefault(term, set()).update(g)


def expand(interest):
    """Return all terms that count as a match for one interest."""
    t = stem_phrase(interest)
    terms = {t} | _LOOKUP.get(t, set())
    # also try the last word, e.g. "toy robots" -> "robot"
    if " " in t:
        for w in t.split():
            terms |= _LOOKUP.get(w, set())
    return terms


def _contains(field_text, term):
    return f" {term} " in f" {field_text} "


def _weight(product, terms):
    """Best field weight at which any term matches (name/tags 3, skills 2, description 1)."""
    fields = [
        (3, stem_phrase(product["name"])),
        (3, " | ".join(stem_phrase(t) for t in product["tags"])),
        (2, " | ".join(stem_phrase(s) for s in product["skills"])),
        (1, stem_phrase(product["description"])),
    ]
    best = 0
    for weight, text in fields:
        text = text.replace(" | ", " ")
        if any(_contains(text, t) for t in terms):
            best = max(best, weight)
    return best


def _brief(p, matched=None):
    out = {"name": p["name"], "price": p["price"],
           "ages": f"{p['min_age']}-{p['max_age']}",
           "skills": p["skills"], "description": p["description"]}
    if p.get("url"):
        out["url"] = p["url"]
    if matched:
        out["matched_interests"] = matched
    return out


def load_catalog(path="catalog.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def search_products(catalog, age, max_price=None, interests=None, limit=5):
    interests = [i for i in (interests or []) if str(i).strip()]
    expanded = {i: expand(i) for i in interests}

    in_age = [p for p in catalog if p["min_age"] <= age <= p["max_age"]]
    in_budget = [p for p in in_age if not max_price or p["price"] <= max_price]

    scored, out_of_stock = [], []
    for p in in_budget:
        total, matched = 0, []
        for interest, terms in expanded.items():
            w = _weight(p, terms)
            if w:
                total += w
                matched.append(interest)
        if interests and total == 0:
            continue                      # no padding with unrelated items
        if not p["in_stock"]:
            out_of_stock.append(p["name"])
            continue
        scored.append((total, p, matched))

    scored.sort(key=lambda x: (-x[0], x[1]["price"]))
    result = {"matches": [_brief(p, m) for _, p, m in scored[:limit]]}
    if out_of_stock:
        result["matching_but_out_of_stock"] = out_of_stock

    if not result["matches"]:
        stocked_in_budget = [p for p in in_budget if p["in_stock"]]
        stocked_in_age = [p for p in in_age if p["in_stock"]]
        if not in_age:
            result["note"] = "No products in the catalog for this age."
        elif not stocked_in_budget and stocked_in_age:
            cheapest = min(stocked_in_age, key=lambda p: p["price"])
            result["note"] = ("Nothing for this age within the budget. "
                              "Cheapest option for this age is shown.")
            result["cheapest_for_age"] = _brief(cheapest)
        else:
            result["note"] = ("No products match these interests for this age and "
                              "budget. Other in-budget options are shown; say clearly "
                              "that they are not an exact match.")
            result["other_options"] = [_brief(p) for p in
                                       sorted(stocked_in_budget,
                                              key=lambda p: p["price"])[:3]]
    return result


def list_products(catalog, keyword=None, page=1, page_size=8):
    """Browse the shop: in-stock products, any age or budget, a page at a time.
    Optional keyword (synonyms and plurals work) narrows the list."""
    items = [p for p in catalog if p["in_stock"]]
    if keyword and str(keyword).strip():
        terms = expand(keyword)
        items = [p for p in items if _weight(p, terms)]
    total = len(items)
    try:
        page = max(1, int(page))
    except (TypeError, ValueError):
        page = 1
    start = (page - 1) * page_size
    chunk = items[start:start + page_size]
    result = {
        "total_matching_in_stock": total,
        "page": page,
        "showing": f"{start + 1}-{start + len(chunk)}" if chunk else "none",
        "has_more": start + page_size < total,
        "products": [_brief(p) for p in chunk],
    }
    if not chunk:
        result["note"] = ("No products found for this keyword." if page == 1
                          else "No more products. That was the end of the list.")
    return result
