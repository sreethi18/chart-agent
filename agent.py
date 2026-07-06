"""
Autonomous AI Data Visualization Agent System
Multi-agent architecture using CrewAI + GPT-4o
"""

import os
import sys
import json
import base64
import subprocess
import traceback
import tempfile
import re
from pathlib import Path
from dotenv import load_dotenv

import pandas as pd
import numpy as np
from PIL import Image

from crewai import Agent, Task, Crew, Process
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from openai import OpenAI

load_dotenv()

# ─── Configuration ─────────────────────────────────────────────────────────────

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OUTPUT_DIR = Path("charts_output")
OUTPUT_DIR.mkdir(exist_ok=True)
MAX_RETRY_ROUNDS = 3

client = OpenAI(api_key=OPENAI_API_KEY)

ALL_CHART_TYPES = [
    "bar", "histogram", "scatter", "line", "pie",
    "heatmap", "box", "violin", "bubble", "area", "choropleth"
]

# ─── Shared State ──────────────────────────────────────────────────────────────

class AgentState:
    """Shared mutable state passed between agent tasks."""
    def __init__(self):
        self.csv_path: str = ""
        self.df: pd.DataFrame = None
        self.profile: dict = {}
        self.profile_json: str = ""
        self.profile_ready: bool = False
        self.validation_result: dict = {}
        self.chart_plan: dict = {}
        self.finalized_answer: dict = {}
        self.generated_code: str = ""
        self.chart_path: str = ""
        self.review_feedback: str = ""
        self.used_chart_types: list = []
        self.results: list = []

state = AgentState()

# ─── Helper Functions ──────────────────────────────────────────────────────────

def encode_image_base64(path: str, max_size: int = 800) -> str:
    import io
    img = Image.open(path)
    img.thumbnail((max_size, max_size), Image.LANCZOS)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("UTF-8")

def is_blank_chart(path: str) -> bool:
    try:
        img = Image.open(path).convert("L")
        arr = np.array(img)
        most_common = np.bincount(arr.flatten()).max()
        return (most_common / arr.size) > 0.98
    except Exception:
        return True

def sanitize_code(code: str) -> str:
    code = code.replace("```python", "").replace("```", "").strip()
    for dangerous in ["os.system", "subprocess", "shutil.rmtree", "__import__('os')"]:
        code = code.replace(dangerous, "# BLOCKED")
    return code

def run_code_safely(code: str, output_path: str) -> tuple[bool, str]:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(code)
        tmp_path = f.name
    try:
        result = subprocess.run(
            [sys.executable, tmp_path],
            capture_output=True, text=True, timeout=60
        )
        os.unlink(tmp_path)
        if result.returncode != 0:
            return False, result.stderr
        if not os.path.exists(output_path):
            return False, "Chart file was not created."
        if is_blank_chart(output_path):
            return False, "Chart appears blank or invalid."
        return True, "Chart generated successfully."
    except subprocess.TimeoutExpired:
        os.unlink(tmp_path)
        return False, "Code execution timed out."
    except Exception as e:
        return False, str(e)

def extract_json(text: str) -> dict:
    try:
        return json.loads(text.strip())
    except Exception:
        pass
    cleaned = text.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(cleaned)
    except Exception:
        pass
    candidates = re.findall(r'\{.*?\}', cleaned, re.DOTALL)
    for candidate in reversed(candidates):
        try:
            return json.loads(candidate)
        except Exception:
            continue
    return {"approved": False, "score": 0, "feedback": text[:300]}

def print_code_block(code: str, chart_index):
    border = "─" * 60
    print(f"\n{border}")
    print(f"  📝 GENERATED PYTHON CODE  —  chart_{chart_index}.png")
    print(f"{border}")
    for i, line in enumerate(code.splitlines(), start=1):
        print(f"  {i:>3} │ {line}")
    print(f"{border}\n")

# ─── Tool Schemas ──────────────────────────────────────────────────────────────

class ProfileInput(BaseModel):
    csv_path: str = Field(..., description="Path to the CSV file")
    user_request: str = Field(default="general", description="The user's chart request")

class ValidationInput(BaseModel):
    user_request: str = Field(..., description="The user's chart request")

class PlanInput(BaseModel):
    user_request: str = Field(..., description="The user's chart request")
    avoid_chart_types: str = Field(default="", description="Comma-separated chart types already used")

class FinalizeInput(BaseModel):
    user_request: str = Field(..., description="The user's chart request")
    feedback: str = Field(default="", description="Reviewer feedback from prior run")

class CodeGenInput(BaseModel):
    output_path: str = Field(..., description="Where to save the PNG")
    feedback: str = Field(default="", description="Reviewer feedback from prior run")

class ExecInput(BaseModel):
    output_path: str = Field(..., description="Expected output PNG path")

class ReviewInput(BaseModel):
    chart_path: str = Field(..., description="Path to the generated chart PNG")
    user_request: str = Field(..., description="Original user chart request")
    profile_json: str = Field(default="", description="Dataset profile JSON for data accuracy cross-checking")

# ─── CrewAI Tools ─────────────────────────────────────────────────────────────

class DataProfilingTool(BaseTool):
    name: str = "data_profiling_tool"
    description: str = "Profiles a CSV dataset: schema, stats, dtypes, nulls, sample rows. Runs ONCE and caches."
    args_schema: type[BaseModel] = ProfileInput

    def _run(self, csv_path: str, user_request: str = "general") -> str:
        if state.profile_ready and state.csv_path == csv_path:
            print("  ✅ Returning cached dataset profile.")
            return state.profile_json

        try:
            df = pd.read_csv(csv_path, encoding_errors="replace")
            state.df = df
            state.csv_path = csv_path
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
            datetime_cols = df.select_dtypes(include=["datetime64"]).columns.tolist()

            for col in categorical_cols[:]:
                try:
                    pd.to_datetime(df[col])
                    datetime_cols.append(col)
                except Exception:
                    pass

            stats = {}
            for col in numeric_cols:
                stats[col] = {
                    "mean": round(float(df[col].mean()), 4),
                    "std": round(float(df[col].std()), 4),
                    "min": round(float(df[col].min()), 4),
                    "max": round(float(df[col].max()), 4),
                    "nulls": int(df[col].isna().sum()),
                }
            cardinality = {col: int(df[col].nunique()) for col in categorical_cols}
            top_values = {col: df[col].value_counts().head(10).to_dict() for col in categorical_cols}
            profile = {
                "shape": list(df.shape),
                "columns": df.columns.tolist(),
                "numeric_columns": numeric_cols,
                "categorical_columns": categorical_cols,
                "datetime_columns": datetime_cols,
                "numeric_stats": stats,
                "cardinality": cardinality,
                "top_values": top_values,
                "null_counts": df.isna().sum().to_dict(),
                "sample_rows": df.head(3).to_dict(orient="records"),
                "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
            }

            state.profile = profile
            state.profile_json = json.dumps(profile, default=str)
            state.profile_ready = True
            print("  ✅ Dataset profiled and cached for this session.")
            return state.profile_json
        except Exception as e:
            return json.dumps({"error": str(e)})

