import streamlit as st
import pandas as pd
from io import BytesIO

st.set_page_config(
    page_title="Class Teacher Management System",
    page_icon="📚",
    layout="wide"
)

SUBJECTS = [
    "English",
    "Computer Science",
    "Economics",
    "Business Studies",
    "Accountancy",
]
REQUIRED_COLUMNS = ["Name"] + SUBJECTS + ["Attendance"]
GRADE_RANGES = [
    ("Centum", 100, 100),
    ("99-90", 90, 99),
    ("89-80", 80, 89),
    ("79-70", 70, 79),
    ("69-60", 60, 69),
    ("59-50", 50, 59),
    ("49-40", 40, 49),
    ("Below 40", 0, 39),
]

st.title("📚 Class Teacher Management System")
st.caption("Import an Excel sheet to view student records and class performance.")

with st.sidebar:
    st.header("Upload student data")
    uploaded_file = st.file_uploader(
        "Choose the Excel workbook (.xlsx)",
        type=["xlsx"]
    )
    st.info(
        "Use the Student Records sheet. The first row must contain: "
        "Name, English, Computer Science, Economics, Business Studies, "
        "Accountancy, Attendance."
    )
    st.caption("Maximum: 20 students. Marks and attendance must be 0–100.")

def load_student_data(file):
    try:
        data = pd.read_excel(file, sheet_name="Student Records")
    except ValueError:
        file.seek(0)
        data = pd.read_excel(file, sheet_name=0)
    except Exception as exc:
        raise ValueError(f"Could not read the Excel file: {exc}")

    data.columns = [str(col).strip() for col in data.columns]
    missing = [col for col in REQUIRED_COLUMNS if col not in data.columns]
    if missing:
        raise ValueError("Missing column(s): " + ", ".join(missing))

    data = data[REQUIRED_COLUMNS].copy()
    data = data.dropna(how="all")
    if data.empty:
        raise ValueError("The Excel sheet has no student records.")
    if len(data) > 20:
        raise ValueError("The workbook contains more than 20 students. Please keep only 20 records.")

    data["Name"] = data["Name"].astype("string").str.strip()
    if data["Name"].isna().any() or (data["Name"] == "").any():
        raise ValueError("Every student must have a name.")

    for col in SUBJECTS + ["Attendance"]:
        data[col] = pd.to_numeric(data[col], errors="coerce")
        if data[col].isna().any():
            raise ValueError(f"Please enter a number from 0 to 100 in every {col} cell.")
        if not data[col].between(0, 100).all():
            raise ValueError(f"{col} values must be between 0 and 100.")

    data["Total"] = data[SUBJECTS].sum(axis=1)
    data["Average"] = (data["Total"] / len(SUBJECTS)).round(2)
    data["Result"] = data[SUBJECTS].ge(35).all(axis=1).map({True: "PASS", False: "FAIL"})
    return data

def subject_analysis(data):
    rows = []
    for subject in SUBJECTS:
        marks = data[subject]
        row = {
            "Subject": subject,
            "Class Average": round(marks.mean(), 2),
            "Highest": int(marks.max()),
            "Lowest": int(marks.min()),
        }
        for label, low, high in GRADE_RANGES:
            row[label] = int(marks.between(low, high).sum())
        rows.append(row)
    return pd.DataFrame(rows)

if uploaded_file is None:
    st.info("👈 Upload your Excel workbook from the sidebar to display the class dashboard.")
    st.subheader("Excel format")
    st.code("Name | English | Computer Science | Economics | Business Studies | Accountancy | Attendance")
    st.write("You can use the sample Excel datasheet provided with this project to test the app.")
    st.stop()

try:
    students = load_student_data(uploaded_file)
except Exception as exc:
    st.error(str(exc))
    st.stop()

total_students = len(students)
passed = int((students["Result"] == "PASS").sum())
failed = total_students - passed
overall_average = round(students[SUBJECTS].to_numpy().mean(), 2)

st.success(f"Successfully loaded {total_students} student record(s).")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Students", total_students)
c2.metric("Overall Class Average", f"{overall_average}%")
c3.metric("Passed", passed)
c4.metric("Failed", failed)

st.divider()
st.subheader("Student Records")
display_columns = ["Name"] + SUBJECTS + ["Attendance", "Total", "Average", "Result"]
st.dataframe(
    students[display_columns],
    use_container_width=True,
    hide_index=True
)

st.subheader("Subject-wise Analysis")
analysis = subject_analysis(students)
st.dataframe(analysis, use_container_width=True, hide_index=True)

st.subheader("Subject Average Comparison")
chart_data = analysis.set_index("Subject")[["Class Average"]]
st.bar_chart(chart_data)

csv = students[display_columns].to_csv(index=False).encode("utf-8")
st.download_button(
    "Download student results as CSV",
    data=csv,
    file_name="class_teacher_results.csv",
    mime="text/csv"
)

st.caption(
    "PASS means the student scored at least 35 in every subject. "
    "Attendance is displayed separately and does not affect the pass/fail result."
)
