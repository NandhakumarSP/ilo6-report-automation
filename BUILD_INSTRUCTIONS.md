# iLO Health Report Tool — Build Instructions

## Prerequisites

1. **Python 3.8 or higher** installed on your system
2. **Chrome browser** installed (required for Selenium WebDriver)
3. **LibreOffice** installed (required for DOCX → PDF conversion)
4. **Git** (optional, for version control)

## Setup and Build Process

### 1. Create Project Directory

```bash
mkdir ilo6-report-automation
cd ilo6-report-automation
```

### 2. Create Virtual Environment (Recommended)

```bash
python -m venv venv
```

On Windows:

```bash
venv\Scripts\activate
```

On Linux/Mac:

```bash
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install LibreOffice (Required for PDF conversion)

**Windows:**
- Install the full version
- Restart your machine

**Verify installation (Windows PowerShell):**

```powershell
& "C:\Program Files\LibreOffice\program\soffice.com" --version
```

### 5. Project Structure

```
ilo6-report-automation/
├── main.py
├── processors.py
├── requirements.txt
├── iLOHealthReportTool.spec
├── config.example.json
└── BUILD_INSTRUCTIONS.md
```

### 6. Create Your JSON Config Files

Copy `config.example.json` to a new file (one per server group) and fill in your real values.
Config files hold credentials, so they are **git-ignored by default** — never commit them.

```bash
cp config.example.json servers.json
```

**Example `servers.json`:**

```json
[
  {
    "url": "192.168.1.100",
    "username": "your-ilo-username",
    "password": "your-ilo-password"
  }
]
```

You can create multiple config files (e.g. `servers.json`, `rack-a.json`, `monthly.json`) — the tool processes every `*.json` it finds in the working directory.

### 7. Build the Executable

#### Option A: Using the spec file (Recommended)

```bash
pyinstaller iLOHealthReportTool.spec
```

#### Option B: Direct command

```bash
pyinstaller --onefile --console --name iLOHealthReportTool main.py
```

### 8. After Build

The executable is created in the `dist/` folder:

```
dist/
└── iLOHealthReportTool.exe   (Windows)
└── iLOHealthReportTool       (Linux/Mac)
```

### 9. Prepare Distribution Folder

```
ilo6-report-automation/
├── iLOHealthReportTool.exe
├── servers.json
├── rack-a.json
├── logs/         (created automatically)
└── screenshots/  (created automatically)
```

## Usage

1. Place the executable and your `*.json` config files in the same directory.
2. Run the executable:
   - **Windows:** double-click `iLOHealthReportTool.exe` or run it from the command prompt
   - **Linux/Mac:** `./iLOHealthReportTool`
3. Wait until the console window closes — the reports are written next to the executable.

## Output Files Generated

For each config file (e.g. `servers.json`), the tool creates:

```
servers(19-12-2025).docx
servers(19-12-2025).pdf
logs/
└── log_dd-mm-YYYY_HH-MM-SS.txt
screenshots/
└── [timestamped screenshots]
```

## Key Features

- **Multi-config support** — processes all `*.json` files automatically
- **Dual-format reports** — DOCX + PDF for each config
- **Named outputs** — `ConfigName(DD-MM-YYYY).{docx|pdf}`
- **Headless operation** — no GUI required
- **Auto ChromeDriver** — downloads the matching version
- **UTF-8 logging** — Windows-compatible console output
- **Error recovery** — continues if one iLO fails

## Troubleshooting

**1. `ModuleNotFoundError`**

```bash
pip install -r requirements.txt
```

**2. LibreOffice / PDF issues** — "docx2pdf failed": install LibreOffice and restart.

**3. Chrome / ChromeDriver issues** — ensure Chrome is installed; the tool auto-downloads ChromeDriver via `webdriver-manager`.

**4. Permission issues** — run as administrator on Windows; ensure write permissions for `logs/` and `screenshots/`.

**5. SSL / certificate errors** — the tool includes an SSL bypass for iLO self-signed certs; check network connectivity to the iLO interfaces.

**6. "No JSON configuration files found"** — add at least one config file (e.g. `servers.json`) to the executable's folder.

### Build Issues

**PyInstaller not found:**

```bash
pip install pyinstaller
```

**Missing modules in executable:** use the provided `.spec` file with its `hiddenimports`, then rebuild with `pyinstaller iLOHealthReportTool.spec`.

**Large executable size (~200 MB):** normal due to ChromeDriver + Selenium + LibreOffice dependencies. Use `--onedir` mode for faster startup if needed.

**Antivirus false positives:** common with PyInstaller executables — add to your antivirus exclusions.

## Configuration Reference

### JSON Config Format

```json
[
  {
    "url": "IP_ADDRESS_OR_HOSTNAME",
    "username": "USERNAME",
    "password": "PASSWORD"
  }
]
```

## Supported iLO Versions

- **iLO 6** — primary target, fully tested
- **iLO 5** — may work with minor script adjustments

## Development Notes

- **Headless Chrome** at 67% zoom for consistent screenshots
- **Timestamp overlays** on all screenshots
- **6 health pages** captured per iLO: Overview, Health, Firmware, Power, Thermal, Performance
- **Robust error handling** — continues processing other configs/iLOs
- **Dynamic path resolution** — works as a script OR a packaged executable
- **Windows-optimized** — UTF-8 logging, charmap-codec safe