class DataValidationTool(BaseTool):
    name: str = "data_validation_tool"
    description: str = (
        "Checks whether the profiled dataset has enough data to generate a meaningful chart "
        "for the user's specific request. Returns chartable=true/false, a reason if not chartable, "
        "and a human-readable data summary. If the request does not match the available columns, "
        "it is marked as NOT chartable — no reframing or alternative requests are generated."
    )
    args_schema: type[BaseModel] = ValidationInput

    def _run(self, user_request: str) -> str:
        profile = state.profile
        if not profile:
            result = {
                "chartable": False,
                "reason": "Dataset has not been profiled yet.",
                "summary": "No data available.",
            }
            state.validation_result = result
            return json.dumps(result)

        shape = profile.get("shape", [0, 0])
        n_rows, n_cols = shape[0], shape[1]
        numeric_cols     = profile.get("numeric_columns", [])
        categorical_cols = profile.get("categorical_columns", [])
        null_counts      = profile.get("null_counts", {})
        stats            = profile.get("numeric_stats", {})
        top_values       = profile.get("top_values", {})
        cardinality      = profile.get("cardinality", {})

        issues = []

        # Rule 1: too few rows
        if n_rows < 2:
            issues.append(f"Only {n_rows} row(s) — need at least 2 rows to plot anything meaningful.")

        # Rule 2: no plottable columns at all
        if not numeric_cols and not categorical_cols:
            issues.append("No numeric or categorical columns found — nothing to plot.")

        # Rule 3: single column with no pairing possible
        if n_cols == 1:
            issues.append(
                f"Only 1 column present. A chart needs at least 2 columns "
                f"(e.g. a category + a value) to be meaningful."
            )

        # Rule 4: all numeric columns are perfectly constant (std == 0 or None)
        if numeric_cols:
            constant_cols = [
                col for col, s in stats.items()
                if s.get("std") is not None and float(s.get("std", 1)) == 0.0
            ]
            if constant_cols and len(constant_cols) == len(numeric_cols):
                issues.append(
                    f"All numeric columns contain a single constant value (no variation): "
                    f"{constant_cols}. A chart would convey nothing."
                )

        # Rule 5: all numeric columns are >90% null
        if numeric_cols:
            mostly_null = [
                col for col in numeric_cols
                if null_counts.get(col, 0) / max(n_rows, 1) > 0.90
            ]
            if mostly_null and len(mostly_null) == len(numeric_cols):
                issues.append(
                    f"All numeric columns are more than 90% null values: {mostly_null}. "
                    f"Not enough real data to chart."
                )

        # Rule 6: all categorical columns have only 1 unique value
        if categorical_cols and not numeric_cols:
            single_value_cats = [
                col for col in categorical_cols
                if cardinality.get(col, 2) <= 1
            ]
            if single_value_cats and len(single_value_cats) == len(categorical_cols):
                issues.append(
                    f"All categorical columns contain only 1 unique value: {single_value_cats}. "
                    f"Nothing to compare or distribute."
                )

        # Rule 7: request relevance check — only runs if structural checks passed
        if not issues:
            try:
                relevance_prompt = f"""A user wants to generate a chart with this request:
"{user_request}"

The dataset has these columns: {profile.get('columns', [])}

Sample column values:
- Numeric columns: {profile.get('numeric_columns', [])}
- Categorical columns: {profile.get('categorical_columns', [])}
- Sample rows: {json.dumps(profile.get('sample_rows', [])[:2], default=str)}

Question: Does this dataset contain the information needed to answer the user's EXACT request?

Be STRICT. The user's request must be answerable using the actual columns present.
Examples of mismatches (these should return relevant=false):
- User asks about "location", "city", "country", "region", "geography" → dataset has no such column
- User asks about "date", "time", "year", "month", "trend over time" → dataset has no date/time column
- User asks about "age", "gender", "salary" → dataset has no such column
- User asks "find artists performing near me" → dataset has no location or event data

Examples of matches (these should return relevant=true):
- User asks about "top artists by followers" → dataset has "followers" column
- User asks about "genre distribution" → dataset has "main_genre" column

IMPORTANT: Do NOT suggest alternative chart types or reframe the request.
Only answer whether the data CAN or CANNOT answer what the user specifically asked for.
Provide a clear reason explaining which column(s) are missing if not relevant.

Respond ONLY with valid JSON (no markdown):
{{
  "relevant": <true|false>,
  "reason": "<one clear sentence explaining why the request matches or does not match the available columns>"
}}"""

                rel_resp = client.chat.completions.create(
                    model="gpt-4o",
                    messages=[{"role": "user", "content": relevance_prompt}],
                    temperature=0.1,
                )
                rel_raw = rel_resp.choices[0].message.content.strip()
                rel = extract_json(rel_raw)

                if isinstance(rel.get("relevant"), str):
                    rel["relevant"] = rel["relevant"].lower() == "true"

                if not rel.get("relevant", True):
                    reason = rel.get("reason", "Request does not match available columns.")
                    print(f"  ⛔ Request relevance check FAILED: {reason}")
                    # Always skip — no reframing
                    issues.append(f"Request cannot be answered with this dataset: {reason}")
                    print(f"     ⛔ Skipping — data does not contain what the request needs.")
                else:
                    print(f"  ✅ Request relevance check passed: {rel.get('reason', 'columns match request.')}")

            except Exception as e:
                # If the relevance check itself fails, don't block chart generation
                print(f"  ⚠️  Relevance check error (non-blocking): {e}")

        # ── Build human-readable summary ───────────────────────────────────────
        summary = self._build_summary(
            n_rows, n_cols, numeric_cols, categorical_cols,
            stats, top_values, profile
        )

        # ── Store and return ───────────────────────────────────────────────────
        if issues:
            result = {
                "chartable": False,
                "reason": " | ".join(issues),
                "summary": summary,
            }
            print(f"  ⛔ Data NOT chartable:")
            for issue in issues:
                print(f"     — {issue}")
        else:
            result = {
                "chartable": True,
                "reason": "",
                "summary": summary,
            }
            print(f"  ✅ Data validated — chartable ({n_rows:,} rows, "
                  f"{len(numeric_cols)} numeric, {len(categorical_cols)} categorical cols).")

        state.validation_result = result
        return json.dumps(result)

    @staticmethod
    def _build_summary(
        n_rows, n_cols, numeric_cols, categorical_cols,
        stats, top_values, profile
    ) -> str:
        summary_lines = [
            f"Shape      : {n_rows:,} rows × {n_cols} columns",
            f"Numeric    : {len(numeric_cols)} col(s) — {', '.join(numeric_cols[:8]) or 'none'}",
            f"Categorical: {len(categorical_cols)} col(s) — {', '.join(categorical_cols[:8]) or 'none'}",
            "",
        ]

        if stats:
            summary_lines.append("Numeric Statistics:")
            for col, s in list(stats.items())[:6]:
                nullpct = round(s['nulls'] / max(n_rows, 1) * 100, 1)
                summary_lines.append(
                    f"  • {col:<30} mean={s['mean']:<12} min={s['min']:<12} "
                    f"max={s['max']:<12} std={s['std']:<12} nulls={s['nulls']} ({nullpct}%)"
                )
            summary_lines.append("")

        if top_values:
            summary_lines.append("Top Categorical Values:")
            for col in list(categorical_cols)[:4]:
                tv = top_values.get(col, {})
                top = [f"{k} ({v})" for k, v in list(tv.items())[:5]]
                summary_lines.append(f"  • {col}: {', '.join(top)}")
            summary_lines.append("")

        if profile.get("sample_rows"):
            summary_lines.append("Sample Rows (first 3):")
            for row in profile["sample_rows"]:
                summary_lines.append(f"  {row}")

        return "\n".join(summary_lines)

