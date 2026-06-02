# iLO 6 Health Report Automation

Automated health-report generation for HPE iLO 6 server management consoles. The tool logs into one or more iLO 6 interfaces, navigates the key health pages, captures timestamped screenshots, and compiles them into dated DOCX + PDF reports — turning a repetitive manual checklist into a single double-click run.

Built to replace a daily manual routine where an operator had to log into each server's iLO console by hand and screenshot health pages one by one.

## The Problem

Server operations teams often need a daily health snapshot from each server's out-of-band management console (HPE iLO). Done manually, this means: log in to each iLO web UI, click through Overview → System Information → Firmware → Power → Thermal → Performance, screenshot each page, and paste everything into a report. For a fleet of servers, that's tedious, error-prone, and eats a chunk of every morning.

## The Solution

A headless Selenium tool that does the whole routine automatically:

1. Reads one or more JSON config files, each listing the iLO interfaces to check.
2. Logs into each iLO 6 console (handles the iframe-based login flow).
3. Navigates the six standard health pages and captures a timestamped screenshot of each.
4. Assembles the screenshots into a per-config DOCX report and converts it to PDF.
5. Logs the full run to a timestamped log file and continues even if one server fails.

Package it into a standalone `.exe` with PyInstaller and the operator just drops their config files next to it and double-clicks.

## Features

- **Multi-config support** — processes all `*.json` config files in the working directory in one run
- **Dual-format output** — generates both `.docx` and `.pdf` for each config, named `ConfigName(DD-MM-YYYY).{docx,pdf}`
- **Headless operation** — runs Chrome in headless mode, no GUI needed
- **Auto ChromeDriver** — downloads the matching ChromeDriver via `webdriver-manager`
- **Timestamp overlays** — every screenshot is stamped with the capture time
- **Resilient** — error recovery per server; one failed iLO doesn't stop the rest
- **Self-signed-cert friendly** — bypasses SSL warnings common on iLO interfaces
- **Standalone executable** — ships as a single `.exe` for non-technical operators

## Tech Stack

- **Python 3.8+**
- **Selenium** — browser automation
- **webdriver-manager** — automatic ChromeDriver management
- **python-docx** — DOCX report generation
- **docx2pdf** (LibreOffice backend) — DOCX → PDF conversion
- **PyInstaller** — packaging to a standalone executable

## How It Works

```
┌──────────────┐     ┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  *.json      │────▶│  Selenium   │────▶│  Screenshots │────▶│  DOCX + PDF │
│  configs     │     │  (headless) │     │  per page    │     │  reports    │
└──────────────┘     └─────────────┘     └──────────────┘     └─────────────┘
```

Six health pages captured per iLO: Overview, System Information / Health Summary, Installed Firmware, Server Power, Power & Thermal, Performance Monitoring.

## Setup

```bash
# 1. Clone
git clone https://github.com/NandhakumarSP/ilo6-report-automation.git
cd ilo6-report-automation

# 2. (Recommended) Create a virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt
```

You'll also need **Google Chrome** installed, and **LibreOffice** for the PDF conversion step.

## Usage

1. Create one or more config files (see `config.example.json`). Each file is a JSON array of iLO targets:

```json
[
  {
    "url": "192.168.1.100",
    "username": "your-ilo-username",
    "password": "your-ilo-password"
  }
]
```

2. Place your config file(s) in the same directory as the script (or the `.exe`).
3. Run:

```bash
python main.py
```

The tool scans for every `*.json` in the folder, processes each, and writes the reports alongside them.

> **Security note:** Config files contain credentials and are **git-ignored by default** (`.gitignore` excludes `*.json` except the example). Never commit a real config. Treat your iLO credentials like any other secret.

## Building a Standalone Executable

```bash
pyinstaller iLOHealthReportTool.spec
```

The executable appears in `dist/`. Ship it with your config files and an operator can run the whole routine with a double-click. See `BUILD_INSTRUCTIONS.md` for the full build walkthrough and troubleshooting.

## Project Structure

```
ilo6-report-automation/
├── main.py                 # Entry point: config scan, report generation, orchestration
├── processors.py           # iLO login + page navigation + screenshot capture
├── requirements.txt        # Python dependencies
├── iLOHealthReportTool.spec# PyInstaller build spec
├── config.example.json     # Template config (copy → your-config.json)
├── BUILD_INSTRUCTIONS.md   # Detailed build + troubleshooting guide
├── .gitignore
└── LICENSE
```

## Supported iLO Versions

- **iLO 6** — primary target, fully tested
- **iLO 5** — may work with minor adjustments to the navigation selectors

## License

MIT — see [LICENSE](LICENSE).
