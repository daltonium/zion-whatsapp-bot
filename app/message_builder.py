"""Translate a menu response into ordered Cloud API /messages requests."""
from app.menu_engine import MenuResponse


def build_messages(to: str, response: MenuResponse, label="Select Option") -> list[dict]:
    result = []

    def add(kind, value):
        result.append({"messaging_product": "whatsapp", "to": to,
                       "type": kind, kind: value})

    text = response.message.strip()
    if not text:
        raise ValueError("Missing message body")

    if response.response_type == "document":
        if not (response.document_url or "").startswith("https://"):
            raise ValueError("Provide a public HTTPS document URL")
        doc = {"link": response.document_url}
        if response.document_name:
            doc["filename"] = response.document_name
        add("document", doc)
    elif response.response_type == "location":
        lat, lon = response.latitude, response.longitude
        if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Invalid location")
        location = {"latitude": lat, "longitude": lon}
        if response.location_name:
            location["name"] = response.location_name
        if response.location_address:
            location["address"] = response.location_address
        add("location", location)

    # Media cannot carry interactive navigation. Follow it with the menu.
    options = response.options
    if not options or len(text) > 1024:
        for i in range(0, len(text), 4096):
            add("text", {"body": text[i:i + 4096]})
        if not options:
            return result
        text = "Choose an option below."

    if len(options) > 10 or len({o.id for o in options}) != len(options):
        raise ValueError("Expected at most ten distinct option IDs")
    rows = []
    for item in options:
        if not (1 <= len(item.title) <= 24 and 1 <= len(item.id) <= 200):
            raise ValueError("Invalid menu row")
        row = {"id": item.id, "title": item.title}
        if item.description:
            row["description"] = item.description[:72]
        rows.append(row)

    if len(rows) <= 3 and all(len(r["title"]) <= 20 and "description" not in r for r in rows):
        kind = "button"
        action = {"buttons": [{"type": "reply", "reply": row} for row in rows]}
    else:
        kind = "list"
        action = {"button": label, "sections": [{"rows": rows}]}
    add("interactive", {"type": kind, "body": {"text": text}, "action": action})
    return result