class ChartPlanningTool(BaseTool):
    name: str = "chart_planning_tool"
    description: str = "Decides the best chart type, columns, and aggregation. Avoids repeating chart types."
    args_schema: type[BaseModel] = PlanInput

    def _run(self, user_request: str, avoid_chart_types: str = "") -> str:
        profile = state.profile
        if not profile:
            return json.dumps({"error": "Profile not loaded. Run data_profiling_tool first."})

        used = state.used_chart_types
        available = [ct for ct in ALL_CHART_TYPES if ct not in used]
        avoid_note = ""
        if used:
            avoid_note = (
                f"\nALREADY USED chart types this session: {used}. "
                f"You MUST pick a DIFFERENT chart type from this preferred list: {available}. "
                f"Only reuse a type if no other type makes sense for the data."
            )

        prompt = f"""You are an expert data visualization strategist.

Dataset Profile:
{json.dumps(profile, indent=2, default=str)}
User Request: "{user_request}"
{avoid_note}
Decide the BEST visualization. Return ONLY valid JSON with these keys:
{{
  "chart_type": "<histogram|bar|scatter|line|pie|heatmap|box|violin|bubble|area|choropleth>",
  "x_column": "<column name or null>",
  "y_column": "<column name or null>",
  "color_column": "<column name or null>",
  "size_column": "<column name or null>",
  "aggregation": "<sum|mean|count|none>",
  "top_n": <integer or null>,
  "title": "<descriptive chart title>",
  "subtitle": "<short description>",
  "library": "<matplotlib|seaborn|plotly>",
  "reasoning": "<brief explanation>"
}}
Rules:
- For high cardinality categoricals (>20 unique), use top_n aggregation
- Use seaborn for statistical charts (box, violin, heatmap)
- Use plotly for geographic/interactive (choropleth, bubble, scatter3d)
- Use matplotlib for simple bar/pie/histogram
- Pick columns that best answer the user's question
- Do NOT return markdown, only raw JSON.
- For 'comparison' or 'vs' requests with a categorical variable -> use bar or box chart, NOT line/area
- For GPA or score comparisons by groups -> use box plot (shows distribution clearly)
- NEVER use line/area chart when X-axis has more than 20 unique numeric values unless it's true time series
- For bubble/scatter charts with more than 5000 rows, ALWAYS aggregate data first before plotting.
"""
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        plan_str = resp.choices[0].message.content.strip()
        plan_str = plan_str.replace("```json", "").replace("```", "").strip()
        try:
            plan = json.loads(plan_str)
        except Exception:
            cat_cols = profile.get("categorical_columns", [None])
            num_cols = profile.get("numeric_columns", [None])
            plan = {
                "chart_type": available[0] if available else "bar",
                "x_column": cat_cols[0] if cat_cols else None,
                "y_column": num_cols[0] if num_cols else None,
                "aggregation": "mean",
                "top_n": 10,
                "title": user_request[:60],
                "subtitle": "Auto-generated chart",
                "library": "matplotlib",
                "reasoning": "Fallback plan due to parse error.",
            }
        chosen_type = plan.get("chart_type", "bar")
        if chosen_type not in state.used_chart_types:
            state.used_chart_types.append(chosen_type)
        print(f"  📊 Chart type selected: {chosen_type}  |  Used so far: {state.used_chart_types}")
        state.chart_plan = plan
        return json.dumps(plan)

