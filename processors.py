#processors.py

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from datetime import datetime
import time
import os
import sys
from urllib.parse import urlparse

def get_screenshots_path():
    """Get the screenshots directory path, works for both script and exe"""
    if getattr(sys, 'frozen', False):
        # Running as compiled executable
        base_path = os.path.dirname(sys.executable)
    else:
        # Running as script
        base_path = os.path.dirname(os.path.abspath(__file__))
    
    return os.path.join(base_path, "screenshots")

def add_timestamp_overlay(driver, label=""):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    text = f"{label} {timestamp}"
    js = f"""
    let old = document.getElementById('ts');
    if (old) old.remove();
    let div = document.createElement('div');
    div.id = 'ts';
    div.innerText = '{text}';
    div.style.cssText = `
        position: fixed;
        bottom: 15px;
        right: 15px;
        background: rgba(0,0,0,0.8);
        color: #00FF00;
        font-size: 14px;
        font-family: monospace;
        padding: 5px 10px;
        border-radius: 5px;
        z-index: 999999;
    `;
    document.body.appendChild(div);
    """
    driver.execute_script(js)
    time.sleep(0.5)

def login_ilo6(driver, username, password):
    print("Attempting JavaScript login for iframe-based iLO 6...")
    time.sleep(5)  # Let page load

    js_script = f"""
    (async () => {{
        try {{
            const iframe = Array.from(document.querySelectorAll("iframe"))
                .find(f => f.src.includes("login.html"));

            if (!iframe) {{
                console.error("iframe not found");
                return;
            }}

            const iframeDoc = iframe.contentDocument || iframe.contentWindow?.document;

            if (!iframeDoc) {{
                console.error("Cannot access iframe document");
                return;
            }}

            const waitForInput = (selector, timeout = 5000) =>
                new Promise((resolve, reject) => {{
                    const start = Date.now();
                    const check = () => {{
                        const el = iframeDoc.querySelector(selector);
                        if (el) return resolve(el);
                        if (Date.now() - start > timeout) return reject("Timeout: " + selector);
                        requestAnimationFrame(check);
                    }};
                    check();
                }});

            const usernameInput = await waitForInput("#username");
            const passwordInput = await waitForInput("#password");

            usernameInput.value = "{username}";
            usernameInput.dispatchEvent(new Event('input', {{ bubbles: true }}));

            passwordInput.value = "{password}";
            passwordInput.dispatchEvent(new Event('input', {{ bubbles: true }}));

            const loginBtn = iframeDoc.querySelector("#login-form__submit");
            if (loginBtn) {{
                loginBtn.click();
                console.log("Login button clicked");
            }} else {{
                console.warn("Login button not found");
            }}
        }} catch (err) {{
            console.error("Login script error:", err);
        }}
    }})();
    """
    driver.execute_script(js_script)
    time.sleep(10)
    print("Login script executed")

def take_screenshot(driver, filename, description="", screenshots_dir=None):
    try:
        add_timestamp_overlay(driver, description)
        
        # Use provided screenshots_dir or get default path
        if screenshots_dir is None:
            screenshots_dir = get_screenshots_path()
        
        # Ensure screenshots directory exists
        os.makedirs(screenshots_dir, exist_ok=True)
        
        # Create full path for screenshot
        full_path = os.path.join(screenshots_dir, os.path.basename(filename))
        
        driver.save_screenshot(full_path)
        print(f"Screenshot saved: {full_path} - {description}")
        return full_path
    except Exception as e:
        print(f"Failed to take screenshot: {e}")
        return None

def wait_for_page_load(driver, timeout=10):
    """Wait for page to be ready"""
    try:
        WebDriverWait(driver, timeout).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        time.sleep(3)  # Additional wait for dynamic content
    except Exception as e:
        print(f"Page load wait timeout: {e}")

