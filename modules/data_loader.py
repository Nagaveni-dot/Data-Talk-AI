import csv
import io
import statistics
import warnings
import pandas as pd

def read_csv(raw):
    if raw.startswith(b"PK"):  # an Excel file that was renamed to .csv
        return pd.read_excel(io.BytesIO(raw))
    if raw.startswith(b"\xd0\xcf\x11\xe0"):
        raise ValueError("This is an old Excel (.xls) file. In Excel, use Save As and pick CSV or .xlsx.")
    encodings = ["utf-16"] if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ["utf-8-sig", "cp1252", "latin-1"]
    for encoding in encodings:
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if not text.strip():
        raise ValueError("This file is empty.")
    sample = [line for line in text.splitlines() if line.strip()][:20]
    def width(sep):
        return statistics.median(len(row) for row in csv.reader(sample, delimiter=sep))
    separator = max([",", ";", "\t", "|"], key=width)  # a one-column file falls back to comma
    return pd.read_csv(io.StringIO(text), sep=separator)

def load_file(file, name):
    if name.lower().endswith(".csv"):
        df = read_csv(file.read())
    elif name.lower().endswith(".xlsx"):
        df = pd.read_excel(file)  # first sheet
    else:
        raise ValueError("Please upload a .csv or .xlsx file.")
    if df.empty:
        raise ValueError("This file has no data rows.")
    df.columns = [str(c).strip() for c in df.columns]
    for c in df.columns:
        if df[c].dtype == object or str(df[c].dtype) == "str":
            text = df[c].dropna().astype(str).str.strip()
            number = pd.to_numeric(text.str.replace(r"[,₹$%]", "", regex=True), errors="coerce")
            if len(text) and number.notna().all():
                df[c] = number.reindex(df.index)
                continue
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                if len(text) and text.str.match(r"\d{1,4}[-/]\d{1,2}[-/]\d{1,4}").all():
                    dates = pd.to_datetime(df[c], errors="coerce", format="mixed")
                    if dates.notna().sum() == len(text):
                        df[c] = dates
                        continue
            df[c] = df[c].str.strip()
    return df

def profile(df):
    def kind(s):
        if pd.api.types.is_datetime64_any_dtype(s): return "Date"
        return "Number" if pd.api.types.is_numeric_dtype(s) else "Text"
    return pd.DataFrame({"Column": df.columns, "Type": [kind(df[c]) for c in df],
                         "Missing": df.isna().sum().values, "Unique": df.nunique().values})

def numeric_columns(df):
    return [c for c in df.select_dtypes("number").columns if df[c].dtype != bool]

def measure_columns(df):
    """Numeric columns worth analysing (skips ID-like ones)."""
    return [c for c in numeric_columns(df) if not (c.lower() == "id" or c.lower().endswith(("_id", " id")))]
