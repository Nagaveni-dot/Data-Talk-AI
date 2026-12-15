import pandas as pd
import streamlit as st
from modules.data_loader import load_file, profile, numeric_columns, measure_columns
from modules.query_engine import answer
from modules.chart_generator import make_chart, TYPES
from modules.insights import observations
from modules.export_manager import to_csv, report

st.set_page_config(page_title="DATA TALK AI", page_icon="💬", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;700;800&display=swap');
h1,h2,h3,p,label,button{font-family:'Nunito',sans-serif}
.stApp{background:linear-gradient(135deg,#FFF9F0,#F9E3EF55 45%,#E3F1FF)}
.stButton button,.stDownloadButton button{border-radius:999px;transition:transform .2s}
.stButton button:hover{transform:translateY(-2px)}
.hero{background:linear-gradient(120deg,#E9E1FF,#F9E3EF,#E3F1FF);border-radius:32px;padding:56px 32px;text-align:center}
.hero h1{font-size:clamp(2rem,5vw,3.6rem);color:#35323F}
.bubble{display:inline-block;background:#fff;border-radius:20px 20px 20px 4px;padding:10px 18px;margin:6px;animation:float 4s ease-in-out infinite}
.bubble+.bubble{animation-delay:1.5s;background:#DDF5E8;border-radius:20px 20px 4px 20px}
.card{background:#fff;border-radius:24px;padding:22px;box-shadow:0 8px 24px #9c85d822;min-height:150px}
[data-testid="stPlotlyChart"]{animation:rise .6s ease}
@keyframes float{50%{transform:translateY(-8px)}}@keyframes rise{from{opacity:0;transform:translateY(12px)}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>""", unsafe_allow_html=True)

PAGES = ["🏠 Welcome", "📂 Upload", "💬 Explorer", "🎨 Visual Studio", "✨ Insights", "📥 Export"]
state = st.session_state
state.setdefault("df", None); state.setdefault("history", []); state.setdefault("page", PAGES[0])

def go(page):
    state.page = page

def use(df, name, size):
    state.df, state.name, state.size, state.history = df, name, size, []

st.sidebar.title("💬 DATA TALK AI")
st.sidebar.radio("Go to", PAGES, key="page")
if state.df is not None:
    st.sidebar.success(f"Loaded: {state.name}")
page, df = state.page, state.df

if page == PAGES[0]:
    st.markdown("""<div class="hero"><h1>Your Data Has Answers.<br>Just Ask.</h1>
    <p>Upload your dataset, ask questions in plain English, and discover insights instantly.</p>
    <span class="bubble">Which department scores highest? 🤔</span><span class="bubble">Here's your chart 📊</span></div>""", unsafe_allow_html=True)
    st.button("Explore Your Data ✨", on_click=go, args=(PAGES[1],), type="primary")
    cards = [("💬 Ask Anything", "Filter, group, rank and compare in everyday English."),
             ("⚡ Instant Insights", "Real calculations on your own file, with every step shown."),
             ("🌈 Beautiful Visualisations", "Soft, interactive charts you can explore and download.")]
    for col, (title, body) in zip(st.columns(3), cards):
        col.markdown(f'<div class="card"><h3>{title}</h3><p>{body}</p></div>', unsafe_allow_html=True)
    st.subheader("How it works")
    st.write("1. Upload a CSV or Excel file.\n2. Ask a question.\n3. Read the answer, check the steps and export.")
    st.caption("DATA TALK AI · PS16 Natural Language Data Explorer · Built for our hackathon")
elif page == PAGES[1]:
    st.header("Bring in your data 📂")
    file = st.file_uploader("Drag and drop a CSV or Excel (.xlsx) file here", type=["csv", "xlsx"])
    if file and state.get("file_id") != file.file_id:
        try:
            with st.spinner("Reading your data…"):
                use(load_file(file, file.name), file.name, file.size)
            state.file_id = file.file_id
            st.rerun()
        except Exception as e:
            st.error(f"I couldn't read that file: {e}")
    if st.button("Try the student sample 🎓"):
        path = "sample_data/students.csv"
        from pathlib import Path
        full = Path(__file__).parent / path
        with open(full, "rb") as f:
            use(load_file(f, "students.csv"), "students.csv", full.stat().st_size)
        st.rerun()
    if df is None:
        st.info("🌱 Nothing here yet. Upload a file or try the sample.")
    else:
        st.success(f"{state.name} is ready ({state.size / 1024:.1f} KB)")
        a, b = st.columns(2); a.metric("Rows", len(df)); b.metric("Columns", df.shape[1])
        st.dataframe(df.head(20), hide_index=True)
        st.subheader("Columns and missing values")
        st.dataframe(profile(df), hide_index=True)
        st.button("Start asking 💬", on_click=go, args=(PAGES[2],), type="primary")
elif df is None:
    st.info("🌷 Upload a dataset first and this page will come alive.")
    st.button("Go to upload", on_click=go, args=(PAGES[1],))
elif page == PAGES[2]:
    st.header("Ask your data 💬")
    nums, texts = measure_columns(df), [c for c in df if c not in numeric_columns(df)]
    if nums:
        hint = f"Try: “average {nums[0]}”" + (f" or “average {nums[0]} by {texts[-1]}”" if texts else "")
        st.caption(hint + ". Each question is answered on its own, using the full dataset.")
    question = st.chat_input("Ask a question about your data")
    if question:
        with st.spinner("Thinking…"):
            try:
                state.history.append((question, answer(df, question)))
            except Exception:
                state.history.append((question, {"ok": False, "answer": "I couldn't calculate that safely. Please rephrase."}))
    for i, (q, r) in enumerate(state.history):
        st.chat_message("user").write(q)
        with st.chat_message("assistant"):
            if not r["ok"]:
                st.warning(r["answer"]); continue
            st.markdown(r["answer"])
            if r["chart"] and len(r["table"]):
                kind, x, y = r["chart"]
                data = r["filtered"] if kind == "histogram" else r["table"]
                st.plotly_chart(make_chart(data, kind, x, y), key=f"chart{i}")
            st.dataframe(r["table"], hide_index=True)
            with st.expander("How was this calculated?"):
                for s in r["steps"]:
                    st.write("• " + s)
elif page == PAGES[3]:
    st.header("Visual Studio 🎨")
    kind = st.selectbox("Chart type", TYPES)
    nums = measure_columns(df)
    if kind in ("Scatter", "Box", "Histogram") and not nums:
        st.info("This chart needs a number column.")
    else:
        x = st.selectbox("X axis", nums if kind in ("Scatter", "Histogram") else list(df.columns))
        y, how = None, "mean"
        if kind in ("Scatter", "Box"):
            y = st.selectbox("Y axis", nums)
        elif kind != "Histogram":
            y = st.selectbox("Values", ["(count rows)"] + [c for c in nums if c != x])
            y = None if y == "(count rows)" else y
            if y: how = st.selectbox("Combine repeated values by", ["mean", "sum", "median", "max", "min"])
        fig = make_chart(df, kind, x, y, how)
        st.plotly_chart(fig)
        st.download_button("Download chart (interactive HTML)", fig.to_html(), "chart.html", "text/html")
elif page == PAGES[4]:
    st.header("Insights ✨")
    a, b, c, d = st.columns(4)
    a.metric("Records", len(df)); b.metric("Columns", df.shape[1])
    c.metric("Missing values", int(df.isna().sum().sum())); d.metric("Completeness", f"{df.notna().mean().mean():.1%}")
    st.subheader("Key observations")
    for note in observations(df):
        st.write("🌸 " + note)
    nums = measure_columns(df)
    if nums:
        st.subheader("Number summary"); st.dataframe(df[nums].describe().round(2))
        st.plotly_chart(make_chart(df, "Histogram", nums[0]))
    texts = [c for c in df if c not in numeric_columns(df) and 1 < df[c].nunique() <= 30]
    if texts:
        st.subheader("Category summary")
        col = st.selectbox("Category", texts)
        st.plotly_chart(make_chart(df, "Bar", col))
else:
    st.header("Export 📥")
    st.download_button("Full dataset (CSV)", to_csv(df), "dataset.csv", "text/csv")
    good = [r for _, r in state.history if r["ok"]]
    if good:
        st.download_button("Latest filtered data (CSV)", to_csv(good[-1]["filtered"]), "filtered.csv", "text/csv")
        st.download_button("Latest result table (CSV)", to_csv(good[-1]["table"]), "result.csv", "text/csv")
    else:
        st.info("Ask a question in the Explorer to unlock result downloads.")
    st.download_button("Analysis report (.md)", report(state.name, df, state.history, observations(df)), "report.md")
