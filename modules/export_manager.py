def to_csv(df):
    safe = df.copy()  # stop spreadsheet formula injection
    for c in safe.select_dtypes(exclude=["number", "datetime"]):
        safe[c] = safe[c].map(lambda v: "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v)
    return safe.to_csv(index=False).encode("utf-8-sig")

def report(name, df, history, notes):
    lines = [f"# DATA TALK AI report: {name}", f"Rows: {len(df)} | Columns: {df.shape[1]} | Missing cells: {int(df.isna().sum().sum())}",
             "", "## Observations"] + [f"- {n}" for n in notes] + ["", "## Questions asked"]
    for q, r in history:
        lines += ["", f"### {q}", r["answer"].replace("**", "")]
        if r["ok"]:
            lines += [f"- {s}" for s in r["steps"]]
    return "\n".join(lines)