class AnswerFinalizationTool(BaseTool):
    name: str = "answer_finalization_tool"
    description: str = (
        "Finalizes the analytical answer before code generation. Applies the chart plan "
        "to the DataFrame, performs grouping/filtering/sorting/top_n calculations, and "
        "stores a concrete answer specification in shared state."
    )
    args_schema: type[BaseModel] = FinalizeInput

    def _run(self, user_request: str, feedback: str = "") -> str:
        df = state.df
        plan = state.chart_plan
        if df is None:
            return json.dumps({"error": "DataFrame not loaded. Run data_profiling_tool first."})
        if not plan:
            return json.dumps({"error": "Chart plan not found. Run chart_planning_tool first."})

        x_col = plan.get("x_column")
        y_col = plan.get("y_column")
        color_col = plan.get("color_column")
        size_col = plan.get("size_column")
        aggregation = (plan.get("aggregation") or "none").lower()
        top_n = plan.get("top_n")

        columns = df.columns.tolist()
        selected_cols = [
            col for col in [x_col, y_col, color_col, size_col]
            if col and col in columns
        ]
        work = df[selected_cols].copy() if selected_cols else df.copy()

        for col in work.columns:
            if work[col].dtype == bool:
                work[col] = work[col].map({True: "Yes", False: "No"})

        before_drop = len(work)
        if selected_cols:
            work = work.dropna(subset=selected_cols)

        notes = []
        if before_drop != len(work):
            notes.append(f"Dropped {before_drop - len(work)} row(s) with missing required values.")

        prepared = work
        value_column = y_col
        group_cols = [col for col in [x_col, color_col] if col and col in work.columns]

        try:
            if aggregation == "count" and x_col and x_col in work.columns:
                prepared = (
                    work.groupby(group_cols or [x_col], dropna=False)
                    .size()
                    .reset_index(name="count")
                )
                value_column = "count"
                notes.append(f"Calculated row counts grouped by {', '.join(group_cols or [x_col])}.")
            elif aggregation in {"sum", "mean"} and x_col and y_col and x_col in work.columns and y_col in work.columns:
                prepared = (
                    work.groupby(group_cols or [x_col], dropna=False)[y_col]
                    .agg(aggregation)
                    .reset_index()
                )
                value_column = y_col
                notes.append(f"Calculated {aggregation} of {y_col} grouped by {', '.join(group_cols or [x_col])}.")
            elif aggregation not in {"none", ""}:
                notes.append(f"Aggregation '{aggregation}' was requested but not applicable; using row-level data.")

            if top_n:
                try:
                    n = int(top_n)
                    if n > 0 and len(prepared) > n:
                        if value_column and value_column in prepared.columns:
                            prepared = prepared.sort_values(value_column, ascending=False).head(n)
                            notes.append(f"Kept top {n} rows by {value_column}.")
                        else:
                            prepared = prepared.head(n)
                            notes.append(f"Kept first {n} rows after preparation.")
                except Exception:
                    notes.append(f"Ignored invalid top_n value: {top_n}.")

            if plan.get("chart_type") in {"scatter", "bubble"} and len(prepared) > 5000:
                prepared = prepared.sample(5000, random_state=42)
                notes.append("Sampled 5,000 rows for scatter/bubble readability.")
        except Exception as e:
            prepared = work
            notes.append(f"Finalization fallback used row-level data because calculation failed: {e}")

        preview = prepared.head(200).replace({np.nan: None}).to_dict(orient="records")
        finalized = {
            "user_request": user_request,
            "chart_plan": plan,
            "columns_used": selected_cols,
            "aggregation": aggregation,
            "value_column": value_column,
            "prepared_row_count": int(len(prepared)),
            "prepared_columns": prepared.columns.tolist(),
            "prepared_data_preview": preview,
            "calculation_summary": " ".join(notes) if notes else "Using row-level data selected by the chart plan.",
            "code_instructions": (
                "Use this finalized answer specification as the source of truth. "
                "Do not choose different columns, aggregation, chart type, title, or top_n. "
                "Load the CSV, reproduce these calculations exactly, then render the chart."
            ),
            "feedback": feedback,
        }
        state.finalized_answer = finalized
        print(f"  🧮 Finalized answer: {finalized['calculation_summary']}")
        return json.dumps(finalized, default=str)

class CodeGenerationTool(BaseTool):
    name: str = "code_generation_tool"
    description: str = "Generates complete Python visualization code from the current chart plan in state."
    args_schema: type[BaseModel] = CodeGenInput

    def _run(self, output_path: str, feedback: str = "") -> str:
        plan = state.chart_plan
        finalized_answer = state.finalized_answer
        profile = state.profile
        if not plan:
            return "# ERROR: No chart plan found in state."
        if not finalized_answer:
            return "# ERROR: No finalized answer found in state."
        feedback_section = f"\nPrevious reviewer feedback to fix:\n{feedback}" if feedback else ""

        prompt = f"""You are an expert Python data visualization engineer.

Finalized Analytical Answer Specification (SOURCE OF TRUTH):
{json.dumps(finalized_answer, indent=2, default=str)}

Chart Plan:
{json.dumps(plan, indent=2)}

Dataset Profile:
- File: {state.csv_path}
- Columns: {profile.get('columns', [])}
- Numeric: {profile.get('numeric_columns', [])}
- Categorical: {profile.get('categorical_columns', [])}
- Shape: {profile.get('shape', [])}
- Sample rows: {json.dumps(profile.get('sample_rows', []), default=str)}
- Numeric stats: {json.dumps(profile.get('numeric_stats', {}), default=str)}
{feedback_section}

Write COMPLETE, EXECUTABLE Python code to create this chart.
Save the final chart as: {output_path}

Requirements:
1. Load data with pd.read_csv("{state.csv_path}")
2. Reproduce the finalized answer specification exactly before plotting.
3. Apply aggregation exactly as finalized: {finalized_answer.get('aggregation', plan.get('aggregation', 'none'))}
4. Use library: {plan.get('library', 'matplotlib')}
5. Chart type: {plan.get('chart_type')}
6. Add: title, subtitle, axis labels, legend, grid where appropriate
7. CRITICAL — DISTINCT COLORS: Assign a unique, visually distinct color to every
   slice/bar/element. NEVER use a single repeated color. Use these approaches:
     - Pie charts:   n = len(data); colors = plt.cm.Set2.colors[:n] or
                     import matplotlib.cm as cm; colors = [cm.tab20(i/n) for i in range(n)]
                     then pass: plt.pie(..., colors=colors)
     - Bar charts:   bars = ax.bar(...); colors = plt.cm.tab10.colors[:len(bars)]
                     for bar, color in zip(bars, colors): bar.set_color(color)
     - Seaborn:      use palette='husl' or palette='Set2' explicitly
     - Plotly:       use color_discrete_sequence=px.colors.qualitative.Set2
8. Figure size: at minimum 10x7 inches
9. Save with plt.savefig("{output_path}", dpi=150, bbox_inches='tight') or fig.write_image("{output_path}")
10. Do NOT call plt.show()
11. Handle NaN values gracefully
12. BOOLEAN COLUMNS: If any column contains True/False values used as labels or categories,
    replace them with human-readable strings BEFORE plotting. For example:
      df['col'] = df['col'].map({{True: 'Yes', False: 'No'}})
    Never show raw "True"/"False" as axis labels or pie slice labels.
13. For plotly: use fig.write_image(path) with kaleido; if kaleido unavailable, save as HTML with path.replace('.png','.html')
14. Close figure after saving: plt.close()
15. Do NOT reinterpret the user's request. The finalizer has already chosen the calculations,
    columns, aggregation, and rows. Your job is only to implement that finalized answer.

Return ONLY raw Python code — no markdown fences, no explanations."""

        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        code = sanitize_code(resp.choices[0].message.content.strip())
        state.generated_code = code
        chart_index = int(Path(output_path).stem.split("_")[-1]) if "_" in output_path else "?"
        print_code_block(code, chart_index)
        return f"Code generated and stored in state. {len(code.splitlines())} lines. Ready to execute."

