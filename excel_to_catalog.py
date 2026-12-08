"""Convert the shop's Excel sheet into catalog.json for the Gift Finder.

Usage:  uv run excel_to_catalog.py Toy_Gift_Shop_Products.xlsx
"""
import json
import math
import re
import sys
from pathlib import Path

from openpyxl import load_workbook

# accepted header names (lowercase) for each field
COLUMNS = {
    "name": ["product name", "name", "title"],
    "price": ["price (pkr)", "price", "price pkr"],
    "age": ["age range", "age", "ages"],
    "tags": ["category or tags", "tags", "category", "categories"],
    "description": ["description"],
    "stock": ["stock status", "stock", "availability"],
    "url": ["product url", "url", "link", "product link"],
    "skills": ["skills", "skills developed"],  # optional extra column
}
MAX_AGE_OPEN_ENDED = 14  # used for "5+ years"


def parse_price(v):
    if isinstance(v, (int, float)):
        return int(round(v))
    cleaned = re.sub(r"[^\d.]", "", str(v or ""))
    return int(round(float(cleaned))) if cleaned else None


def parse_age(v):
    """'2-5 years' -> (2, 5);  '3+ years' -> (3, 14);  '6-18 months' -> (0, 2)."""
    t = str(v or "").lower().strip()
    nums = [int(n) for n in re.findall(r"\d+", t)]
    if not nums:
        return None
    if "month" in t:
        lo = nums[0] // 12
        hi = math.ceil((nums[1] if len(nums) > 1 else nums[0]) / 12)
        return lo, max(lo, hi)
    if len(nums) >= 2:
        return min(nums[0], nums[1]), max(nums[0], nums[1])
    if "+" in t or "up" in t or "older" in t:
        return nums[0], max(nums[0], MAX_AGE_OPEN_ENDED)
    return nums[0], nums[0]


def parse_stock(v):
    t = str(v or "").lower().strip()
    return not re.search(r"\b(out of stock|sold out|unavailable|no|0|false)\b", t)


def split_list(v):
    return [x.strip().lower() for x in re.split(r"[,;]", str(v or "")) if x.strip()]


def convert(xlsx_path, out_path="catalog.json"):
    wb = load_workbook(xlsx_path, data_only=True)
    ws = wb["Products"] if "Products" in wb.sheetnames else wb.active

    headers = [str(c.value or "").strip().lower() for c in ws[1]]
    index = {}
    for field, names in COLUMNS.items():
        for n in names:
            if n in headers:
                index[field] = headers.index(n)
                break
    missing = [f for f in ("name", "price", "age") if f not in index]
    if missing:
        sys.exit(f"Missing required column(s): {', '.join(missing)}. Found headers: {headers}")

    def cell(row, field):
        i = index.get(field)
        return row[i].value if i is not None else None

    catalog, warnings, placeholders = [], [], []
    for n, row in enumerate(ws.iter_rows(min_row=2), start=2):
        name = str(cell(row, "name") or "").strip()
        if not name:
            continue  # blank row
        price = parse_price(cell(row, "price"))
        age = parse_age(cell(row, "age"))
        if price is None or age is None:
            warnings.append(f"Row {n} ({name}): skipped, could not read "
                            f"{'price' if price is None else 'age range'}")
            continue
        url = str(cell(row, "url") or "").strip()
        if "example.com" in url:
            placeholders.append(name)
        catalog.append({
            "id": len(catalog) + 1,
            "name": name,
            "price": price,
            "min_age": age[0],
            "max_age": age[1],
            "tags": split_list(cell(row, "tags")),
            "skills": split_list(cell(row, "skills")),
            "description": str(cell(row, "description") or "").strip(),
            "in_stock": parse_stock(cell(row, "stock")),
            "url": url,
        })

    Path(out_path).write_text(json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(catalog)} products to {out_path}")
    if placeholders:
        warnings.append(f"{len(placeholders)} product URL(s) are still example.com placeholders")
    for w in warnings:
        print("  WARNING:", w)
    return catalog


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "Toy_Gift_Shop_Products.xlsx"
    dst = sys.argv[2] if len(sys.argv) > 2 else "catalog.json"
    convert(src, dst)
