import pandas as pd
import os

print("=" * 50)
print("AURA Attendance Generator")
print("=" * 50)

# -----------------------------
# File Paths
# -----------------------------
HR_DATASET = "datasets/hr/WA_Fn-UseC_-HR-Employee-Attrition.csv"

# -----------------------------
# Check Dataset
# -----------------------------
if not os.path.exists(HR_DATASET):
    print("❌ HR Dataset not found!")
    exit()

# -----------------------------
# Read Dataset
# -----------------------------
employees = pd.read_csv(HR_DATASET)

print("✅ HR Dataset Loaded Successfully")
print(f"Total Employees : {len(employees)}")

print("\nDataset Columns:\n")
print(employees.columns.tolist())

print("=" * 50)