# Day 1: Python environment and GitHub setup

A small starter project for practicing Python environments and Git.

## Setup (Windows PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

If PowerShell blocks activation, use the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe main.py
```

## Dependencies

`requirements.txt` is ready for third-party packages. This starter currently uses only Python's standard library, so there are no packages to install.
