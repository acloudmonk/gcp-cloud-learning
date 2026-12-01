import json


if __name__ == "__main__":
    quantities = (3, 5, 2)
    summary = {
        "event": "batch_complete",
        "item_types": len(quantities),
        "total_units": sum(quantities),
    }
    print(json.dumps(summary))
