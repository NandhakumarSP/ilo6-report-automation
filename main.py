import time
import os
import json
import sys
import logging
import glob
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from docx import Document
from docx.shared import Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import RGBColor
from docx2pdf import convert

from processors import process_ilo6


def get_base_path():
    """Get the base path for the application, works for both script and exe"""
    if getattr(sys, 'frozen', False):
        # Running as compiled executable
        return os.path.dirname(sys.executable)
    else:
        # Running as script
        return os.path.dirname(os.path.abspath(__file__))


def setup_directories():
    """Setup required directories in the working directory"""
    base_path = get_base_path()
    
    # Create directories
    logs_dir = os.path.join(base_path, "logs")
    screenshots_dir = os.path.join(base_path, "screenshots")
    
    os.makedirs(logs_dir, exist_ok=True)
    os.makedirs(screenshots_dir, exist_ok=True)
    
    return base_path, logs_dir, screenshots_dir


def setup_logging(logs_dir):
    """Setup logging to both file and console - UTF-8 safe"""
    log_ts = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")
    log_file_path = os.path.join(logs_dir, f"log_{log_ts}.txt")
    
    # Configure logging to both file and console with UTF-8 encoding
    class Tee:
        def __init__(self, stream, logfile):
            self.stream = stream
            self.logfile = logfile
        def write(self, msg):
            try:
                self.stream.write(msg)
                self.stream.flush()
                self.logfile.write(msg)
                self.logfile.flush()
            except UnicodeEncodeError:
                # Fallback for Windows charmap codec
                ascii_msg = msg.encode('ascii', 'replace').decode('ascii')
                self.stream.write(ascii_msg)
                self.logfile.write(ascii_msg)
        def flush(self):
            try:
                self.stream.flush()
                self.logfile.flush()
            except:
                pass

    # Open log file with UTF-8 encoding
    log_file = open(log_file_path, "a", encoding='utf-8', errors='replace')
    sys.stdout = Tee(sys.stdout, log_file)
    sys.stderr = Tee(sys.stderr, log_file)
    
    return log_file


def setup_browser():
    chrome_options = Options()
    
    # Essential options for iLO compatibility
    chrome_options.add_argument("--ignore-certificate-errors")
    chrome_options.add_argument("--ignore-ssl-errors")
    chrome_options.add_argument("--ignore-certificate-errors-spki-policy")
    chrome_options.add_argument("--ignore-certificate-errors-ssl-policy")
    chrome_options.add_argument("--allow-running-insecure-content")
    chrome_options.add_argument("--disable-web-security")
    chrome_options.add_argument("--disable-features=VizDisplayCompositor")
    
    # Performance and stability options
    chrome_options.add_argument("--start-maximized")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_argument("--disable-notifications")
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--disable-software-rasterizer")
    
    # Reduce logging
    chrome_options.add_argument("--log-level=3")
    chrome_options.add_argument("--disable-logging")
    chrome_options.add_argument("--silent")

    # ZOOM SETTING - Set default zoom level to 67%
    chrome_options.add_argument("--force-device-scale-factor=0.67")
    chrome_options.add_argument("--high-dpi-support=0.67")

    # Headless mode for faster, non-GUI execution
    chrome_options.add_argument("--headless=new")
    
    # User agent to avoid detection
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    # Experimental options
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    chrome_options.add_experimental_option("prefs", {
        "profile.default_content_setting_values.notifications": 2,
        "profile.default_content_settings.popups": 0,
        "profile.default_zoom_level": -0.5849625
    })

    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)

        # Execute script to avoid detection
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        return driver
    except Exception as e:
        print(f"Failed to setup browser: {e}")
        raise


