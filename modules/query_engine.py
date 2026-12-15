"""Rule-based English -> pandas. No eval/exec. Unknown words cause a clarification, never a guess."""
import re
import pandas as pd
from .data_loader import numeric_columns, measure_columns

AGGS = {"mean": r"average|avg|mean", "sum": r"total|sum", "median": r"median",
        "count": r"count|how many|number of", "std": r"standard deviation"}
HIGH, LOW = r"highest|maximum|max|most|best|largest|top", r"lowest|minimum|min|least|worst|smallest|bottom"
OPS = {">=": r">=|at least|minimum of", "<=": r"<=|at most|maximum of", ">": r">|above|over|greater than|more than|higher than",
       "<": r"<|below|under|less than|lower than|fewer than", "==": r"=|equals|equal to|exactly"}
ENTITY = "student employee record row entry people person item order product customer"
WORDS = set("""a an the is are was were be of in on for to and with who whose which what show me list all find get give display
calculate compute compare comparison between across by per each every based wise sort sorted order ordered arrange ascending
descending relationship correlation correlate relation vs versus where having has have had do does there their them those
value values data dataset please can you tell i want only from than not except excluding how many much number count average
avg mean total sum median standard deviation highest maximum max most best largest top lowest minimum min least worst
smallest bottom first scored got""".split()) | set(ENTITY.split()) | {w + "s" for w in ENTITY.split()} | {"people", "entries"}

class Unclear(Exception):
    pass

def clean(s):
    return re.sub(r"\s+", " ", str(s).lower().replace("_", " ")).strip()

def aliases(df):
    out, parts = {}, {}
    for c in df.columns:
        n = clean(c)
        for a in {n, n + "s", n.rstrip("s"), n[:-1] + "ies" if n.endswith("y") else n}:
            out[a] = c
        for p in n.split():
            parts.setdefault(p, set()).add(c)
    for p, cols in parts.items():  # "revenue" -> Total_Revenue, only if unambiguous
        if len(cols) == 1 and len(p) > 2 and p not in WORDS:
            out.setdefault(p, next(iter(cols)))
            out.setdefault(p + "s", next(iter(cols)))
    return out

def answer(df, question):
    try:
        return _run(df.copy(), question)
    except Unclear as e:
        return {"ok": False, "answer": str(e)}

