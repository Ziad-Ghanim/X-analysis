import requests  # Import requests module for HTTP requests
from requests.adapters import HTTPAdapter, Retry  # Import HTTPAdapter and Retry for request retries
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox, QFileDialog, QInputDialog,
    QHBoxLayout, QProgressBar, QTableWidget, QTableWidgetItem, QHeaderView, QMenu
)  # Import PyQt6 widgets for GUI construction
from PyQt6.QtCore import Qt, QThread, pyqtSignal  # Import PyQt6 core classes for threading and signals
import time  # Import time module for delays
import random  # Import random module for selecting user agents
import logging  # Import logging module for error and debug logging
import csv  # Import csv module for CSV file handling
from typing import List, Dict  # Import typing hints for better code readability
import json  # Import json module for JSON file handling

try:
    import pandas as pd  # Attempt to import pandas for Excel file handling
except ImportError:
    pd = None  # Set pandas to None if import fails

logger = logging.getLogger(__name__)  # Initialize logger for this module

# List of User Agents for simulating different browsers/devices
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36 Edg/123.0.0.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36 OPR/123.0.0.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Brave Chrome/123.0.0.0 Safari/537.36",
]

class HttpHeadersAnalyzerPage(QWidget):
    progress_updated = pyqtSignal(int, str)  # Signal to update progress with percentage and message

    def __init__(self, reports_page, dark_mode_signal=None):
        super().__init__()  # Call parent class (QWidget) constructor
        self.reports_page = reports_page  # Reference to Reports page for sending reports
        self.report_text = None  # Store generated report text
        self.is_dark_mode = False  # Track dark mode state (default: off)
        self.headers_data = []  # List to store headers data
        self.show_errors = False  # Toggle state between normal headers and HTTP errors
        if dark_mode_signal:  # If dark mode signal provided
            self.dark_mode_signal = dark_mode_signal  # Store signal
            self.dark_mode_signal.connect(self.update_style)  # Connect signal to style update
        self.init_ui()  # Initialize UI
        self.progress_updated.connect(self.update_progress_bar)  # Connect progress signal to update method

    def init_ui(self):
        """Initialize the user interface"""
        layout = QVBoxLayout()  # Main vertical layout

        # Title
        self.title_label = QLabel("📑 HTTP Headers Analyzer")  # Title with emoji
        self.update_title_style()  # Apply initial style
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # Center-align title
        layout.addWidget(self.title_label)  # Add title to layout

        # Form section for URL input
        form_layout = QVBoxLayout()  # Vertical layout for form
        self.url_input = QLineEdit()  # Text input for URL
        self.url_input.setPlaceholderText("Enter website URL (e.g., https://example.com)")  # Set placeholder
        self.url_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px; font-size: 14px;")  # Style input
        form_layout.addWidget(QLabel("Website URL:"))  # Add label
        form_layout.addWidget(self.url_input)  # Add URL input
        layout.addLayout(form_layout)  # Add form to main layout

        # Control buttons layout
        control_layout = QHBoxLayout()  # Horizontal layout for buttons
        self.analyze_button = QPushButton("🚀 Analyze HTTP Headers")  # Button to start analysis
        self.analyze_button.setStyleSheet("""
            background-color: #3498db; 
            color: white; 
            font-weight: bold; 
            padding: 8px; 
            border-radius: 4px;
        """)  # Style button
        self.analyze_button.clicked.connect(self.analyze_headers)  # Connect to analysis method
        self.analyze_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor
        control_layout.addWidget(self.analyze_button)  # Add button to layout

        self.toggle_mode_button = QPushButton("🔄 Toggle Mode (Headers)")  # Button to toggle display mode
        self.toggle_mode_button.setStyleSheet("""
            background-color: #e74c3c; 
            color: white; 
            font-weight: bold; 
            padding: 8px; 
            border-radius: 4px;
        """)  # Style button
        self.toggle_mode_button.setToolTip("Switch between Normal Headers and HTTP Errors")  # Add tooltip
        self.toggle_mode_button.clicked.connect(self.toggle_display_mode)  # Connect to toggle method
        self.toggle_mode_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor
        control_layout.addWidget(self.toggle_mode_button)  # Add button to layout

        self.refresh_button = QPushButton("⭮")  # Button to reset page
        self.refresh_button.setStyleSheet("""
            background-color: #95a5a6; 
            color: white; 
            font-size: 16px; 
            padding: 5px; 
            border-radius: 4px; 
            max-width: 40px;
        """)  # Style button
        self.refresh_button.setToolTip("Reset Page")  # Add tooltip
        self.refresh_button.clicked.connect(self.reset_page)  # Connect to reset method
        self.refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor
        control_layout.addWidget(self.refresh_button)  # Add button to layout

        layout.addLayout(control_layout)  # Add control layout to main layout

        # Progress label and bar
        self.progress_label = QLabel("Processing: 0%")  # Progress status label
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # Center-align label
        self.progress_label.setStyleSheet("color: #ffffff;" if self.is_dark_mode else "color: #2c3e50; font-size: 14px;")  # Initial style
        layout.addWidget(self.progress_label)  # Add label to layout

        self.progress_bar = QProgressBar()  # Progress bar widget
        self.progress_bar.setVisible(False)  # Hide initially
        self.update_progress_style()  # Apply initial style
        layout.addWidget(self.progress_bar)  # Add progress bar to layout

        # Headers table
        self.headers_table = QTableWidget()  # Table for displaying headers
        self.headers_table.setColumnCount(2)  # Set 2 columns
        self.headers_table.setHorizontalHeaderLabels(["Name", "Value"])  # Set column headers
        self.headers_table.setColumnWidth(0, 400)  # Set Name column width
        self.headers_table.setColumnWidth(1, 1100)  # Set Value column width
        self.update_table_style()  # Apply initial style
        layout.addWidget(self.headers_table)  # Add table to layout

        # Result area
        self.result_area = QTextEdit()  # Text area for detailed results
        self.result_area.setReadOnly(True)  # Make read-only
        self.update_result_area_style()  # Apply initial style
        layout.addWidget(self.result_area)  # Add to layout

        # Save and Send buttons
        button_layout = QHBoxLayout()  # Horizontal layout for buttons
        self.save_button = QPushButton("💾 Save As")  # Save button
        self.save_button.setStyleSheet("""
            background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;
        """)  # Style button
        self.save_button.setEnabled(False)  # Disable initially
        self.save_menu = QMenu(self)  # Create dropdown menu
        self.save_menu.addAction("Save as TXT", lambda: self.save_report("txt"))  # Add TXT option
        self.save_menu.addAction("Save as PDF", lambda: self.save_report("pdf"))  # Add PDF option
        self.save_menu.addAction("Save as JSON", lambda: self.save_report("json"))  # Add JSON option
        self.save_menu.addAction("Save as CSV", lambda: self.save_report("csv"))  # Add CSV option
        self.save_menu.addAction("Save as Excel", lambda: self.save_report("xlsx"))  # Add Excel option
        self.save_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor
        self.save_button.setMenu(self.save_menu)  # Attach menu
        button_layout.addWidget(self.save_button)  # Add to layout

        self.send_to_reports_button = QPushButton("📤 Send to Reports")  # Send button
        self.send_to_reports_button.setStyleSheet("""
            background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;
        """)  # Style button
        self.send_to_reports_button.clicked.connect(self.send_report_to_reports_page)  # Connect to send method
        self.send_to_reports_button.setEnabled(False)  # Disable initially
        self.send_to_reports_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor
        button_layout.addWidget(self.send_to_reports_button)  # Add to layout

        layout.addLayout(button_layout)  # Add button layout to main layout
        self.setLayout(layout)  # Set main layout

    def update_style(self, is_dark_mode: bool) -> None:
        """Update UI styles based on dark/light mode"""
        self.is_dark_mode = is_dark_mode  # Update dark mode flag
        self.update_title_style()  # Update title style
        self.update_table_style()  # Update table style
        self.update_result_area_style()  # Update result area style
        self.update_progress_style()  # Update progress style

    def update_title_style(self) -> None:
        """Update title label style"""
        self.title_label.setStyleSheet(
            "font-size: 24px; font-weight: bold; color: #ffffff;" if self.is_dark_mode else "font-size: 24px; font-weight: bold; color: #2c3e50;"
        )  # White in dark mode, dark gray in light mode

    def update_table_style(self) -> None:
        """Update headers table style"""
        self.headers_table.setStyleSheet("""
            QTableWidget { 
                border: 2px solid #bdc3c7; 
                border-radius: 8px; 
                font-size: 14px; 
                background-color: #2c3e50; 
                color: #ffffff; 
            }
            QHeaderView::section { 
                background-color: #1a1a1a; 
                color: #ffffff; 
                padding: 8px; 
                font-weight: bold; 
                border: 1px solid #bdc3c7;
                border-radius: 4px;
            }
        """ if self.is_dark_mode else """
            QTableWidget { 
                border: 2px solid #bdc3c7; 
                border-radius: 8px; 
                font-size: 14px; 
            }
            QHeaderView::section { 
                background-color: #3498db; 
                color: white; 
                padding: 8px; 
                font-weight: bold; 
                border: 1px solid #bdc3c7;
                border-radius: 4px;
            }
        """)  # Dark theme or light theme

    def update_result_area_style(self) -> None:
        """Update result area style"""
        self.result_area.setStyleSheet(
            "padding: 12px; border: 2px solid #bdc3c7; font-family: Consolas; background-color: #2c3e50; color: #ffffff; font-size: 14px; border-radius: 6px;"
            if self.is_dark_mode else
            "padding: 12px; border: 2px solid #ecf0f1; font-family: Consolas; font-size: 14px; border-radius: 6px;"
        )  # Dark theme or light theme

    def update_progress_style(self) -> None:
        """Update progress bar and label style"""
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                background-color: #f0f0f0;
                height: 22px;
                text-align: center;
                font-size: 12px;
            }
            QProgressBar::chunk {
                background-color: #2ecc71;
                border-radius: 6px;
                width: 12px;
                margin: 1px;
            }
        """ if not self.is_dark_mode else """
            QProgressBar {
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                background-color: #2c3e50;
                height: 22px;
                text-align: center;
                font-size: 12px;
            }
            QProgressBar::chunk {
                background-color: #2ecc71;
                border-radius: 6px;
                width: 12px;
                margin: 1px;
            }
        """)  # Light theme or dark theme
        self.progress_label.setStyleSheet("color: #ffffff;" if self.is_dark_mode else "color: #2c3e50; font-size: 14px;")  # White or dark gray

    def analyze_headers_async(self, url: str) -> List[Dict]:
        """Analyze HTTP headers asynchronously"""
        self.headers_data = []  # Clear previous headers data
        headers = {
            'User-Agent': random.choice(USER_AGENTS),  # Random user agent
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',  # Accept header
            'Accept-Language': 'en-US,en;q=0.5',  # Language preference
            'Accept-Encoding': 'gzip, deflate, br',  # Encoding preference
            'Connection': 'keep-alive',  # Keep connection alive
        }
        try:
            session = requests.Session()  # Create a session for requests
            retries = Retry(total=3, backoff_factor=0.1, status_forcelist=[500, 502, 503, 504])  # Configure retries
            session.mount('http://', HTTPAdapter(max_retries=retries))  # Mount retry adapter for HTTP
            session.mount('https://', HTTPAdapter(max_retries=retries))  # Mount retry adapter for HTTPS

            response = session.get(url, headers=headers, timeout=15, allow_redirects=True)  # Fetch URL
            response.raise_for_status()  # Raise exception for HTTP errors
            raw_headers = response.headers  # Get raw headers

            self.headers_data.append({"name": "Status", "value": f"{response.status_code} {response.reason}"})  # Add status
            for header_name, header_value in raw_headers.items():  # Add headers
                if header_name.lower() not in ['content-length', 'transfer-encoding']:  # Exclude specific headers
                    self.headers_data.append({"name": header_name, "value": header_value})

            # Analyze potential issues in headers
            issues = self.analyze_http_issues(response.status_code, raw_headers)
            if issues:  # Add issues to headers data
                self.headers_data.extend([{"name": f"Issue: {k}", "value": v} for k, v in issues.items()])

            self.progress_updated.emit(80, "Processing HTTP headers completed")  # Emit progress update
        except requests.RequestException as e:  # Handle request errors
            logger.error(f"Error fetching {url}: {str(e)}")  # Log error
            self.headers_data = [{"name": "Error", "value": str(e)}]  # Set error data
            self.progress_updated.emit(80, f"Error: {str(e)}")  # Emit error progress
        finally:
            session.close() if 'session' in locals() else None  # Close session if it exists
        return self.headers_data  # Return headers data

    def analyze_http_issues(self, status_code: int, headers: Dict) -> Dict:
        """Analyze potential issues in HTTP headers"""
        issues = {}  # Dictionary to store issues
        if status_code >= 400:  # Check for error status codes
            issues[f"HTTP Status {status_code}"] = "Potential error detected. Check server configuration."
            if status_code == 404:  # Specific 404 issue
                issues["404 Not Found"] = "Resource not found. Verify URL or server-side routing."
            elif status_code == 500:  # Specific 500 issue
                issues["500 Internal Server Error"] = "Server-side issue. Check logs or server configuration."
            elif status_code == 403:  # Specific 403 issue
                issues["403 Forbidden"] = "Access denied. Check permissions or security settings."
            elif status_code == 503:  # Specific 503 issue
                issues["503 Service Unavailable"] = "Server overloaded or down. Check server status."

        if "Cache-Control" not in headers or "no-store" in headers.get("Cache-Control", ""):  # Check caching
            issues["Cache-Control Issue"] = "Missing or restrictive Cache-Control header. Consider adding caching for performance."

        if "Content-Security-Policy" not in headers:  # Check security policy
            issues["Security Issue"] = "Missing Content-Security-Policy. Add for better security against XSS."

        if "Server" in headers and ("Apache" in headers["Server"] or "nginx" in headers["Server"]):  # Check server disclosure
            issues["Server Disclosure"] = "Server software disclosed. Consider obfuscating for security."

        return issues  # Return issues dictionary

    def update_progress_bar(self, value: int, text: str) -> None:
        """Update progress bar and label"""
        self.progress_bar.setValue(value)  # Set progress value
        self.progress_label.setText(text)  # Update label text
        from PyQt6.QtWidgets import QApplication  # Import QApplication locally
        QApplication.processEvents()  # Process GUI events

    def analyze_headers(self) -> None:
        """Initiate headers analysis"""
        url = self.url_input.text().strip()  # Get URL
        if not url:  # Check if URL is empty
            QMessageBox.warning(self, "Warning", "Please enter a website URL.")  # Show warning
            return
        if not url.startswith(('http://', 'https://')):  # Ensure URL has protocol
            url = f"https://{url}"
            self.url_input.setText(url)  # Update input with protocol

        self.progress_bar.setVisible(True)  # Show progress bar
        self.progress_bar.setValue(0)  # Reset progress
        self.analyze_button.setEnabled(False)  # Disable analyze button
        self.headers_table.clearContents()  # Clear table
        self.headers_table.setRowCount(0)  # Reset table rows
        self.result_area.clear()  # Clear result area
        logger.info(f"Starting HTTP headers analysis for {url}")  # Log start

        self.analyze_thread = QThread()  # Create analysis thread
        self.analyzer = HttpHeadersAnalyzer(self)  # Create analyzer object
        self.analyzer.moveToThread(self.analyze_thread)  # Move analyzer to thread
        self.analyze_thread.started.connect(lambda: self.analyzer.analyze(url))  # Connect thread start to analysis
        self.analyzer.finished.connect(self.analyze_thread.quit)  # Connect finish to thread quit
        self.analyzer.finished.connect(self.analyze_thread.deleteLater)  # Clean up thread
        self.analyzer.progress_updated.connect(self.update_progress_bar)  # Connect progress signal
        self.analyze_thread.finished.connect(self.finish_analysis)  # Connect thread finish to result display
        self.analyze_thread.start()  # Start thread

    def finish_analysis(self) -> None:
        """Finish analysis and prepare results"""
        total_headers = len(self.headers_data)  # Get total headers count
        self.progress_updated.emit(90, f"Preparing results: {total_headers} headers")  # Emit progress update
        self.display_results(total_headers)  # Display results

    def display_results(self, total_headers: int) -> None:
        """Display analysis results"""
        try:
            logger.info(f"Displaying {total_headers} HTTP headers")  # Log display start
            self.headers_table.setRowCount(total_headers)  # Set initial row count
            if self.show_errors:  # Display only errors if toggled
                error_data = [h for h in self.headers_data if h["name"].startswith("Issue:") or h["name"] == "Error"]  # Filter errors
                self.headers_table.setRowCount(len(error_data))  # Set row count for errors
                for row, header in enumerate(error_data):  # Populate table with errors
                    items = [header["name"], header["value"]]
                    for col, item in enumerate(items):
                        self.headers_table.setItem(row, col, QTableWidgetItem(str(item) if item else "N/A"))
            else:  # Display normal headers
                normal_headers = [h for h in self.headers_data if not h["name"].startswith("Issue:") and h["name"] != "Error"]  # Filter normal headers
                self.headers_table.setRowCount(len(normal_headers))  # Set row count for headers
                for row, header in enumerate(normal_headers):  # Populate table with headers
                    items = [header["name"], header["value"]]
                    for col, item in enumerate(items):
                        self.headers_table.setItem(row, col, QTableWidgetItem(str(item) if item else "N/A"))

            # Generate raw headers text
            raw_headers_text = "Raw Headers\n" + "=" * 60 + "\n"
            if self.show_errors:  # Show errors in result area
                raw_headers_text += "HTTP Errors and Issues Detected:\n"
                for header in self.headers_data:
                    if header["name"].startswith("Issue:") or header["name"] == "Error":
                        raw_headers_text += f"{header['name']}: {header['value']}\n"
            else:  # Show normal headers in result area
                raw_headers_text += f"HTTP/{self.headers_data[0]['value'].split(' ')[0]}\n"
                for header in self.headers_data:
                    if not header["name"].startswith("Issue:") and header["name"] != "Error":
                        raw_headers_text += f"{header['name']}: {header['value']}\n"
            raw_headers_text += "=" * 60 + "\n"

            # Generate report text
            self.report_text = (
                f"📑 HTTP Headers Overview for {self.url_input.text().strip()}\n"
                f"{'=' * 60}\n"
                f"Total Items Found: {total_headers}\n"
                f"{raw_headers_text}"
                f"\n💡 Recommendations:\n"
            )
            if self.show_errors:  # Recommendations for errors
                self.report_text += (
                    f"- Resolve detected HTTP errors or issues listed above.\n"
                    f"- Check server logs for more details on {self.headers_data[0]['value'].split(' ')[0]} if applicable.\n"
                )
            else:  # General recommendations
                self.report_text += (
                    f"- Check 'Cache-Control' for optimal caching settings.\n"
                    f"- Ensure 'Content-Type' matches the page content (e.g., text/html for HTML pages).\n"
                    f"- Verify 'Server' and 'X-Powered-By' for security and performance optimization.\n"
                    f"- If blocked by Cloudflare or WAF, consider adding more headers or using a proxy.\n"
                )

            self.result_area.setText(self.report_text)  # Display report text

            self.progress_updated.emit(100, f"Results displayed: {total_headers} headers")  # Emit completion
            self.progress_bar.setVisible(False)  # Hide progress bar
            self.analyze_button.setEnabled(True)  # Enable analyze button
            self.save_button.setEnabled(total_headers > 0)  # Enable save button if data exists
            self.send_to_reports_button.setEnabled(total_headers > 0)  # Enable send button if data exists
            logger.info("Results displayed successfully")  # Log success
        except Exception as e:  # Handle display errors
            logger.error(f"Error displaying results: {str(e)}")  # Log error
            self.show_error(f"Error displaying results: {str(e)}")  # Show error

    def show_error(self, message: str) -> None:
        """Display error message"""
        self.result_area.setText(f"❌ Error: {message}")  # Show error in result area
        self.progress_bar.setVisible(False)  # Hide progress bar
        self.progress_bar.setValue(0)  # Reset progress
        self.analyze_button.setEnabled(True)  # Enable analyze button
        logger.error(f"Error shown: {message}")  # Log error

    def save_report(self, format_type: str) -> None:
        """Save the report in specified format"""
        if not self.report_text:  # Check if there’s a report
            QMessageBox.warning(self, "Warning", "No report to save.")  # Show warning
            return

        file_types = {  # Define file types
            "txt": "Text Files (*.txt)",
            "pdf": "PDF Files (*.pdf)",
            "json": "JSON Files (*.json)",
            "csv": "CSV Files (*.csv)",
            "xlsx": "Excel Files (*.xlsx)"
        }
        file_path, _ = QFileDialog.getSaveFileName(self, "Save Report", "", file_types[format_type])  # Open save dialog
        if not file_path:  # Check if user canceled
            return

        try:
            if format_type == "txt":  # Save as TXT
                with open(file_path, "w", encoding="utf-8") as file:
                    file.write(self.report_text)  # Write report text
            elif format_type == "pdf":  # Save as PDF
                from fpdf import FPDF  # Import FPDF
                pdf = FPDF()  # Create PDF object
                pdf.add_page()  # Add page
                pdf.set_font("Arial", size=10)  # Set font
                pdf.multi_cell(0, 5, self.report_text.encode('latin-1', 'replace').decode('latin-1'))  # Write text
                pdf.output(file_path)  # Save PDF
            elif format_type == "json":  # Save as JSON
                data = [{"name": h["name"], "value": h["value"]} for h in self.headers_data]  # Prepare data
                with open(file_path, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=4)  # Write JSON
            elif format_type == "csv":  # Save as CSV
                data = [{"name": h["name"], "value": h["value"]} for h in self.headers_data]  # Prepare data
                with open(file_path, "w", newline='', encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=["name", "value"])  # Create CSV writer
                    writer.writeheader()  # Write header
                    writer.writerows(data)  # Write rows
            elif format_type == "xlsx":  # Save as Excel
                if pd is None:  # Check if pandas is available
                    raise ImportError("pandas and openpyxl are required for Excel export. Install them using 'pip install pandas openpyxl'.")
                data = [{"name": h["name"], "value": h["value"]} for h in self.headers_data]  # Prepare data
                df = pd.DataFrame(data)  # Create DataFrame
                df.to_excel(file_path, index=False)  # Save to Excel

            QMessageBox.information(self, "✅ Success", f"Report saved as {format_type.upper()}")  # Show success message
        except Exception as e:  # Handle save errors
            QMessageBox.critical(self, "❌ Error", f"Failed to save report as {format_type.upper()}: {str(e)}")  # Show error message

    def send_report_to_reports_page(self) -> None:
        """Send report to Reports page"""
        if not self.report_text:  # Check if there’s a report
            QMessageBox.warning(self, "Warning", "No report to send.")  # Show warning
            return
        report_name, ok = QInputDialog.getText(self, "Report Name", "Enter a name for this report:")  # Prompt for name
        if ok and report_name.strip() and self.reports_page:  # Check if input is valid
            self.reports_page.add_report(report_name.strip(), self.report_text)  # Send report
            QMessageBox.information(self, "✅ Success", "Report sent to Reports Page!")  # Show success message

    def reset_page(self) -> None:
        """Clear URL field and results area only"""
        self.url_input.clear()  # Clear URL input
        self.headers_table.clearContents()  # Clear table
        self.headers_table.setRowCount(0)  # Reset table rows
        self.result_area.clear()  # Clear result area
        logger.info("URL field and results cleared successfully.")  # Log reset

    def toggle_display_mode(self):
        """Toggle between displaying normal headers and HTTP errors"""
        self.show_errors = not self.show_errors  # Toggle mode
        self.toggle_mode_button.setText("🔄 Toggle Mode (Errors)" if self.show_errors else "🔄 Toggle Mode (Headers)")  # Update button text
        if self.headers_data:  # Redisplay results based on new mode
            self.display_results(len(self.headers_data))

class HttpHeadersAnalyzer(QThread):
    finished = pyqtSignal()  # Signal to indicate analysis completion
    progress_updated = pyqtSignal(int, str)  # Signal to update progress

    def __init__(self, parent):
        super().__init__()  # Call parent class (QThread) constructor
        self.parent = parent  # Store parent reference
        self.url = None  # Placeholder for URL

    def analyze(self, url: str) -> None:
        """Set URL and start analysis"""
        self.url = url  # Set URL
        self.run_analysis()  # Run analysis

    def run_analysis(self) -> None:
        """Execute analysis in thread"""
        self.parent.headers_data = self.parent.analyze_headers_async(self.url)  # Perform analysis
        self.finished.emit()  # Emit finished signal


if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    import sys

    # إنشاء تطبيق PyQt
    app = QApplication(sys.argv)

    # إنشاء نافذة HTTP Headers Analyzer (بدون ارتباط بصفحة التقارير أو إشارة الوضع الداكن لأغراض الاختبار)
    window = HttpHeadersAnalyzerPage(reports_page=None, dark_mode_signal=None)
    window.show()

    # تشغيل التطبيق
    sys.exit(app.exec())