def generate_docx(report_data, filename):
    """Generate DOCX report"""
    try:
        doc = Document()
        
        title = doc.add_heading("ILO Daily Checklist Report", 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title.runs[0].font.color.rgb = RGBColor(0, 0, 0)  # Black

        def add_paragraph(text, style=None):
            p = doc.add_paragraph(text, style=style)
            for run in p.runs:
                run.font.color.rgb = RGBColor(0, 0, 0)
            return p

        def add_heading(text, level):
            h = doc.add_heading(text, level=level)
            for run in h.runs:
                run.font.color.rgb = RGBColor(0, 0, 0)
            return h

        add_paragraph(f"Report Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        for entry_num, entry in enumerate(report_data, 1):
            add_heading(f"{entry_num}. iLO Interface: {entry['url']}", level=1)

            if entry["screenshots"]:
                add_paragraph(f"Screenshots captured: {len(entry['screenshots'])}")

                for screenshot_path, desc in entry["screenshots"]:
                    add_heading(desc, level=2)

                    if os.path.exists(screenshot_path):
                        try:
                            doc.add_picture(screenshot_path, width=Inches(6.5), height=Inches(3))
                            add_paragraph("")
                        except Exception as e:
                            add_paragraph(f"Failed to add screenshot: {e}")
                            add_paragraph(f"Screenshot path: {screenshot_path}")
                    else:
                        add_paragraph(f"Screenshot file missing: {screenshot_path}")

            else:
                add_paragraph("No screenshots were captured for this iLO interface.")
                add_paragraph("This may indicate login issues or navigation problems.")

            if entry_num < len(report_data):
                doc.add_page_break()

        doc.save(filename)
        print(f"Generated DOCX report: {os.path.basename(filename)}")
        return True

    except Exception as e:
        print(f"Failed to generate DOCX report: {e}")
        return False


def convert_docx_to_pdf(docx_path, pdf_path):
    """Convert DOCX to PDF using docx2pdf"""
    try:
        # Check if docx file exists
        if not os.path.exists(docx_path):
            print(f"DOCX file not found: {docx_path}")
            return False
        
        # Convert to PDF
        convert(docx_path, pdf_path)
        
        # Verify PDF was created
        if os.path.exists(pdf_path):
            print(f"Converted to PDF: {os.path.basename(pdf_path)}")
            return True
        else:
            print(f"PDF conversion failed - file not created: {pdf_path}")
            return False
            
    except Exception as e:
        print(f"Failed to convert DOCX to PDF: {e}")
        print("Note: Ensure LibreOffice is installed on Windows for docx2pdf conversion")
        return False


def get_config_files(base_path):
    """Scan for all *.json files in base_path"""
    json_pattern = os.path.join(base_path, "*.json")
    config_files = glob.glob(json_pattern)
    
    if not config_files:
        print("No JSON configuration files found in the working directory!")
        print("Please place files like Project1.json, Project2.json, etc. in the same folder as main.py")
        return []
    
    print(f"Found {len(config_files)} JSON configuration files:")
    for config_file in config_files:
        print(f"  - {os.path.basename(config_file)}")
    
    return config_files


def validate_config_file(config_file_path):
    """Validate a single JSON config file"""
    try:
        with open(config_file_path, "r") as f:
            ilo_sites = json.load(f)
    except FileNotFoundError:
        print(f"Error: Config file not found: {config_file_path}")
        return None
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in {config_file_path}: {e}")
        return None

    if not ilo_sites:
        print(f"No iLO sites configured in {config_file_path}")
        return None

    valid_sites = []
    for i, site in enumerate(ilo_sites):
        url = site.get("url", "").strip()
        username = site.get("username", "").strip()
        password = site.get("password", "").strip()

        if not all([url, username, password]):
            print(f"Skipping site {i+1} in {config_file_path} with missing credentials: {site}")
            continue
        
        valid_sites.append({
            "url": url,
            "username": username,
            "password": password
        })

    if not valid_sites:
        print(f"No valid iLO sites found in {config_file_path}")
        return None

    print(f"Loaded {len(valid_sites)} valid iLO site(s) from {os.path.basename(config_file_path)}")
    return valid_sites


def main():
    print("=" * 60)
    print("Starting iLO 6 Health Monitor - Multi-Config Mode")
    print("=" * 60)

    # Setup directories and paths
    base_path, logs_dir, screenshots_dir = setup_directories()
    print(f"Working directory: {base_path}")
    print(f"Logs directory: {logs_dir}")
    print(f"Screenshots directory: {screenshots_dir}")
    
    # Setup logging
    log_file = setup_logging(logs_dir)
    
    try:
        # Find all JSON config files
        config_files = get_config_files(base_path)
        if not config_files:
            return

        date_str = datetime.now().strftime("%d-%m-%Y")
        total_projects_processed = 0

        # Process each config file
        for config_file_path in config_files:
            config_name = os.path.splitext(os.path.basename(config_file_path))[0]
            print(f"\n{'='*80}")
            print(f"PROCESSING PROJECT: {config_name}")
            print(f"{'='*80}")

            # Validate this config file
            ilo_sites = validate_config_file(config_file_path)
            if not ilo_sites:
                print(f"Skipping {config_file_path} - no valid sites")
                continue

            report_data = []
            successful_processes = 0
            failed_processes = 0

            # Process all iLO sites in this config
            for site_num, site in enumerate(ilo_sites, 1):
                url = site["url"]
                username = site["username"]
                password = site["password"]

                print(f"\nProcessing iLO {site_num}/{len(ilo_sites)}: {url}")
                print("-" * 60)

                driver = None
                try:
                    print("Setting up browser...")
                    driver = setup_browser()
                    
                    print("Processing iLO interface...")
                    screenshots = process_ilo6(driver, url, username, password, screenshots_dir)

                    site_result = {
                        "url": url,
                        "screenshots": screenshots,
                        "processed_at": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    }
                    report_data.append(site_result)

                    if screenshots:
                        successful_processes += 1
                        print(f"[SUCCESS] {url} - {len(screenshots)} screenshots captured")
                    else:
                        failed_processes += 1
                        print(f"[WARNING] {url} - no screenshots captured")

                except Exception as e:
                    print(f"[ERROR] Critical error processing {url}: {str(e)}")
                    failed_processes += 1
                    
                    site_result = {
                        "url": url,
                        "screenshots": [],
                        "error": str(e),
                        "processed_at": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    }
                    report_data.append(site_result)

                finally:
                    if driver:
                        try:
                            driver.quit()
                            print("Browser closed")
                        except:
                            pass

                if site_num < len(ilo_sites):
                    print("Waiting 5 seconds before next interface...")
                    time.sleep(5)

            # Generate reports for this config
            print(f"\n{'='*60}")
            print(f"PROJECT SUMMARY: {config_name}")
            print(f"{'='*60}")
            print(f"Total interfaces: {len(ilo_sites)}")
            print(f"Successfully processed: {successful_processes}")
            print(f"Failed to process: {failed_processes}")

            if report_data:
                # Generate filenames
                docx_filename = os.path.join(base_path, f"{config_name}({date_str}).docx")
                pdf_filename = os.path.join(base_path, f"{config_name}({date_str}).pdf")
                
                print(f"\nGenerating reports for {config_name}:")
                print(f"  DOCX: {os.path.basename(docx_filename)}")
                print(f"  PDF:  {os.path.basename(pdf_filename)}")
                
                # Generate DOCX report
                docx_success = generate_docx(report_data, docx_filename)
                
                # Convert DOCX to PDF
                pdf_success = False
                if docx_success:
                    print("Converting DOCX to PDF...")
                    pdf_success = convert_docx_to_pdf(docx_filename, pdf_filename)
                
                total_screenshots = sum(len(entry["screenshots"]) for entry in report_data)
                print(f"Total screenshots: {total_screenshots}")
                status = "COMPLETED" if docx_success and pdf_success else "PARTIAL"
                print(f"Reports: {status}")
            else:
                print("No data collected for report generation.")

            total_projects_processed += 1

        print(f"\n{'='*80}")
        print(f"ALL PROJECTS COMPLETED")
        print(f"{'='*80}")
        print(f"Total projects processed: {total_projects_processed}")
        print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    finally:
        # Close log file safely
        if 'log_file' in locals():
            try:
                sys.stdout = sys.__stdout__
                sys.stderr = sys.__stderr__
                log_file.close()
                print("Log file closed safely")
            except Exception as e:
                print(f"Error closing log file: {e}")


if __name__ == "__main__":
    main()
