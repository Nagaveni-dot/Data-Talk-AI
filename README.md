<<<<<<< HEAD
# DATA TALK AI
PS16: Natural Language Data Explorer. Ask questions about any CSV or Excel file in plain English.

## Run on Windows (PowerShell)
Install Python 3.11 or newer from python.org and tick **Add python.exe to PATH**. Unzip, then:

    cd "$HOME\Downloads\data-talk-ai"
    py -m venv venv
    Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
    .\venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    streamlit run app.py

Stop with Ctrl+C. Next time: cd, activate, `streamlit run app.py`.

## Test
    python -m pytest -q

## Problem and solution
Non-programmers have data but can't query it. We let them ask in English, compute real answers, and show how.

## Architecture
    Upload -> data_loader -> pandas table -> query_engine -> answer, table, steps -> chart_generator
                                          -> insights / export_manager
`app.py` holds the screens. Stack: Python, Streamlit, pandas, Plotly, OpenPyXL.

## Features
Upload and preview, chat explorer, six chart types, insights dashboard, CSV/report/chart exports.

## How the question engine works (not an LLM)
1. Finds category values ("CSE") and column names from *your* file.
2. Reads conditions such as "above 70".
3. If any word is left unexplained, it asks you to rephrase instead of guessing.
4. Filters, groups, calculates and sorts with pandas. No user text is ever run as code.

"Marks" means the average of the subject columns. "Which X has the highest Y" uses the average,
or the total for sales/revenue-like columns. The steps box always says which.

## Limits
No conversational follow-ups ("now only girls"), no date grouping by month unless there is a Month column,
no "or" between number conditions, first Excel sheet only.

## Demo script (2 minutes)
1. Welcome page: state the problem. 2. Load the student sample; point out missing values.
3. Ask: "Compare average marks between departments". 4. "Show students with Mathematics above 70 and Attendance above 80".
5. Open "How was this calculated?". 6. Ask "What will marks be next year?" to show it refuses to guess.
7. Upload a different file. 8. Export the report.

## Future
Optional LLM that turns harder questions into the same safe operations (plug in at `query_engine.answer`),
follow-up memory, date trends, multiple sheets.
=======
# Data-Talk-AI
>>>>>>> 37364f672c6cf8c7ef2614c770e9081c183e7f2d
