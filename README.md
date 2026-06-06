# ✨ AI Background Remover

Local, private, batch background removal. No internet needed after setup. No data leaves your machine.

For every image you drop in, you get two output files:
- `photo_bgrm.png` — transparent background (32-bit PNG)
- `photo_bgrm_white.jpg` — subject on solid white background

Also includes a **before/after slider** and a **gallery view** in the browser.

---

## Requirements

- Windows 10 / 11
- [Python 3.10, 3.11, 3.12, or 3.13](https://www.python.org/downloads/) — tick **"Add Python to PATH"** during install

---

## Setup (first time only)

**Option A — Developer:**
```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
cd YOUR_REPO_NAME
install.bat
```

**Option B — Non-developer:**
1. Click the green **Code** button on GitHub → **Download ZIP**
2. Extract the folder anywhere on your PC
3. Double-click **`install.bat`**
4. Right-click the **Desktop shortcut** it creates → **Pin to taskbar**

---

## Daily Use

- Double-click **`START.bat`** or use the taskbar shortcut
- Browser opens automatically
- Drop your photos in → click **Process Images**
- Download the ZIP when done

---

## Project Structure

```
📁 repo/
   gradio_app.py     ← Gradio UI
   processor.py      ← background removal logic
   requirements.txt  ← Python dependencies
   install.bat       ← one-time setup
   START.bat         ← daily launcher
   .gitignore
   README.md
```