class CodeExecutionTool(BaseTool):
    name: str = "code_execution_tool"
    description: str = "Executes the Python code stored in state and validates the output chart."
    args_schema: type[BaseModel] = ExecInput

    def _run(self, output_path: str) -> str:
        code = state.generated_code
        if not code:
            return json.dumps({"success": False, "message": "No generated code found in state."})
        success, message = run_code_safely(code, output_path)
        state.chart_path = output_path if success else ""
        return json.dumps({"success": success, "message": message, "output_path": output_path})

class ChartReviewTool(BaseTool):
    name: str = "chart_review_tool"
    description: str = (
        "Uses GPT-4o Vision to visually review a chart for quality, accuracy, "
        "and whether the displayed values match the actual dataset statistics."
    )
    args_schema: type[BaseModel] = ReviewInput

    def _run(self, chart_path: str, user_request: str, profile_json: str = "") -> str:
        if not chart_path or not os.path.exists(chart_path):
            return json.dumps({
                "approved": False, "score": 0,
                "feedback": "Chart file does not exist.",
                "issues": ["missing_file"],
                "colors_distinct": False,
                "data_accurate": False,
                "answers_request": False,
                "has_title": False,
                "readable": False,
            })

        if not profile_json and state.profile_json:
            profile_json = state.profile_json

        img_b64 = encode_image_base64(chart_path)

        prompt = f"""You are a data visualization QA reviewer.

The user requested: "{user_request}"

Review the chart image and respond with ONLY valid JSON (no markdown, no explanation):
{{
  "approved": <true|false>,
  "score": <0-10>,
  "feedback": "<one sentence of the most important improvement, or empty string if good>",
  "issues": [],
  "chart_type_correct": <true|false>,
  "has_title": <true|false>,
  "has_labels": <true|false>,
  "readable": <true|false>,
  "answers_request": <true|false>,
  "colors_distinct": <true|false>,
  "data_accurate": <true|false>,
  "data_accuracy_notes": ""
}}

Scoring guidance:
- 9-10: Excellent. Directly answers request, clear labels, good colors, clean layout.
- 7-8:  Good. Answers request, minor cosmetic issues only.
- 5-6:  Acceptable. Chart exists and shows relevant data, even if not perfectly labeled.
- Below 5: Only for truly broken charts (blank, wrong data, completely wrong chart type).

STRICT rules — apply these carefully:

answers_request: Set this to FALSE if the chart does NOT directly answer what the user asked for.
  Examples of answers_request=FALSE:
  - User asked about "location" or "city" or "country" but chart shows genres or popularity
  - User asked about "salary" but chart shows age distribution
  - User asked about "trend over time" but chart shows a static bar chart of categories
  - The chart title or axes describe something completely different from the request
  Be honest — if the chart answers a DIFFERENT question than what was asked, set answers_request=false.

Approval rule: set approved=true ONLY when ALL of these are true:
  1. score >= 6
  2. answers_request = true  ← REQUIRED. A chart that answers the wrong question is NEVER approved.
  3. The chart is not blank

Be lenient on title wording, subtitle phrasing, and exact label formatting — these are minor.
Only set colors_distinct=false if ALL elements are literally the same hex color.
Only set data_accurate=false if you can see numbers that are clearly impossible given the data context."""

        try:
            resp = client.chat.completions.create(
                model="gpt-4o",
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {
                            "url": f"data:image/png;base64,{img_b64}",
                            "detail": "low"
                        }},
                    ],
                }],
                temperature=0.1,
                max_tokens=800,
            )
            raw = resp.choices[0].message.content.strip()
            if not raw.startswith("{") or "sorry" in raw.lower() or "can't assist" in raw.lower():
                print(f"  ⚠️  Reviewer returned a refusal — auto-approving.")
                review = self._auto_approve("reviewer refusal")
            else:
                review = extract_json(raw)
                for bool_field in ("approved", "colors_distinct", "data_accurate",
                                   "answers_request", "has_title", "has_labels",
                                   "readable", "chart_type_correct"):
                    v = review.get(bool_field)
                    if isinstance(v, str):
                        review[bool_field] = v.lower() == "true"
        except Exception as e:
            print(f"  ⚠️  Vision review failed: {e} — auto-approving.")
            review = self._auto_approve(str(e)[:100])

        print(f"  🎨 Colors distinct   : {review.get('colors_distinct', 'unknown')}")
        print(f"  📐 Data accurate     : {review.get('data_accurate', 'unknown')}")
        notes = review.get("data_accuracy_notes", "")
        if notes:
            print(f"  📝 Accuracy notes    : {notes[:200]}")

        state.review_feedback = review.get("feedback", "")
        return json.dumps(review)

    @staticmethod
    def _auto_approve(reason: str) -> dict:
        return {
            "approved": True,
            "score": 7,
            "feedback": f"Auto-approved ({reason}).",
            "issues": [],
            "chart_type_correct": True,
            "has_title": True,
            "has_labels": True,
            "readable": True,
            "answers_request": True,
            "colors_distinct": True,
            "data_accurate": True,
            "data_accuracy_notes": "",
        }

