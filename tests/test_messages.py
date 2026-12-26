from app.menu_engine import MenuButton, MenuEngine, MenuResponse
from app.message_builder import build_messages


def test_all_menu_paths():
    engine = MenuEngine()
    pending = ["home"]
    seen = set()
    while pending:
        key = pending.pop()
        if key in seen:
            continue
        seen.add(key)
        screen = engine.handle_selection(key)
        assert screen.message != engine.config.menus.messages.invalid_selection
        item = build_messages("123456", screen)[-1]["interactive"]
        action = item["action"]
        if item["type"] == "button":
            rows = [b["reply"] for b in action["buttons"]]
            assert len(rows) <= 3
        else:
            rows = action["sections"][0]["rows"]
            assert len(rows) <= 10
        assert [r["id"] for r in rows] == [o.id for o in screen.options]
        pending.extend(r["id"] for r in rows)
    assert len(seen) > 50


def test_long_text_and_long_title():
    screen = MenuResponse("x"*5000, [MenuButton("a", "Certificate in Theology")])
    a, b, c = build_messages("123456", screen)
    assert a["text"]["body"] + b["text"]["body"] == screen.message
    assert c["interactive"]["type"] == "list"


def test_media_followed_by_navigation():
    screen = MenuResponse("PDF", [MenuButton("home", "Home")], "document",
                          document_url="https://example.org/a.pdf")
    assert [p["type"] for p in build_messages("123456", screen)] == ["document", "interactive"]
    screen = MenuResponse("Map", screen.options, "location", latitude=0, longitude=0)
    assert build_messages("123456", screen)[0]["location"]["longitude"] == 0
