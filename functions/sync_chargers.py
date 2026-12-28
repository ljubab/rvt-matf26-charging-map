import json
import os
import urllib.parse
import urllib.request
from decimal import Decimal

from functions.db import table
from functions.towns import display_name, town_from_address

OCM_URL = "https://api.openchargemap.io/v3/poi"


def fetch_chargers():
    """Downloads every charger in Serbia from Open Charge Map, as a list of dicts."""

    params = urllib.parse.urlencode({
        "key": os.environ["OCM_API_KEY"],
        "countryid": "199,250",  # OCM: 199 = Serbia, 250 = KiM
        "maxresults": 200,
        "compact": "true",
        "verbose": "false",
    })

    request = urllib.request.Request(f"{OCM_URL}?{params}", headers={"User-Agent": "ev-chargers-sync/1.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def to_item(charger):
    """One OCM charger (see docs/ocm-primer.json) -> one item for our DynamoDB table."""

    address = charger.get("AddressInfo") or {}
    town = town_from_address(address)

    item = {
        "chargerId": str(charger["ID"]),
        "town": town,
        "townName": display_name(town, address.get("Town")) if town else None,
        "townRaw": address.get("Town"),
        "title": address.get("Title"),
        "addressLine1": address.get("AddressLine1"),
        "postcode": address.get("Postcode"),
        "latitude": Decimal(str(address["Latitude"])),
        "longitude": Decimal(str(address["Longitude"])),
        "numberOfPoints": charger.get("NumberOfPoints"),
        "isRecentlyVerified": charger.get("IsRecentlyVerified", False),
    }

    return {key: value for key, value in item.items() if value not in (None, "")}


def handler(event, context):
    items = [to_item(charger) for charger in fetch_chargers()]

    with table.batch_writer() as batch:
        for item in items:
            batch.put_item(Item=item)

    print(f"Written {len(items)} chargers")
    return {"written": len(items)}