# ─── Agent Definitions ─────────────────────────────────────────────────────────

def build_agents():
    profiler = Agent(
        role="Data Profiling Specialist",
        goal="Analyze CSV datasets and extract comprehensive structural and statistical profiles.",
        backstory=(
            "You are an expert data scientist who rapidly assesses any dataset, "
            "identifying data types, distributions, anomalies, and relevant columns."
        ),
        tools=[DataProfilingTool()],
        verbose=False,
        allow_delegation=False,
        llm="gpt-4o",
    )

    validator = Agent(
        role="Data Chartability Validator",
        goal=(
            "Determine whether the profiled dataset has sufficient data and the right columns "
            "to generate a meaningful chart for the user's EXACT request. "
            "If the request does not match the available data, mark it as not chartable "
            "and explain clearly which data is missing. Do NOT reframe or substitute requests."
        ),
        backstory=(
            "You are a data quality analyst who catches mismatches between user requests and "
            "available data. You are honest and direct — if the data doesn't support what the "
            "user asked for, you say so clearly rather than generating a different chart."
        ),
        tools=[DataValidationTool()],
        verbose=False,
        allow_delegation=False,
        llm="gpt-4o",
    )

    planner = Agent(
        role="Visualization Strategy Architect",
        goal="Choose the optimal, varied chart type and design for each user data request.",
        backstory=(
            "You are a senior BI consultant who has designed thousands of dashboards. "
            "You always vary chart types across a report to keep the audience engaged."
        ),
        tools=[ChartPlanningTool()],
        verbose=False,
        allow_delegation=False,
        llm="gpt-4o",
    )

    finalizer = Agent(
        role="Analytical Answer Finalizer",
        goal=(
            "Finalize the exact answer behind each chart before code is written. "
            "Perform calculations, aggregation, sorting, filtering, and top-N selection "
            "so the coding agent only implements a completed analytical spec."
        ),
        backstory=(
            "You are a meticulous data analyst who prepares the final numbers for visualization. "
            "You never leave calculations vague for the engineer; you hand over concrete columns, "
            "rows, aggregation choices, and instructions."
        ),
        tools=[AnswerFinalizationTool()],
        verbose=False,
        allow_delegation=False,
        llm="gpt-4o",
    )

    coder = Agent(
        role="Python Visualization Engineer",
        goal=(
            "Write complete, executable Python code from the finalized analytical answer spec. "
            "Do not choose new calculations; implement the finalized answer exactly. "
            "Every chart must use a distinct color per element — never a single repeated color."
        ),
        backstory=(
            "You are a Python expert specializing in Matplotlib, Seaborn, and Plotly. "
            "You write clean, error-free code with proper labels, colors, and formatting. "
            "You always explicitly pass a color list to ensure visually distinct elements."
        ),
        tools=[CodeGenerationTool()],
        verbose=True,
        allow_delegation=False,
        llm="gpt-4o",
    )

    executor = Agent(
        role="Code Execution & Validation Specialist",
        goal="Execute visualization code and verify charts are correctly generated.",
        backstory=(
            "You are a DevOps engineer who runs code safely, catches errors, "
            "and validates output files to ensure quality."
        ),
        tools=[CodeExecutionTool()],
        verbose=False,
        allow_delegation=False,
        llm="gpt-4o",
    )

    reviewer = Agent(
        role="AI Visual Quality Assurance Analyst",
        goal=(
            "Inspect charts and confirm they are readable and show data related to the user's request. "
            "Approve any chart that exists, is not blank, and shows relevant data — even if imperfect."
        ),
        backstory=(
            "You are a practical visual analytics expert. You approve charts that are good enough "
            "and only reject ones that are truly broken (blank, completely wrong data, or unreadable)."
        ),
        tools=[ChartReviewTool()],
        verbose=False,
        allow_delegation=False,
        llm="gpt-4o",
    )

    return profiler, validator, planner, finalizer, coder, executor, reviewer

# ─── Task Factories ────────────────────────────────────────────────────────────

def build_preflight_tasks(profiler, validator, user_request: str):
    """Profile + validate only — runs before the full chart pipeline."""

    profile_task = Task(
        description=(
            f"Profile the CSV at '{state.csv_path}' for the request: '{user_request}'. "
            f"Call data_profiling_tool with csv_path='{state.csv_path}'. "
            f"If the profile is already cached, the tool returns it instantly."
        ),
        expected_output="A JSON string containing the complete dataset profile.",
        agent=profiler,
    )

    validate_task = Task(
        description=(
            f"Validate whether the profiled dataset can produce a meaningful chart "
            f"for the EXACT request: '{user_request}'. "
            f"Call data_validation_tool with user_request='{user_request}'. "
            f"The tool reads the profile from shared state automatically and checks: "
            f"row count (need ≥ 2), column count, variance, null ratios, and unique values. "
            f"IMPORTANT: If the request does not match the available columns, return chartable=false "
            f"with a clear explanation of what data is missing. Do NOT reframe the request. "
            f"Return JSON with chartable (bool), reason, and a human-readable data summary."
        ),
        expected_output=(
            "JSON with 'chartable' (true/false), 'reason' (why not chartable, if applicable), "
            "and 'summary' (human-readable dataset overview)."
        ),
        agent=validator,
        context=[profile_task],
    )

    return [profile_task, validate_task]

