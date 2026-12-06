# Day 5 Task 1: Python Environment and GitHub Setup

This task uses the repository's shared `.venv` virtual environment. Its starter script prints the Python version and tells you whether the virtual environment is active. `requirements.txt` is ready for packages; this script needs none.

From the repository root in PowerShell, create the environment if needed, install this task's requirements, and run the script:

```powershell
if (-not (Test-Path .venv)) { py -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r Internship\Day5\Task1_Python_Env\requirements.txt
.\.venv\Scripts\python.exe Internship\Day5\Task1_Python_Env\main.py
```

The repository is already linked to GitHub. Commit and push this task from the repository root:

```powershell
git add .
git commit -m "Add Day 5 Python setup task"
git push
```
