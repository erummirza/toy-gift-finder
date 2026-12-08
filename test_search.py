from search import load_catalog, search_products

C = load_catalog()

def names(r):
    return [m["name"] for m in r["matches"]]

def check(label, ok):
    print(("PASS" if ok else "FAIL"), "-", label)
    return ok

results = []
results.append(check("T-Rex finds dinosaur toys",
    any("Dino" in n for n in names(search_products(C, 6, 4000, ["T-Rex"])))))
results.append(check("jurassic finds dinosaur toys",
    any("Dino" in n for n in names(search_products(C, 6, 4000, ["jurassic"])))))
results.append(check("plural 'dinosaurs' works",
    len(search_products(C, 6, 4000, ["dinosaurs"])["matches"]) >= 2))
results.append(check("soccer finds football",
    "Football Set (Size 3 + Pump)" in names(search_products(C, 8, 3000, ["soccer"]))))
results.append(check("gaari (Roman Urdu) finds RC car",
    "Remote Control Monster Car" in names(search_products(C, 8, 6000, ["gaari"]))))
results.append(check("drawing finds art box",
    "Art & Craft Creativity Box" in names(search_products(C, 6, 3000, ["drawing"]))))
r = search_products(C, 9, 8000, ["robots"])
results.append(check("robots: in catalog but out of stock is reported",
    r["matches"] == [] and "Beginner Robot Coding Toy" in r.get("matching_but_out_of_stock", [])))
r = search_products(C, 6, 4000, ["dinosaur"])
results.append(check("no padding: dinosaur results are all dinosaur-related",
    all("dinosaur" in " ".join(m["matched_interests"]) for m in r["matches"]) and len(r["matches"]) == 2))
r = search_products(C, 1, 500, [])
results.append(check("1-year-old under Rs 500: no matches + cheapest option offered",
    r["matches"] == [] and "cheapest_for_age" in r))
r = search_products(C, 6, 4000, ["quantum physics"])
results.append(check("unknown interest: honest 'no match' with alternatives",
    r["matches"] == [] and "other_options" in r))
r = search_products(C, 5, 4000, [])
results.append(check("no interests: returns age/budget fits", len(r["matches"]) > 0))

print(f"\n{sum(results)}/{len(results)} passed")