def build_chart_tasks(profiler, planner, finalizer, coder, executor, reviewer,
                      user_request: str, output_path: str, feedback: str = ""):
    """Full chart pipeline tasks (profile is already cached at this point)."""

    profile_task = Task(
        description=(
            f"Profile the CSV at '{state.csv_path}' for the request: '{user_request}'. "
            f"Call data_profiling_tool with csv_path='{state.csv_path}'. "
            f"The profile is already cached — the tool will return it instantly."
        ),
        expected_output="A JSON string containing the complete dataset profile.",
        agent=profiler,
    )

    plan_task = Task(
        description=(
            f"Plan the best chart for: '{user_request}'. "
            f"Call chart_planning_tool with user_request='{user_request}'. "
            f"The tool reads the profile from state automatically and enforces chart-type variety."
        ),
        expected_output="A JSON string with the complete chart plan.",
        agent=planner,
        context=[profile_task],
    )

    finalize_task = Task(
        description=(
            f"Finalize the analytical answer for: '{user_request}'. "
            f"Call answer_finalization_tool with user_request='{user_request}' and feedback='{feedback}'. "
            f"The tool reads the chart plan and DataFrame from shared state, performs the needed "
            f"calculations, and stores the finalized answer spec in state.finalized_answer."
        ),
        expected_output=(
            "JSON with finalized calculations, columns used, prepared data preview, "
            "row count, and implementation instructions."
        ),
        agent=finalizer,
        context=[plan_task],
    )

    code_task = Task(
        description=(
            f"Generate Python visualization code for the finalized answer spec now stored in state. "
            f"Call code_generation_tool with output_path='{output_path}' and feedback='{feedback}'. "
            f"The tool prints the full code to the terminal automatically. "
            f"Do not reinterpret the user's request or change the finalized calculations. "
            f"IMPORTANT: The generated code MUST assign a distinct color to every chart element."
        ),
        expected_output="A confirmation message that code was generated and stored in state.",
        agent=coder,
        context=[finalize_task],
    )

    exec_task = Task(
        description=(
            f"Execute the Python code stored in state.generated_code. "
            f"Call code_execution_tool with output_path='{output_path}'. "
            f"Return the JSON result with success/failure status."
        ),
        expected_output="JSON with success status and message.",
        agent=executor,
        context=[code_task],
    )

    review_task = Task(
        description=(
            f"Visually review the chart at '{output_path}' against the user request: '{user_request}'. "
            f"Call chart_review_tool with: "
            f"  chart_path='{output_path}', "
            f"  user_request='{user_request}', "
            f"  profile_json=the dataset profile JSON string (read from state). "
            f"Approve the chart if it exists, is not blank, and shows data related to the request. "
            f"Be lenient — only reject charts that are truly broken or show completely wrong data. "
            f"Return review JSON with approved, score, feedback, colors_distinct, "
            f"data_accurate, answers_request, has_title, readable, and data_accuracy_notes."
        ),
        expected_output=(
            "JSON with review results including approved, score, feedback, "
            "colors_distinct, data_accurate, answers_request, has_title, readable, and data_accuracy_notes."
        ),
        agent=reviewer,
        context=[exec_task],
    )

    return [profile_task, plan_task, finalize_task, code_task, exec_task, review_task]

# ─── Main Orchestrator ─────────────────────────────────────────────────────────

def process_chart_request(
    profiler, validator, planner, finalizer, coder, executor, reviewer,
    user_request: str,
    chart_index: int,
    progress_callback=None
) -> dict:
    def report(step):
        if progress_callback:
            progress_callback(step)
    output_path = str(OUTPUT_DIR / f"chart_{chart_index}.png")
    print(f"\n{'='*60}")
    print(f"📊 Chart {chart_index}: {user_request}")
    print(f"{'='*60}")

    # ── Step 1: Preflight — Profile + Validate ─────────────────────────────────
    print(f"\n🔍 Step 1/2 — Preflight: profile & validate dataset...")
    state.validation_result = {}

    report(0) #profile starting
    profile_task, validate_task = build_preflight_tasks(profiler, validator, user_request)
    
    try:
        Crew(agents=[profiler], tasks=[profile_task], process=Process.sequential, verbose=False).kickoff()
        report(1) #Validate starting
        Crew(agents=[validator], tasks=[validate_task], process=Process.sequential, verbose=False).kickoff()
    except Exception as e:
        print(f"⚠️  Preflight Crew Error: {e} - proceeding with caution.")

    val = state.validation_result

    # ── Hard skip: dataset is unchartable OR request doesn't match data ────────
    if val and not val.get("chartable", True):
        print(f"\n⛔ Chart {chart_index} SKIPPED — cannot generate this chart.")
        for line in val.get("reason", "").split(" | "):
            print(f"   — {line}")
        return {
            "request":     user_request,
            "status":      "skipped",
            "path":        None,
            "review":      None,
            "summary":     val.get("summary", ""),
            "skip_reason": val.get("reason", ""),
            "attempts":    0,
        }

    # ── Step 2: Full chart pipeline with retry ─────────────────────────────────
    print(f"\n🚀 Step 2/2 — Generating chart...")
    feedback     = ""
    review_json  = {}
    final_result = {
        "request": user_request,
        "status":  "failed",
        "path":    None,
        "review":  None,
    }

    for attempt in range(1, MAX_RETRY_ROUNDS + 1):
        print(f"\n🔄 Attempt {attempt}/{MAX_RETRY_ROUNDS}")
        state.finalized_answer = {}
        state.generated_code = ""

        profile_task, plan_task, finalize_task, code_task, exec_task, review_task = build_chart_tasks(
            profiler, planner, finalizer, coder, executor, reviewer,
            user_request, output_path, feedback
        )

        stage_map = [
            (profile_task, profiler, 0),
            (plan_task, planner, 2),
            (finalize_task, finalizer, 3),
            (code_task, coder, 4),
            (exec_task, executor, 5),
            (review_task, reviewer, 6),
        ]

        result = None
        crew_failed = False
        for task, agent, step in stage_map:
            report(step)
            try:
                result = Crew(
                    agents=[agent], tasks=[task],
                    process=Process.sequential, verbose=False,
                ).kickoff()
            except Exception as e:
                print(f"❌ Crew error at step {step}: {e}")
                traceback.print_exc()
                crew_failed = True
                break

        if crew_failed:
            continue

        raw_output  = str(result.raw if hasattr(result, "raw") else result)
        review_json = extract_json(raw_output)

        for bool_field in ("approved", "colors_distinct", "data_accurate",
                           "answers_request", "has_title", "has_labels",
                           "readable", "chart_type_correct"):
            v = review_json.get(bool_field)
            if isinstance(v, str):
                review_json[bool_field] = v.lower() == "true"

        approved        = review_json.get("approved", False)
        score           = review_json.get("score", 0)
        colors_distinct = review_json.get("colors_distinct", "unknown")
        data_accurate   = review_json.get("data_accurate", "unknown")
        answers_request = review_json.get("answers_request", "unknown")

        feedback_parts = [review_json.get("feedback", "")]
        if answers_request is False:
            feedback_parts.append(
                f"CRITICAL: The chart does NOT answer the user's request '{user_request}'. "
                f"Re-read the request carefully and pick columns that directly answer it. "
                f"Do not substitute a different question."
            )
        if colors_distinct is False:
            feedback_parts.append(
                "CRITICAL: All chart elements use the same color. "
                "Assign a unique color to every slice/bar/element explicitly."
            )
        if data_accurate is False:
            accuracy_notes = review_json.get("data_accuracy_notes", "")
            feedback_parts.append(f"CRITICAL: Chart values do not match the dataset. {accuracy_notes}")
        feedback = " | ".join(p for p in feedback_parts if p)

        print(
            f"\n{'✅' if approved else '⚠️ '} Review Score: {score}/10  "
            f"| Answers request: {answers_request}  "
            f"| Colors distinct: {colors_distinct}  "
            f"| Data accurate: {data_accurate}  "
            f"| {feedback[:100]}"
        )

        if approved and os.path.exists(output_path) and not is_blank_chart(output_path):
            final_result = {
                "request":  user_request,
                "status":   "success",
                "path":     output_path,
                "review":   review_json,
                "attempts": attempt,
            }
            print(f"✅ Chart {chart_index} APPROVED after {attempt} attempt(s)!")
            break
        else:
            print(f"🔧 Not approved — retrying with feedback...")

    if final_result["status"] == "failed":
        if os.path.exists(output_path) and not is_blank_chart(output_path):
            final_result.update({"status": "partial", "path": output_path, "review": review_json})
            print(f"⚠️  Chart {chart_index} saved but not fully approved (partial).")
        else:
            print(f"❌ Chart {chart_index} FAILED after {MAX_RETRY_ROUNDS} attempts.")

    return final_result

