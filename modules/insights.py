from .data_loader import measure_columns

def observations(df):
    notes = []
    missing = df.isna().sum()
    if missing.sum():
        notes.append(f"{missing.idxmax()} has the most blanks ({missing.max()}).")
    else:
        notes.append("No missing values.")
    if df.duplicated().sum():
        notes.append(f"{df.duplicated().sum()} duplicate rows found.")
    for c in df.select_dtypes(exclude=["number", "datetime"]):
        counts = df[c].value_counts()
        if 1 < len(counts) <= 30:
            notes.append(f"Most common {c}: {counts.index[0]} ({counts.iloc[0]} records).")
    nums = measure_columns(df)
    if len(nums) > 1:
        corr = df[nums].corr()
        pairs = [(abs(corr.loc[a, b]), a, b) for i, a in enumerate(nums) for b in nums[i + 1:] if corr.loc[a, b] == corr.loc[a, b]]
        if pairs:
            _, a, b = max(pairs)
            notes.append(f"Strongest numeric link: {a} and {b} (correlation {corr.loc[a, b]:.2f}).")
    dates = list(df.select_dtypes("datetime"))
    if dates and nums:
        series = df.dropna(subset=[dates[0], nums[0]]).sort_values(dates[0])
        half = len(series) // 2
        if half:
            a, b = series[nums[0]].iloc[:half].mean(), series[nums[0]].iloc[half:].mean()
            notes.append(f"Trend: average {nums[0]} went from {a:.2f} (earlier half) to {b:.2f} (later half).")
    return notes
