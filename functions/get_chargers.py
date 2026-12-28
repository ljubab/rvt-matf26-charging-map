from boto3.dynamodb.conditions import Key

from functions.db import table
from functions.responses import json_response
from functions.towns import town_for_search


def handler(event, context):
    params = event.get("queryStringParameters") or {}
    town = town_for_search(params.get("town"))

    if not town:
        return json_response(400, {"error": "Missing town"})

    result = table.query(
        IndexName="TownIndex",
        KeyConditionExpression=Key("town").eq(town),
    )
    chargers = result["Items"]

    return json_response(200, {"count": len(chargers), "chargers": chargers})