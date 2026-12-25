from functions.db import table
from functions.responses import json_response

def handler(event, context):
    result = table.scan()
    chargers = result["Items"]

    return json_response(200, {"count": len(chargers), "chargers": chargers})