def _run(df, question):
    q = " " + clean(question).replace("?", " ").replace("%", " ") + " "
    q = re.sub(r"(?<=\d),(?=\d{3})", "", q)
    q = re.sub(r"(?<=\d) years?\b", "", q)
    steps, notes = [], []
    names = aliases(df)
    if re.search(r"\b(marks?|scores?)\b", q) and not re.search(r"\b(marks?|scores?)\b", " ".join(names)):
        subjects = [c for c in measure_columns(df) if not re.search("attendance|semester|age|year", c, re.I)]
        if not subjects:
            raise Unclear("I couldn't find a marks column. Please name the column.")
        df["Average_Marks"] = df[subjects].mean(axis=1).round(2)
        names.update({"average marks": "Average_Marks", "marks": "Average_Marks", "mark": "Average_Marks",
                      "scores": "Average_Marks", "score": "Average_Marks"})
        steps.append(f"'Marks' = row average of {', '.join(subjects)} (blank marks ignored).")
    cols = list(df.columns)
    mentioned = []

    # 1. Category values (read before column names)
    include, exclude = {}, {}
    values = {}
    for c in df.columns:
        if not pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_datetime64_any_dtype(df[c]) and df[c].nunique() <= 100:
            for v in df[c].dropna().unique():
                if clean(v) not in names and clean(v) not in WORDS:
                    values.setdefault(clean(v), []).append((c, v))
    for text in sorted(values, key=len, reverse=True):
        pattern = rf"(?<!\w)((?:not|except|excluding) (?:in |from )?)?{re.escape(text)}(?!\w)"
        for m in list(re.finditer(pattern, q)):
            if len(values[text]) > 1:
                raise Unclear(f"'{text}' appears in several columns, so I can't tell which you mean.")
            c, v = values[text][0]
            (exclude if m.group(1) else include).setdefault(c, []).append(v)
        q = re.sub(pattern, " ", q)

    # 2. Column names become markers like §2
    for a in sorted(names, key=len, reverse=True):
        q = re.sub(rf"(?<![\w§]){re.escape(a)}(?!\w)", f" §{cols.index(names[a])} ", q)
    q = re.sub(r"\s+", " ", q)

    # 3. Numeric conditions
    conditions = []
    def between(m):
        conditions.extend([(cols[int(m[1])], ">=", float(m[2])), (cols[int(m[1])], "<=", float(m[3]))])
        return f" §{m[1]} "
    q = re.sub(r"§(\d+) (?:is |are )?between (-?\d+\.?\d*) and (-?\d+\.?\d*)", between, q)
    op_any = "|".join(OPS.values())
    def compare(m):
        op = next(k for k, p in OPS.items() if re.fullmatch(p, m[2]))
        conditions.append((cols[int(m[1])], op, float(m[3])))
        return f" §{m[1]} "
    q = re.sub(rf"§(\d+) (?:is |are |of )?({op_any}) ?(-?\d+\.?\d*)", compare, q)

    # 4. Refuse anything not understood
    top = re.search(r"\b(top|bottom|first) (\d+)\b", q)
    rest = re.sub(r"\b(top|bottom|first) \d+\b|§\d+", " ", q)
    unknown = [w for w in re.findall(r"[^\s.,;:'\"()]+", rest) if w not in WORDS]
    if unknown:
        raise Unclear(f"I didn't understand: {', '.join(unknown)}. Try naming columns ({', '.join(df.columns)}) "
                      "and use words like average, total, count, top 10, above, below, by.")
    if re.search(r"\bnot\b", q):
        raise Unclear("I can only use 'not' directly before a category, e.g. 'not CSE'.")

    mentioned = list(dict.fromkeys(cols[int(i)] for i in re.findall(r"§(\d+)", q)))
    used = set(include) | set(exclude) | {c for c, _, _ in conditions}

    # 5. Filter
    for c, v in include.items():
        df = df[df[c].isin(v)]; steps.append(f"Keep {c} = {' or '.join(map(str, v))}.")
    for c, v in exclude.items():
        df = df[~df[c].isin(v)]; steps.append(f"Remove {c} = {', '.join(map(str, v))}.")
    for c, op, n in conditions:
        if c not in numeric_columns(df):
            raise Unclear(f"{c} is not a number column, so it can't be compared with {n:g}.")
        s = df[c]
        df = df[{">": s > n, "<": s < n, ">=": s >= n, "<=": s <= n, "==": s == n}[op]]
        steps.append(f"Keep rows where {c} {op} {n:g} (blank values excluded).")
    if df.empty:
        return result("No records match those conditions.", df, df, steps)

    nums = [c for c in mentioned if c in measure_columns(df)]
    if re.search(r"relationship|correlat|\brelation\b", q):
        if len(nums) != 2:
            raise Unclear("Name two number columns, e.g. 'relationship between Age and Salary'.")
        pair = df[nums].dropna()
        r = pair[nums[0]].corr(pair[nums[1]])
        if pd.isna(r):
            raise Unclear("There isn't enough varying data to measure that relationship.")
        strength = "strong" if abs(r) >= .7 else "moderate" if abs(r) >= .4 else "weak or no"
        steps.append(f"Pearson correlation on {len(pair)} complete rows. Correlation does not prove cause.")
        return result(f"Correlation is **{r:.2f}**: a {strength} {'positive' if r >= 0 else 'negative'} linear relationship.",
                      pair, df, steps, ("scatter", nums[0], nums[1]))

    agg = next((k for k, p in AGGS.items() if re.search(rf"\b({p})\b", q)), None)
    high, low = re.search(rf"\b({HIGH})\b", q), re.search(rf"\b({LOW})\b", q)

    # 6. Grouping column
    group = None
    for m in re.finditer(r"\b(?:by|per|each|every|between|across|which|what|(?:top|bottom) \d+) §(\d+)|§(\d+) wise", q):
        c = cols[int(m[1] or m[2])]
        if c not in measure_columns(df) or (df[c].nunique() <= 12 and (agg or high or low)):
            group = c
            break
    if not group:
        period = re.search(r"\b(month|year)\b", question.lower())
        dates = list(df.select_dtypes("datetime").columns)
        if period and dates:
            raise Unclear(f"Add a column named {period[1].title()} to group by it; date grouping isn't supported yet.")
    metrics = [c for c in nums if c != group]
    if re.search(r"\bor\b", question.lower()) and conditions:
        raise Unclear("'Or' between number conditions isn't supported. Ask one condition at a time, or use 'and'.")

    if group:
        if agg == "count" or not metrics:
            if agg != "count":
                raise Unclear("Which number should I compare? For example 'average salary by department'.")
            out = df.groupby(group).size().reset_index(name="Count")
            value, how = "Count", "count"
        else:
            additive = re.search("sales|revenue|amount|profit|quantity|units", metrics[0], re.I)
            how = agg or ("sum" if additive else "mean")
            out = df.groupby(group)[metrics].agg(how).round(2).reset_index()
            value = metrics[0]
        out = out.sort_values(value, ascending=bool(low)).reset_index(drop=True)
        if top: out = out.head(int(top[2]))
        label = {"mean": "average", "sum": "total"}.get(how, how)
        steps.append(f"Group by {group}, take the {label} of {value}, then sort.")
        best = out.iloc[0]
        if high or low:
            tied = out[out[value] == best[value]][group].astype(str)
            text = f"**{', '.join(tied)}** has the {'lowest' if low else 'highest'} {label} {value}: **{best[value]:,}**."
        else:
            text = f"Here is the {label} {value} for each {group}."
        return result(text, out, df, steps, ("bar", group, value))

    if agg == "count":
        return result(f"**{len(df):,}** records match.", df, df, steps)
    if agg and not top:
        if not metrics:
            raise Unclear("Which number column should I calculate?")
        label = {"mean": "average", "sum": "total"}.get(agg, agg)
        out = pd.DataFrame({"Column": metrics, label: [round(df[c].agg(agg), 2) for c in metrics],
                            "Rows used": [int(df[c].count()) for c in metrics]})
        steps.append(f"Calculate the {label}, skipping blank values.")
        text = "; ".join(f"The {label} {c} is **{v:,}**" for c, v in zip(out.Column, out[label]))
        return result(text + ".", out, df, steps, ("histogram", metrics[0], None))

    ordering = top or high or low or re.search(r"\b(sort|sorted|order|ordered|arrange)\b", q)
    if ordering:
        rank = [c for c in metrics if c not in used] or metrics
        if not rank:
            raise Unclear("Which number column should I rank by?")
        c = rank[0]
        ascending = bool(low) or bool(re.search(r"\bascending\b", q))
        out = df.dropna(subset=[c]).sort_values(c, ascending=ascending)
        if top: out = out.head(int(top[2]))
        elif (high or low) and len(out):
            out = out[out[c] == out[c].iloc[0]]
        steps.append(f"Sort by {c} ({'lowest' if ascending else 'highest'} first), skipping blanks.")
        text = f"Showing **{len(out)}** record(s) ranked by {c}."
        if not top and (high or low) and len(out):
            text = f"The {'lowest' if low else 'highest'} {c} is **{out[c].iloc[0]:,}**."
        label = next((x for x in df.columns if x.lower() == "name"), None)
        return result(text, out, out, steps, ("bar", label, c) if label and len(out) <= 30 else None)

    if include or exclude or conditions:
        return result(f"Found **{len(df):,}** matching records.", df, df, steps)
    raise Unclear("I'm not sure what to calculate. Try 'average <column> by <column>' or 'top 10 by <column>'.")

def result(text, table, filtered, steps, chart=None):
    return {"ok": True, "answer": text, "table": table, "filtered": filtered,
            "steps": steps or ["Used all rows."], "chart": chart}
