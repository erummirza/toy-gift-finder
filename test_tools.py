"""Checks that the bot routes tool calls correctly (no AI key or internet needed)."""
import json
import os
os.environ.setdefault("GEMINI_API_KEY", "test-key")
import bot

def check(label, ok):
    print(("PASS" if ok else "FAIL"), "-", label)
    return bool(ok)

res = []
r = bot._run_tool("browse_catalog", "{}")
res.append(check("browse_catalog with no arguments lists products", r["total_matching_in_stock"] == 11))
r = bot._run_tool("browse_catalog", json.dumps({"keyword": "puzzle", "page": 1}))
res.append(check("browse_catalog keyword works", r["total_matching_in_stock"] >= 1))
r = bot._run_tool("browse_catalog", "not json")
res.append(check("browse_catalog bad JSON handled", "error" in r))
r = bot._run_tool("search_products", json.dumps({"age": 6, "max_price": 4000, "interests": ["dino"]}))
res.append(check("search_products still works", len(r["matches"]) == 2))
r = bot._run_tool("search_products", "{}")
res.append(check("search_products without age handled", "error" in r))
r = bot._run_tool("delete_everything", "{}")
res.append(check("unknown tool handled", "error" in r))
names = [t["function"]["name"] for t in bot.TOOLS]
res.append(check("both tools registered", names == ["search_products", "browse_catalog"]))
res.append(check("prompt tells bot not to ask age for browsing", "browse_catalog" in bot.SYSTEM))
print(f"\n{sum(res)}/{len(res)} passed")
