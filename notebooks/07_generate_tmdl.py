"""
Generate TMDL table definitions for the Power BI semantic model directly
from the export CSVs, so column names/types always match the actual data
and every lineageTag GUID is valid and unique.
"""
import uuid
import pandas as pd
from pathlib import Path

EXPORTS_DIR = r"C:\Users\Ryan\Desktop\cubs-2026-dashboard\exports"
TABLES_DIR = Path(
    r"C:\Users\Ryan\Desktop\cubs-2026-dashboard\powerbi\Cubs 2026 Dashboard.SemanticModel\definition\tables"
)
TABLES_DIR.mkdir(parents=True, exist_ok=True)

CUBS_TEAM_ID = 112


def guid():
    return str(uuid.uuid4())


def dtype_map(pandas_dtype, col_name=""):
    if pandas_dtype == "int64":
        return "int64", "Int64.Type", "sum", "0"
    if pandas_dtype == "float64":
        is_pct = "pct" in col_name.lower() or "probability" in col_name.lower()
        return "double", "type number", "sum", ("0.0%" if is_pct else None)
    return "string", "type text", "none", None


TABLES = [
    "team_standings",
    "division_rankings",
    "season_odds",
    "nl_central_standings",
    "cubs_odds_funnel",
    "cubs_upcoming_games",
    "cubs_last_10_games",
    "cubs_best_of",
    "cubs_hitters",
    "cubs_pitchers",
    "metadata",
]

# Measures: (table, name, DAX, formatString)
MEASURES = {
    "season_odds": [
        ("Cubs World Series %", 'CALCULATE(MAX(season_odds[world_series_pct]), season_odds[team_id] = 112)', "0.0%"),
        ("Cubs Division %", 'CALCULATE(MAX(season_odds[division_win_pct]), season_odds[team_id] = 112)', "0.0%"),
        ("Cubs Playoff %", 'CALCULATE(MAX(season_odds[playoff_pct]), season_odds[team_id] = 112)', "0.0%"),
        ("Cubs Avg Projected Wins", 'CALCULATE(MAX(season_odds[avg_projected_wins]), season_odds[team_id] = 112)', "0.0"),
    ],
    "division_rankings": [
        ("Cubs Wins", 'CALCULATE(MAX(division_rankings[wins]), division_rankings[team_id] = 112)', "0"),
        ("Cubs Losses", 'CALCULATE(MAX(division_rankings[losses]), division_rankings[team_id] = 112)', "0"),
        ("Cubs Games Back", 'CALCULATE(MAX(division_rankings[games_back]), division_rankings[team_id] = 112)', "0.0"),
        ("Cubs Division Rank", 'CALCULATE(MAX(division_rankings[division_rank]), division_rankings[team_id] = 112)', "0"),
        (
            "Cubs Record",
            '"" & CALCULATE(MAX(division_rankings[wins]), division_rankings[team_id] = 112) '
            '& "-" & CALCULATE(MAX(division_rankings[losses]), division_rankings[team_id] = 112)',
            None,
        ),
    ],
    "cubs_best_of": [
        ("Best Batter", 'CALCULATE(MAX(cubs_best_of[display_text]), cubs_best_of[category] = "Best Batter")', None),
        ("Best Pitcher", 'CALCULATE(MAX(cubs_best_of[display_text]), cubs_best_of[category] = "Best Pitcher")', None),
        ("Best Fielder", 'CALCULATE(MAX(cubs_best_of[display_text]), cubs_best_of[category] = "Best Fielder")', None),
    ],
}

for table_name in TABLES:
    csv_path = f"{EXPORTS_DIR}\\{table_name}.csv"
    df = pd.read_csv(csv_path)
    n_cols = len(df.columns)

    lines = [f"table {table_name}", f"\tlineageTag: {guid()}", ""]

    col_type_exprs = []
    for col in df.columns:
        tmdl_type, m_type, summarize_by, format_string = dtype_map(str(df[col].dtype), col)
        safe_col = f"'{col}'" if any(c in col for c in "+ ") else col
        lines.append(f"\tcolumn {safe_col}")
        lines.append(f"\t\tdataType: {tmdl_type}")
        if format_string:
            lines.append(f"\t\tformatString: {format_string}")
        lines.append(f"\t\tlineageTag: {guid()}")
        lines.append(f"\t\tsummarizeBy: {summarize_by}")
        lines.append(f"\t\tsourceColumn: {col}")
        lines.append("")
        lines.append("\t\tannotation SummarizationSetBy = Automatic")
        lines.append("")
        col_type_exprs.append(f'{{"{col}", {m_type}}}')

    for name, expr, fmt in MEASURES.get(table_name, []):
        lines.append(f"\tmeasure '{name}' = {expr}")
        if fmt:
            lines.append(f"\t\tformatString: {fmt}")
        lines.append(f"\t\tlineageTag: {guid()}")
        lines.append("")

    type_list = ", ".join(col_type_exprs)
    lines.append(f"\tpartition {table_name} = m")
    lines.append("\t\tmode: import")
    lines.append("\t\tsource =")
    lines.append("\t\t\t\tlet")
    lines.append(
        f'\t\t\t\t    Source = Csv.Document(File.Contents("{csv_path}"),'
        f'[Delimiter=",", Columns={n_cols}, Encoding=65001, QuoteStyle=QuoteStyle.None]),'
    )
    lines.append(
        '\t\t\t\t    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),'
    )
    lines.append(
        f'\t\t\t\t    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{{type_list}}})'
    )
    lines.append("\t\t\t\tin")
    lines.append('\t\t\t\t    #"Changed Type"')
    lines.append("")
    lines.append("\tannotation PBI_ResultType = Table")
    lines.append("")

    out_path = TABLES_DIR / f"{table_name}.tmdl"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {out_path}")

print("\nDone.")
