from pathlib import Path
import pandas as pd
import pytest
from modules.data_loader import load_file
from modules.query_engine import answer

path = Path(__file__).parents[1] / "sample_data" / "students.csv"
with open(path, "rb") as f:
    df = load_file(f, "students.csv")
subjects = ["Mathematics", "Physics", "Computer_Science"]
marks = df[subjects].mean(axis=1).round(2)

QUESTIONS = [
    "What is the average Mathematics?", "Total Physics for each department",
    "Which department has the highest average Mathematics?", "Show the top 10 students based on marks",
    "Compare average marks between departments", "Show records where attendance is below 75%",
    "How many female students are in CSE?", "Show students with Mathematics above 70 and Attendance above 80",
    "Find the relationship between attendance and physics", "Lowest Computer Science",
    "Sort students by attendance ascending", "Average physics by gender for semester equals 4",
    "Count students per department", "Median attendance not Civil",
    "Show students with physics between 60 and 80", "Maximum mathematics in ECE and CSE",
]

@pytest.mark.parametrize("question", QUESTIONS)
def test_understood(question):
    result = answer(df, question)
    assert result["ok"], result["answer"]

def table(q):
    return answer(df, q)["table"]

def test_numbers_are_correct():
    assert table("average mathematics").iloc[0]["average"] == round(df.Mathematics.mean(), 2)
    assert len(table("show records where attendance is below 75")) == (df.Attendance < 75).sum()
    assert len(table("students with mathematics above 70 and attendance above 80")) == ((df.Mathematics > 70) & (df.Attendance > 80)).sum()
    assert len(table("how many female students in CSE")) == ((df.Gender == "Female") & (df.Department == "CSE")).sum()
    expected = df.groupby("Department").Physics.sum()
    assert table("total physics by department").set_index("Department").Physics.to_dict() == expected.to_dict()
    assert table("top 10 students based on marks").Average_Marks.tolist() == marks.nlargest(10).tolist()

@pytest.mark.parametrize("question", ["What will sales be next year?", "average salary", "students with high potential",
                                      "attendance below 60 or above 90"])
def test_unclear_is_not_guessed(question):
    assert not answer(df, question)["ok"]

def test_unfamiliar_dataset():
    other = pd.DataFrame({"Region": ["North", "South", "North"], "Total_Revenue": [10, 50, 20]})
    assert "South" in answer(other, "Which region has the highest revenue?")["answer"]

staff = pd.DataFrame({"Department": ["IT", "HR", "IT"], "Salary": [60000, 40000, 80000], "Age": [30, 41, 36],
                      "Experience": [6, 3, 9], "Month": ["Jan", "Feb", "Jan"], "Sales": [5, 9, 7],
                      "Category": ["A", "B", "A"], "Region": ["N", "S", "N"], "Revenue": [1, 2, 3]})

@pytest.mark.parametrize("question", [
    "What is the average salary?", "Which department has the highest salary?", "Which category has the highest sales?",
    "Calculate the total revenue for each region.", "Find the relationship between age and salary.",
    "Which month had the highest sales?", "Show employees with salary above 50000 and experience above 5 years."])
def test_brief_examples(question):
    result = answer(staff, question)
    assert result["ok"], result["answer"]
