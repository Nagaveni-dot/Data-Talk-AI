import plotly.express as px

PASTEL = ["#9C85D8", "#EC9FC4", "#84B8EC", "#7FCBA4", "#F2C078"]
TYPES = ["Bar", "Line", "Pie", "Scatter", "Histogram", "Box"]

def make_chart(df, kind, x, y=None, how="mean"):
    kind = kind.lower()
    if kind in ("bar", "line", "pie"):
        if y is None:
            data = df[x].value_counts().reset_index(); y = "count"
        elif df[x].duplicated().any():
            data = df.groupby(x, as_index=False)[y].agg(how)
        else:
            data = df
        if kind == "pie":
            fig = px.pie(data, names=x, values=y, color_discrete_sequence=PASTEL)
        else:
            fig = getattr(px, kind)(data, x=x, y=y, color_discrete_sequence=PASTEL)
    elif kind == "histogram":
        fig = px.histogram(df, x=x, color_discrete_sequence=PASTEL)
    else:
        fig = getattr(px, kind)(df, x=x, y=y, color_discrete_sequence=PASTEL)
    fig.update_layout(template="plotly_white", paper_bgcolor="rgba(0,0,0,0)", margin=dict(t=30, b=10),
                      transition_duration=500)
    return fig
