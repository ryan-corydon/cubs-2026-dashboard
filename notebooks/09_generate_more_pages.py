"""
Generate Page 2 (Player Ratings) and Page 3 (Odds Tracker).
"""
import json
import uuid
from pathlib import Path

REPORT_DIR = Path(
    r"C:\Users\Ryan\Desktop\cubs-2026-dashboard\powerbi\Cubs 2026 Dashboard.Report\definition"
)
PAGES_DIR = REPORT_DIR / "pages"


def guid():
    return str(uuid.uuid4())


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2), encoding="utf-8")
    print(f"wrote {path}")


def make_page(page_id, display_name):
    write_json(PAGES_DIR / page_id / "page.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
        "name": page_id,
        "displayName": display_name,
        "displayOption": "FitToPage",
        "height": 720,
        "width": 1280,
    })


def visual_container(name, x, y, w, h, z, visual_body):
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "width": w, "height": h, "z": z, "tabOrder": z},
        "visual": visual_body,
    }


def col_projection(table, prop, is_measure=False):
    key = "Measure" if is_measure else "Column"
    return {
        "field": {
            key: {
                "Expression": {"SourceRef": {"Entity": table}},
                "Property": prop,
            }
        },
        "queryRef": f"{table}.{prop}",
        "nativeQueryRef": prop,
    }


def title_object(text):
    return {
        "title": [
            {"properties": {"text": {"expr": {"Literal": {"Value": f"'{text}'"}}}}}
        ]
    }


def make_card(page_id, name, x, y, w, h, z, table, field, is_measure=True, title=None):
    body = {
        "visualType": "card",
        "query": {"queryState": {"Values": {"projections": [col_projection(table, field, is_measure=is_measure)]}}},
        "objects": {},
        "visualContainerObjects": title_object(title) if title else {},
    }
    write_json(PAGES_DIR / page_id / "visuals" / name / "visual.json", visual_container(name, x, y, w, h, z, body))


def make_table(page_id, name, x, y, w, h, z, table, columns, title=None):
    projections = [col_projection(table, c, is_measure=m) for c, m in columns]
    body = {
        "visualType": "tableEx",
        "query": {"queryState": {"Values": {"projections": projections}}},
        "objects": {},
        "visualContainerObjects": title_object(title) if title else {},
    }
    write_json(PAGES_DIR / page_id / "visuals" / name / "visual.json", visual_container(name, x, y, w, h, z, body))


def make_bar_chart(page_id, name, x, y, w, h, z, table, category_col, y_col, title=None):
    body = {
        "visualType": "clusteredBarChart",
        "query": {
            "queryState": {
                "Category": {"projections": [col_projection(table, category_col)]},
                "Y": {"projections": [col_projection(table, y_col)]},
            }
        },
        "objects": {},
        "visualContainerObjects": title_object(title) if title else {},
    }
    write_json(PAGES_DIR / page_id / "visuals" / name / "visual.json", visual_container(name, x, y, w, h, z, body))


def make_textbox(page_id, name, x, y, w, h, z, paragraphs):
    body = {
        "visualType": "textbox",
        "objects": {"general": [{"properties": {"paragraphs": paragraphs}}]},
    }
    write_json(PAGES_DIR / page_id / "visuals" / name / "visual.json", visual_container(name, x, y, w, h, z, body))


def text_run(value, size, color, weight=None, family="Segoe UI"):
    style = {"fontSize": size, "color": color, "fontFamily": family}
    if weight:
        style["fontWeight"] = weight
    return {"value": value, "textStyle": style}


# ============================================================
# Page 2 -- Player Ratings
# ============================================================
page2_id = guid()
make_page(page2_id, "Player Ratings")

make_textbox(
    page2_id, guid(), 20, 20, 1240, 70, 1000,
    [
        {"textRuns": [text_run("Player Ratings", "22px", "#14181F", weight="bold", family="Segoe UI Semibold")]},
        {"textRuns": [text_run("WAR, OPS+, ERA+, and FIP for the current 26-man roster -- real advanced stats, not just batting average and ERA.", "12px", "#5B6472")]},
    ],
)

make_table(
    page2_id, guid(), 20, 100, 1240, 290, 1001,
    "cubs_hitters",
    [("player", False), ("position", False), ("G", False), ("PA", False), ("HR", False),
     ("RBI", False), ("AVG", False), ("OBP", False), ("SLG", False), ("OPS", False),
     ("OPS_plus", False), ("WAR", False)],
    title="Hitters",
)

make_table(
    page2_id, guid(), 20, 400, 1240, 300, 1002,
    "cubs_pitchers",
    [("player", False), ("G", False), ("GS", False), ("W", False), ("L", False), ("SV", False),
     ("IP", False), ("ERA", False), ("WHIP", False), ("FIP", False), ("ERA_plus", False),
     ("SO", False), ("WAR", False)],
    title="Pitchers",
)

# ============================================================
# Page 3 -- Odds Tracker
# ============================================================
page3_id = guid()
make_page(page3_id, "Odds Tracker")

make_textbox(
    page3_id, guid(), 20, 20, 1240, 70, 1000,
    [
        {"textRuns": [text_run("Odds Tracker", "22px", "#14181F", weight="bold", family="Segoe UI Semibold")]},
        {"textRuns": [text_run("From a 5,000-iteration Monte Carlo simulation of the rest of the season and the full MLB playoff bracket.", "12px", "#5B6472")]},
    ],
)

kpi_w, kpi_gap = 292, 20
kpi_x = [20 + i * (kpi_w + kpi_gap) for i in range(4)]
make_card(page3_id, guid(), kpi_x[0], 110, kpi_w, 130, 1001, "division_rankings", "Cubs Division Rank", title="NL Central Rank")
make_card(page3_id, guid(), kpi_x[1], 110, kpi_w, 130, 1002, "season_odds", "Cubs Division %", title="Win NL Central")
make_card(page3_id, guid(), kpi_x[2], 110, kpi_w, 130, 1003, "season_odds", "Cubs Playoff %", title="Make Playoffs")
make_card(page3_id, guid(), kpi_x[3], 110, kpi_w, 130, 1004, "season_odds", "Cubs World Series %", title="Win World Series")

make_bar_chart(
    page3_id, guid(), 20, 260, 600, 440, 1005,
    "cubs_odds_funnel", "stage", "probability",
    title="Cubs' Path to the World Series",
)

make_table(
    page3_id, guid(), 640, 260, 620, 440, 1006,
    "season_odds",
    [("team_name", False), ("division", False), ("current_wins", False),
     ("division_win_pct", False), ("playoff_pct", False), ("world_series_pct", False)],
    title="Full League Odds (all 30 teams)",
)

# ============================================================
# Update pages.json ordering
# ============================================================
pages_json_path = PAGES_DIR / "pages.json"
pages_json = json.loads(pages_json_path.read_text(encoding="utf-8"))
existing_page1_id = pages_json["pageOrder"][0]
pages_json["pageOrder"] = [existing_page1_id, page2_id, page3_id]
write_json(pages_json_path, pages_json)

print(f"\nPage 1 (existing): {existing_page1_id}")
print(f"Page 2 (Player Ratings): {page2_id}")
print(f"Page 3 (Odds Tracker): {page3_id}")