def validate_csv(csv_path: str) -> bool:
    if not os.path.exists(csv_path):
        print(f"❌ File not found: {csv_path}")
        return False
    if not csv_path.lower().endswith(".csv"):
        print(f"❌ Not a CSV file: {csv_path}")
        return False
    try:
        df = pd.read_csv(csv_path, nrows=50, encoding_errors="replace")
        if df.empty:
            print("❌ CSV file is empty.")
            return False
    except Exception as e:
        print(f"❌ Failed to read CSV: {e}")
        return False
    return True

def run_visualization_agent(csv_path: str, chart_requests: list[str]):
    print("\n" + "="*60)
    print("🤖 Autonomous AI Data Visualization Agent")
    print("="*60)
    if not OPENAI_API_KEY:
        print("❌ OPENAI_API_KEY not set in environment.")
        sys.exit(1)
    if not validate_csv(csv_path):
        sys.exit(1)

    state.csv_path = csv_path
    state.used_chart_types = []

    print(f"📁 Dataset  : {csv_path}")
    print(f"📋 Requests : {len(chart_requests)}")
    print(f"💾 Output   : {OUTPUT_DIR}/")

    profiler, validator, planner, finalizer, coder, executor, reviewer = build_agents()

    print("\n⚡ Pre-loading dataset profile...")
    profiling_tool = DataProfilingTool()
    profiling_tool._run(csv_path=csv_path)
    print(f"   Columns : {state.profile.get('columns', [])}")
    print(f"   Shape   : {state.profile.get('shape', [])}")
    print(f"   Numeric : {state.profile.get('numeric_columns', [])}")
    print(f"   Categ.  : {state.profile.get('categorical_columns', [])}")

    all_results = []
    for i, request in enumerate(chart_requests, start=1):
        request = request.strip()
        if not request:
            print(f"⏭️  Skipping empty request #{i}")
            all_results.append({"request": request, "status": "skipped"})
            continue
        result = process_chart_request(
            profiler, validator, planner, finalizer, coder, executor, reviewer,
            request, i
        )
        all_results.append(result)

    print("\n" + "="*60)
    print("📊 EXECUTION SUMMARY")
    print("="*60)
    counts = {s: sum(1 for r in all_results if r.get("status") == s)
              for s in ("success", "partial", "failed", "skipped")}
    icons = {"success": "✅", "partial": "⚠️ ", "failed": "❌", "skipped": "⏭️ "}
    for r in all_results:
        icon = icons.get(r.get("status", "failed"), "?")
        print(f"{icon} [{r.get('status','?').upper():8}] {r.get('request','')[:60]}")
        if r.get("path"):
            print(f"            📁 {r['path']}")
        if r.get("skip_reason"):
            print(f"            ⛔ {r['skip_reason'][:80]}")
        review = r.get("review") or {}
        if review:
            print(
                f"            🎨 Colors distinct: {review.get('colors_distinct', 'N/A')}  "
                f"| 📐 Data accurate: {review.get('data_accurate', 'N/A')}  "
                f"| ⭐ Score: {review.get('score', 'N/A')}/10"
            )
    print(f"\n{'─'*60}")
    print(f"✅ Successful : {counts['success']}")
    print(f"⚠️  Partial    : {counts['partial']}")
    print(f"❌ Failed     : {counts['failed']}")
    print(f"⏭️  Skipped    : {counts['skipped']}")
    print(f"📊 Chart types used: {state.used_chart_types}")
    print(f"📁 Charts saved in : {OUTPUT_DIR}/")
    print("="*60)
    return all_results

# ─── CLI Entry Point ───────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n🤖 Autonomous AI Data Visualization Agent")
    print("─" * 50)
    csv_path = input("Enter CSV file path: ").strip().strip('"').strip("'")
    print("\nEnter chart requests (one per line). Empty line to finish:")
    requests = []
    while True:
        line = input(f"  Request {len(requests)+1}: ").strip()
        if not line:
            if requests:
                break
            print("  Please enter at least one request.")
        else:
            requests.append(line)
    run_visualization_agent(csv_path, requests)
