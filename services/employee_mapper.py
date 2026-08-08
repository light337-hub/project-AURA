import pandas as pd
import random

INPUT_FILE = "datasets/hr/WA_Fn-UseC_-HR-Employee-Attrition.csv"
OUTPUT_FILE = "datasets/master/employees_master.csv"

COMPANIES = [
    "ABC Technologies",
    "BrightSoft Pvt Ltd",
    "Future Minds"
]

DESIGNATIONS = {
    "Sales": [
        "Sales Executive",
        "Sales Manager"
    ],
    "Research & Development": [
        "Software Engineer",
        "Senior Software Engineer",
        "Technical Lead",
        "AI Engineer"
    ],
    "Human Resources": [
        "HR Executive",
        "HR Manager"
    ]
}

df = pd.read_csv(INPUT_FILE)

employees = []

for i, row in df.iterrows():

    department = row["Department"]

    if department in DESIGNATIONS:
        designation = random.choice(DESIGNATIONS[department])
    else:
        designation = "Employee"

    employee = {
        "EmployeeID": f"EMP{i+1:04}",
        "Company": random.choice(COMPANIES),
        "EmployeeName": row["EmployeeNumber"],
        "Age": row["Age"],
        "Gender": row["Gender"],
        "Department": department,
        "Designation": designation,
        "JobRole": row["JobRole"],
        "Education": row["EducationField"],
        "MonthlyIncome": row["MonthlyIncome"],
        "Experience": row["TotalWorkingYears"],
        "BusinessTravel": row["BusinessTravel"],
        "MaritalStatus": row["MaritalStatus"],
        "OverTime": row["OverTime"],
        "Attrition": row["Attrition"]
    }

    employees.append(employee)

master = pd.DataFrame(employees)

master.to_csv(OUTPUT_FILE, index=False)

print("=" * 60)
print("AURA Employee Master Created Successfully")
print(f"Employees : {len(master)}")
print(f"Saved To : {OUTPUT_FILE}")
print("=" * 60)