def navigate_to_health_pages(driver, base_url, screenshots_dir):
    screenshots = []
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    clean_url = urlparse(base_url).hostname.replace('.', '_')

    # Define the navigation scripts based on your working console commands
    navigation_steps = [
        {
            "name": "1_Information_iLO_Overview",
            "desc": "1. Information - iLO Overview",
            "script": """
                // This should be the default page after login
                console.log("Taking screenshot of iLO Overview (default page)");
                return true;
            """,
            "wait_time": 3
        },
        {
            "name": "2_System_Information_Health_Summary", 
            "desc": "2. System Information - Health Summary",
            "script": """
                let iframe = document.querySelector('iframe[name="appFrame"]');
                let tab = iframe?.contentDocument?.getElementById("tabset_sysInfo");
                if (tab) {
                    tab.dispatchEvent(new MouseEvent('click', { bubbles: true }));
                    console.log("Clicked System Information tab");
                    return true;
                }
                return false;
            """,
            "wait_time": 5
        },
        {
            "name": "3_Firmware_OS_Software_Installed_Firmware",
            "desc": "3. Firmware & OS Software - Installed Firmware", 
            "script": """
                let iframe = document.querySelector('iframe[name="appFrame"]');
                let tab = iframe?.contentDocument?.getElementById("tabset_firmware");
                if (tab) {
                    tab.dispatchEvent(new MouseEvent('click', { bubbles: true }));
                    console.log("Clicked Firmware tab");
                    return true;
                }
                return false;
            """,
            "wait_time": 5
        },
        {
            "name": "4_Power_Thermal_Server_Power",
            "desc": "4. Power & Thermal - Server Power",
            "script": """
                let iframe = document.querySelector('iframe[name="appFrame"]');
                let tab = iframe?.contentDocument?.getElementById("tabset_pwrMgmt");
                if (tab) {
                    tab.dispatchEvent(new MouseEvent('click', { bubbles: true }));
                    console.log("Clicked Power Management tab");
                    return true;
                }
                return false;
            """,
            "wait_time": 5
        },
        {
            "name": "5_Power_Thermal_Power",
            "desc": "5. Power & Thermal - Power",
            "script": """
                let iframe = document.querySelector('iframe[name="appFrame"]');
                let powerTab = iframe?.contentDocument?.getElementById("tab_pwr");
                if (powerTab) {
                    try {
                        powerTab.click();
                        console.log("Clicked Power tab");
                        // Fallback mechanism
                        setTimeout(() => {
                            const currentURL = iframe?.contentWindow?.location?.href;
                            if (currentURL && !currentURL.includes("info_system_power.html")) {
                                console.log("Fallback triggered - loading power page directly");
                                iframe?.contentWindow?.loadContent("info_system_power.html");
                            }
                        }, 2000);
                        return true;
                    } catch (e) {
                        console.log("Click failed, using fallback");
                        iframe?.contentWindow?.loadContent("info_system_power.html");
                        return true;
                    }
                }
                return false;
            """,
            "wait_time": 7
        },
        {
            "name": "6_Performance_Monitoring",
            "desc": "6. Performance – Monitoring",
            "script": """
                let iframe = document.querySelector('iframe[name="appFrame"]');
                if (iframe) {
                    let doc = iframe.contentDocument || iframe.contentWindow.document;
                    let performanceTab = doc.getElementById("tabset_IST");
                    if (performanceTab) {
                        performanceTab.click();
                        console.log("Clicked Performance tab");
                        // Fallback mechanism
                        setTimeout(() => {
                            const loadedURL = iframe?.contentWindow?.location?.href || "";
                            if (!loadedURL.includes("perf_monitor.html")) {
                                console.log("Fallback: manually loading Monitoring page");
                                iframe?.contentWindow?.loadContent("perf_monitor.html");
                            }
                        }, 2000);
                        return true;
                    } else {
                        console.log("Performance tab not found");
                    }
                }
                return false;
            """,
            "wait_time": 7
        }
    ]

    print(f"Starting navigation through {len(navigation_steps)} pages...")

    for step in navigation_steps:
        try:
            print(f"\nNavigating to: {step['desc']}")
            
            # Execute the navigation script
            if step['name'] != "1_Information_iLO_Overview":  # Skip script for first page (default)
                try:
                    result = driver.execute_script(step['script'])
                    if result:
                        print(f"Navigation script executed successfully for {step['desc']}")
                    else:
                        print(f"Navigation script returned false for {step['desc']}")
                except Exception as e:
                    print(f"Navigation script failed for {step['desc']}: {e}")
                    
            # Wait for page to load
            print(f"Waiting {step['wait_time']} seconds for page to load...")
            time.sleep(step['wait_time'])
            
            # Wait for page to be ready
            wait_for_page_load(driver)
            
            # Take screenshot
            filename = f"{clean_url}_{step['name']}_{timestamp}.png"
            screenshot_path = take_screenshot(driver, filename, step['desc'], screenshots_dir)
            
            if screenshot_path:
                screenshots.append((screenshot_path, step['desc']))
                print(f"Screenshot captured: {step['desc']}")
            else:
                print(f"Failed to capture screenshot: {step['desc']}")
                
        except Exception as e:
            print(f"Error processing {step['desc']}: {e}")
            
            # Take error screenshot
            error_filename = f"{clean_url}_error_{step['name']}_{timestamp}.png"
            error_path = take_screenshot(driver, error_filename, f"Error - {step['desc']}", screenshots_dir)
            if error_path:
                screenshots.append((error_path, f"Error - {step['desc']}"))

    print(f"\nNavigation completed. Total screenshots: {len(screenshots)}")
    return screenshots

