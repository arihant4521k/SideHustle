# Python Virtual Environment Guide

A Python virtual environment allows you to create isolated environments for your projects, ensuring that dependencies do not conflict between projects.

---

# Windows

## Create a Virtual Environment

```bash
python -m venv .venv
```

You can replace `.venv` with any folder name:

```bash
python -m venv myenv
```

---

## Activate the Virtual Environment

### Command Prompt (CMD)

```cmd
.venv\Scripts\activate
```

### PowerShell

```powershell
.\.venv\Scripts\Activate.ps1
```

After activation, you should see:

```text
(.venv) C:\Projects\MyApp>
```

---

## Install Dependencies from requirements.txt

```bash
pip install -r requirements.txt
```

---

## Generate requirements.txt

```bash
pip freeze > requirements.txt
```

---

## Deactivate the Virtual Environment

```bash
deactivate
```

---

# macOS

## Create a Virtual Environment

```bash
python3 -m venv .venv
```

---

## Activate the Virtual Environment

```bash
source .venv/bin/activate
```

After activation:

```bash
(.venv) user@macbook project %
```

---

## Install Dependencies from requirements.txt

```bash
pip install -r requirements.txt
```

---

## Generate requirements.txt

```bash
pip freeze > requirements.txt
```

---

## Deactivate the Virtual Environment

```bash
deactivate
```

---

# Linux

## Create a Virtual Environment

```bash
python3 -m venv .venv
```

---

## Activate the Virtual Environment

```bash
source .venv/bin/activate
```

Alternatively:

```bash
. .venv/bin/activate
```

After activation:

```bash
(.venv) user@server:~/project$
```

---

## Install Dependencies from requirements.txt

```bash
pip install -r requirements.txt
```

---

## Generate requirements.txt

```bash
pip freeze > requirements.txt
```

---

## Deactivate the Virtual Environment

```bash
deactivate
```

---

# Verify Virtual Environment

Check the Python executable being used:

```bash
which python
```

or

```bash
which python3
```

Windows:

```cmd
where python
```

---

# Upgrade pip

It is recommended to upgrade pip after creating a virtual environment:

```bash
python -m pip install --upgrade pip
```

---

# Complete Workflow Example

```bash
# Create virtual environment
python3 -m venv .venv

# Activate virtual environment
source .venv/bin/activate

# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt

# Save installed packages
pip freeze > requirements.txt

# Exit virtual environment
deactivate
```
