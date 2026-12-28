from collections import Counter, defaultdict

from functions.db import table
from functions.responses import json_response


def scan_towns():
    """svi gradovi iz tabele; scan cita celu tabelu, ali vraca samo polja town i townName"""
    items = []
    params = {"ProjectionExpression": "town, townName"}

    # jedan scan vraca najvise 1 MB, pa se nastavlja od LastEvaluatedKey dok ga ima
    while True:
        result = table.scan(**params)
        items.extend(result["Items"])
        if "LastEvaluatedKey" not in result:
            return items
        params["ExclusiveStartKey"] = result["LastEvaluatedKey"]


def handler(event, context):
    counts = Counter()                 # "beograd" -> 42
    names = defaultdict(Counter)       # "beograd" -> {"Beograd": 42}

    for item in scan_towns():
        town = item.get("town")
        if not town:
            continue
        counts[town] += 1

        if item.get("townName"):
            names[town][item["townName"]] += 1

    # za prikaz: srpski naziv koji sync upisuje uz svaki punjac (townName)
    towns = [
        {
            "town": town,
            "name": names[town].most_common(1)[0][0] if names[town] else town.title(),
            "chargers": count,
        }
        for town, count in counts.items()
    ]
    # sortiranje po normalizovanom nazivu, da "Čačak" ne ide na kraj zbog Č
    towns.sort(key=lambda t: t["town"])

    return json_response(200, {"count": len(towns), "towns": towns})