def process_ilo6(driver, url, username, password, screenshots_dir=None):
    screenshots = []
    
    # Use provided screenshots_dir or get default path
    if screenshots_dir is None:
        screenshots_dir = get_screenshots_path()

    if not url.startswith("http"):
        url = f"https://{url}"

    print(f"\n--- Processing iLO: {url} ---")

    try:
        # Navigate to iLO interface
        print("Navigating to iLO interface...")
        driver.get(url)
        time.sleep(3)
        
        # Perform login
        print("Attempting login...")
        login_ilo6(driver, username, password)
        
        # Wait for login to complete
        print("Waiting for login to complete...")
        time.sleep(8)
        
        # Check if login was successful
        try:
            wait = WebDriverWait(driver, 15)
            # Look for the main application iframe
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'iframe[name="appFrame"]')))
            print("Login appears successful - appFrame iframe found")
        except Exception as e:
            print(f"Could not confirm login success: {e}")
            print("Proceeding anyway...")

        # Wait a bit more for the interface to fully load
        time.sleep(5)
        
        # Navigate through all health pages and take screenshots
        print("Starting screenshot capture process...")
        screenshots = navigate_to_health_pages(driver, url, screenshots_dir)

        # If no screenshots were captured, take a general screenshot for debugging
        if not screenshots:
            print("No specific screenshots captured, taking general screenshot...")
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            clean_url = url.replace('https://', '').replace('http://', '').replace('/', '_').replace(':', '_')
            screenshot_filename = f"{clean_url}_general_{timestamp}.png"
            screenshot_path = take_screenshot(driver, screenshot_filename, "General View - Post Login", screenshots_dir)
            if screenshot_path:
                screenshots.append((screenshot_path, "General View - Post Login"))

        print(f"Processing completed. Total screenshots: {len(screenshots)}")
        
    except Exception as e:
        print(f"Critical error during iLO processing: {e}")
        
        # Take error screenshot for debugging
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        clean_url = url.replace('https://', '').replace('http://', '').replace('/', '_').replace(':', '_')
        error_filename = f"{clean_url}_critical_error_{timestamp}.png"
        error_path = take_screenshot(driver, error_filename, f"Critical Error: {str(e)}", screenshots_dir)
        if error_path:
            screenshots.append((error_path, f"Critical Error: {str(e)}"))

    return screenshots