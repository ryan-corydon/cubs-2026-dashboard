"""
Generate Page 1 visuals: header (wordmark, title, last-updated), a KPI
row (record, games back, division/playoff/World Series odds), an NL
Central standings table, and a division odds comparison chart.
"""
import json
import uuid
from pathlib import Path

REPORT_DIR = Path(
    r"C:\Users\Ryan\Desktop\cubs-2026-dashboard\powerbi\Cubs 2026 Dashboard.Report\definition"
)
PAGE_ID = "b3260c1fc82495b11db0"  # the page Power BI Desktop created
PAGE_DIR = REPORT_DIR / "pages" / PAGE_ID


def guid():
    return str(uuid.uuid4())


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2), encoding="utf-8")
    print(f"wrote {path}")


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


def make_card(name, x, y, w, h, z, table, field, is_measure=True, title=None):
    body = {
        "visualType": "card",
        "query": {"queryState": {"Values": {"projections": [col_projection(table, field, is_measure=is_measure)]}}},
        "objects": {},
        "visualContainerObjects": title_object(title) if title else {},
    }
    write_json(PAGE_DIR / "visuals" / name / "visual.json", visual_container(name, x, y, w, h, z, body))


def make_table(name, x, y, w, h, z, table, columns, title=None):
    projections = [col_projection(table, c, is_measure=m) for c, m in columns]
    body = {
        "visualType": "tableEx",
        "query": {"queryState": {"Values": {"projections": projections}}},
        "objects": {},
        "visualContainerObjects": title_object(title) if title else {},
    }
    write_json(PAGE_DIR / "visuals" / name / "visual.json", visual_container(name, x, y, w, h, z, body))


def make_bar_chart(name, x, y, w, h, z, table, category_col, y_col, title=None):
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
    write_json(PAGE_DIR / "visuals" / name / "visual.json", visual_container(name, x, y, w, h, z, body))


def make_textbox(name, x, y, w, h, z, paragraphs):
    body = {
        "visualType": "textbox",
        "objects": {"general": [{"properties": {"paragraphs": paragraphs}}]},
    }
    write_json(PAGE_DIR / "visuals" / name / "visual.json", visual_container(name, x, y, w, h, z, body))


def text_run(value, size, color, weight=None, family="Segoe UI", align=None):
    style = {"fontSize": size, "color": color, "fontFamily": family}
    if weight:
        style["fontWeight"] = weight
    run = {"value": value, "textStyle": style}
    return run


# ============================================================
# Header: wordmark, title, last-updated
# ============================================================
make_textbox(
    guid(), 20, 20, 200, 70, 1000,
    [{"textRuns": [text_run("CUBS", "26px", "#0E3386", weight="bold", family="Segoe UI Semibold")]}],
)

make_textbox(
    guid(), 240, 20, 660, 70, 1001,
    [
        {"textRuns": [text_run("2026 Chicago Cubs Dashboard", "22px", "#14181F", weight="bold", family="Segoe UI Semibold")]},
        {"textRuns": [text_run("Standings, player ratings, and division/World Series odds", "12px", "#5B6472")]},
    ],
)

make_card(guid(), 920, 20, 340, 70, 1002, "metadata", "last_updated", is_measure=False, title="Last Updated")

# ============================================================
# KPI row
# ============================================================
kpi_y, kpi_h = 110, 110
kpi_w = 228
kpi_gap = 15
kpi_x = [20 + i * (kpi_w + kpi_gap) for i in range(5)]

make_card(guid(), kpi_x[0], kpi_y, kpi_w, kpi_h, 1003, "division_rankings", "Cubs Record", is_measure=True)
make_card(guid(), kpi_x[1], kpi_y, kpi_w, kpi_h, 1004, "division_rankings", "Cubs Games Back", is_measure=True)
make_card(guid(), kpi_x[2], kpi_y, kpi_w, kpi_h, 1005, "season_odds", "Cubs Division %", is_measure=True)
make_card(guid(), kpi_x[3], kpi_y, kpi_w, kpi_h, 1006, "season_odds", "Cubs Playoff %", is_measure=True)
make_card(guid(), kpi_x[4], kpi_y, kpi_w, kpi_h, 1007, "season_odds", "Cubs World Series %", is_measure=True)

# ============================================================
# NL Central standings table + odds comparison chart
# ============================================================
make_table(
    guid(), 20, 250, 600, 450, 1008,
    "nl_central_standings",
    [("division_rank", False), ("team_name", False), ("wins", False), ("losses", False),
     ("win_pct", False), ("games_back", False), ("run_differential", False), ("pyth_win_pct", False)],
    title="NL Central Standings",
)

make_bar_chart(
    guid(), 640, 250, 620, 450, 1009,
    "nl_central_standings", "team_name", "world_series_pct",
    title="World Series Odds — NL Central",
)

print("\nDone.")
