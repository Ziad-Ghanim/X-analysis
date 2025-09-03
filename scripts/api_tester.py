import json  # Import json module for JSON data handling
import requests  # Import requests module for HTTP requests
from google.oauth2 import service_account  # Import Google OAuth2 for service account authentication
from google.auth.transport.requests import Request  # Import Request for Google auth transport
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox, QFileDialog, QInputDialog,
    QHBoxLayout, QProgressBar, QTableWidget, QTableWidgetItem, QHeaderView, QMenu, QComboBox, QGroupBox, QFormLayout
)  # Import PyQt6 widgets for GUI construction
from PyQt6.QtCore import Qt, QThread, pyqtSignal  # Import PyQt6 core classes for threading and signals
import time  # Import time module for measuring response times
import logging  # Import logging module for error and debug logging
import sys  # Import sys module for system-specific parameters
import csv  # Import csv module for CSV file handling
from typing import Dict, Any, Optional  # Import typing for type hints
from PyQt6.QtWidgets import QApplication  # Import QApplication for running the Qt app

try:
    import pandas as pd  # Attempt to import pandas for Excel file handling
except ImportError:
    pd = None  # Set pandas to None if import fails

# Initialize logger for this module
logger = logging.getLogger(__name__)

# Main widget class for testing APIs
class ApiTesterPage(QWidget):
    """Class for an API testing interface using PyQt6."""
    progress_updated = pyqtSignal(int, str)  # Signal to update progress with percentage and message

    def __init__(self, reports_page, dark_mode_signal=None):
        super().__init__()  # Call parent class (QWidget) constructor
        self.reports_page = reports_page  # Reference to the Reports page for sending reports
        self.report_text = None  # Store the generated report text
        self.is_dark_mode = False  # Track dark mode state (default: off)
        self.api_results = []  # List to store API test results
        if dark_mode_signal:  # If dark mode signal is provided
            self.dark_mode_signal = dark_mode_signal  # Store the signal
            self.dark_mode_signal.connect(self.update_style)  # Connect signal to style update method
        self.init_ui()  # Initialize the UI
        self.progress_updated.connect(self.update_progress_bar)  # Connect progress signal to update method

    def init_ui(self):
        """Initialize the user interface with advanced options for API testing."""
        layout = QVBoxLayout()  # Main vertical layout

        # Page title
        self.title_label = QLabel("🌐 API Tester")  # Create title with emoji
        self.update_title_style()  # Apply initial style to title
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # Center-align the title
        layout.addWidget(self.title_label)  # Add title to layout

        # Input section
        input_group = QGroupBox("API Request Settings")  # Group box for input settings
        input_layout = QFormLayout()  # Form layout for structured input fields

        # URL input field
        self.url_input = QLineEdit()  # Text input for API URL
        self.url_input.setPlaceholderText("Enter API URL (e.g., https://api.example.com/endpoint)")  # Set placeholder text
        self.url_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px; font-size: 14px;")  # Style the input
        input_layout.addRow(QLabel("API URL:"), self.url_input)  # Add labeled input to form

        # HTTP method selection
        self.method_combo = QComboBox()  # Dropdown for selecting HTTP method
        self.method_combo.addItems(["GET", "POST", "PUT", "DELETE"])  # Add method options
        self.method_combo.setStyleSheet("padding: 8px; font-size: 14px;")  # Style the dropdown
        input_layout.addRow(QLabel("HTTP Method:"), self.method_combo)  # Add labeled dropdown to form

        # Request body/parameters input field
        self.body_input = QLineEdit()  # Text input for request body or parameters
        self.body_input.setPlaceholderText("Enter request body or parameters as JSON (e.g., {\"key\": \"value\"})")  # Set placeholder text
        self.body_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px; font-size: 14px;")  # Style the input
        input_layout.addRow(QLabel("Request Body/Params (JSON):"), self.body_input)  # Add labeled input to form

        # Headers input field
        self.headers_input = QLineEdit()  # Text input for request headers
        self.headers_input.setPlaceholderText("Enter headers as JSON (e.g., {\"Authorization\": \"Bearer token\"})")  # Set placeholder text
        self.headers_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px; font-size: 14px;")  # Style the input
        input_layout.addRow(QLabel("Headers (JSON):"), self.headers_input)  # Add labeled input to form

        input_group.setLayout(input_layout)  # Set form layout for input group
        layout.addWidget(input_group)  # Add input group to main layout

        # Control buttons layout
        control_layout = QHBoxLayout()  # Horizontal layout for control buttons
        self.test_button = QPushButton("🚀 Test API")  # Button to start API test
        self.test_button.setStyleSheet("""
            background-color: #3498db; 
            color: white; 
            font-weight: bold; 
            padding: 8px; 
            border-radius: 4px;
        """)  # Style the button
        self.test_button.clicked.connect(self.test_api)  # Connect to test method
        self.test_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor on hover
        control_layout.addWidget(self.test_button)  # Add button to layout

        self.refresh_button = QPushButton("⭮")  # Button to reset the page
        self.refresh_button.setStyleSheet("""
            background-color: #95a5a6; 
            color: white; 
            font-size: 16px; 
            padding: 5px; 
            border-radius: 4px; 
            max-width: 40px;
        """)  # Style the button
        self.refresh_button.setToolTip("Reset Page")  # Add tooltip
        self.refresh_button.clicked.connect(self.reset_page)  # Connect to reset method
        self.refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor on hover
        control_layout.addWidget(self.refresh_button)  # Add button to layout

        layout.addLayout(control_layout)  # Add control layout to main layout

        # Progress label
        self.progress_label = QLabel("Progress: Waiting for test")  # Label to show progress status
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # Center-align the label
        self.progress_label.setStyleSheet("color: #ffffff;" if self.is_dark_mode else "color: #2c3e50; font-size: 14px;")  # Style the label
        layout.addWidget(self.progress_label)  # Add label to layout

        # Progress bar
        self.progress_bar = QProgressBar()  # Progress bar widget
        self.progress_bar.setVisible(False)  # Hide initially
        self.update_progress_style()  # Apply initial style to progress bar
        layout.addWidget(self.progress_bar)  # Add progress bar to layout

        # Results table
        self.results_table = QTableWidget()  # Table to display API test results
        self.results_table.setColumnCount(5)  # Set number of columns
        self.results_table.setHorizontalHeaderLabels(
            ["Status Code", "Response Time (s)", "Content Type", "Size (KB)", "Sample Data"]
        )  # Set column headers
        self.results_table.setColumnWidth(0, 200)  # Set column widths
        self.results_table.setColumnWidth(1, 250)
        self.results_table.setColumnWidth(2, 300)
        self.results_table.setColumnWidth(3, 200)
        self.results_table.setColumnWidth(4, 400)
        self.update_table_style()  # Apply initial style to table
        layout.addWidget(self.results_table)  # Add table to layout

        # Result text area
        self.result_area = QTextEdit()  # Text edit for displaying full results
        self.result_area.setReadOnly(True)  # Make it read-only
        self.update_result_area_style()  # Apply initial style to result area
        layout.addWidget(self.result_area)  # Add result area to layout

        # Save and send buttons layout
        button_layout = QHBoxLayout()  # Horizontal layout for save/send buttons
        self.save_button = QPushButton("💾 Save As")  # Button to save the report
        self.save_button.setStyleSheet("""
             background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;
        """)  # Style the button
        self.save_button.setEnabled(False)  # Disable initially
        self.save_menu = QMenu(self)  # Create dropdown menu for save options
        self.save_menu.addAction("Save as TXT", lambda: self.save_report("txt"))  # Add TXT save option
        self.save_menu.addAction("Save as PDF", lambda: self.save_report("pdf"))  # Add PDF save option
        self.save_menu.addAction("Save as JSON", lambda: self.save_report("json"))  # Add JSON save option
        self.save_menu.addAction("Save as CSV", lambda: self.save_report("csv"))  # Add CSV save option
        self.save_menu.addAction("Save as Excel", lambda: self.save_report("xlsx"))  # Add Excel save option
        self.save_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor on hover
        self.save_button.setMenu(self.save_menu)  # Attach menu to button
        button_layout.addWidget(self.save_button)  # Add button to layout

        self.send_to_reports_button = QPushButton("📤 Send to Reports")  # Button to send report to Reports page
        self.send_to_reports_button.setStyleSheet("""
             background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;
        """)  # Style the button
        self.send_to_reports_button.clicked.connect(self.send_report_to_reports_page)  # Connect to send method
        self.send_to_reports_button.setEnabled(False)  # Disable initially
        self.send_to_reports_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor on hover
        button_layout.addWidget(self.send_to_reports_button)  # Add button to layout

        layout.addLayout(button_layout)  # Add button layout to main layout
        self.setLayout(layout)  # Set the main layout for the widget

    def update_style(self, is_dark_mode: bool) -> None:
        """Update display styles based on dark/light mode."""
        self.is_dark_mode = is_dark_mode  # Update dark mode flag
        self.update_title_style()  # Update title style
        self.update_table_style()  # Update table style
        self.update_result_area_style()  # Update result area style
        self.update_progress_style()  # Update progress bar style

    def update_title_style(self) -> None:
        """Update the style of the page title."""
        self.title_label.setStyleSheet(
            "font-size: 24px; font-weight: bold; color: #ffffff;" if self.is_dark_mode else
            "font-size: 24px; font-weight: bold; color: #2c3e50;"  # White in dark mode, dark gray in light mode
        )

    def update_table_style(self) -> None:
        """Update the style of the results table."""
        self.results_table.setStyleSheet("""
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
        """)  # Dark theme for dark mode, light theme for light mode

    def update_result_area_style(self) -> None:
        """Update the style of the results text area."""
        self.result_area.setStyleSheet(
            "padding: 12px; border: 2px solid #bdc3c7; font-family: Consolas; background-color: #2c3e50; color: #ffffff; font-size: 14px; border-radius: 6px;"
            if self.is_dark_mode else
            "padding: 12px; border: 2px solid #ecf0f1; font-family: Consolas; font-size: 14px; border-radius: 6px;"
        )  # Dark background in dark mode, light in light mode

    def update_progress_style(self) -> None:
        """Update the style of the progress bar."""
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
        """)  # Light background in light mode, dark in dark mode
        self.progress_label.setStyleSheet("color: #ffffff;" if self.is_dark_mode else "color: #2c3e50; font-size: 14px;")  # White in dark mode, dark gray in light mode

    def update_progress_bar(self, value: int, text: str) -> None:
        """Update the progress bar and status text."""
        self.progress_bar.setValue(value)  # Set progress bar value
        self.progress_label.setText(text)  # Update progress label text
        QApplication.processEvents()  # Process GUI events to update UI

    def test_api(self) -> None:
        """Test the API in a separate thread with support for all HTTP methods."""
        url = self.url_input.text().strip()  # Get URL from input
        body_str = self.body_input.text().strip()  # Get body/parameters from input
        headers_str = self.headers_input.text().strip()  # Get headers from input
        method = self.method_combo.currentText()  # Get selected HTTP method

        if not url:  # Check if URL is empty
            QMessageBox.warning(self, "Warning", "Please enter an API URL.")  # Show warning
            return
        if not url.startswith(('http://', 'https://')):  # Ensure URL has protocol
            url = f"https://{url}"
            self.url_input.setText(url)

        # Parse request body
        body = {}
        if body_str:  # If body input is provided
            try:
                body = json.loads(body_str)  # Parse JSON body
            except json.JSONDecodeError:  # Handle invalid JSON
                QMessageBox.warning(self, "Warning", "Invalid JSON format in request body.")  # Show warning
                return

        # Parse headers
        headers = {}
        if headers_str:  # If headers input is provided
            try:
                headers = json.loads(headers_str)  # Parse JSON headers
            except json.JSONDecodeError:  # Handle invalid JSON
                QMessageBox.warning(self, "Warning", "Invalid JSON format in headers.")  # Show warning
                return

        # Add Google API authentication if applicable
        if "googleapis" in url.lower():  # Check if URL is a Google API
            try:
                credentials = service_account.Credentials.from_service_account_file(
                    "path/to/your/credentials.json",
                    scopes=["https://www.googleapis.com/auth/webmasters"]
                )  # Load Google service account credentials
                credentials.refresh(Request())  # Refresh credentials
                headers["Authorization"] = f"Bearer {credentials.token}"  # Add auth token to headers
            except Exception as e:  # Handle authentication errors
                QMessageBox.warning(self, "Warning", f"Failed to authenticate with Google API: {str(e)}")  # Show warning
                return

        self.progress_bar.setVisible(True)  # Show progress bar
        self.progress_bar.setValue(0)  # Reset progress
        self.test_button.setEnabled(False)  # Disable test button
        self.results_table.clearContents()  # Clear table
        self.results_table.setRowCount(0)  # Reset table rows
        self.result_area.clear()  # Clear result area
        logger.info(f"Starting API test for {url} with method {method}")  # Log start of test

        # Use a separate thread for API testing
        self.test_thread = QThread()  # Create a thread
        self.tester = ApiTesterThread(url, method, body, headers)  # Create tester instance
        self.tester.moveToThread(self.test_thread)  # Move tester to thread
        self.test_thread.started.connect(self.tester.run)  # Connect start signal to run method
        self.tester.finished.connect(self.test_thread.quit)  # Connect finish signal to quit thread
        self.tester.finished.connect(self.test_thread.deleteLater)  # Clean up thread
        self.tester.result.connect(self.display_results)  # Connect result signal to display method
        self.tester.error.connect(self.show_error)  # Connect error signal to error method
        self.tester.progress.connect(self.update_progress_bar)  # Connect progress signal to update method
        self.test_thread.start()  # Start the thread

    def display_results(self, result: Dict[str, Any]) -> None:
        """Display the API test results."""
        self.api_results = [result]  # Store result in list
        self.results_table.setRowCount(1)  # Set table to one row
        items = [
            str(result["status_code"]),  # Status code
            f"{result['response_time']:.2f}",  # Response time formatted to 2 decimals
            result["content_type"],  # Content type
            f"{result['size']:.2f}",  # Size in KB formatted to 2 decimals
            str(result["sample_data"])[:100]  # Truncated sample data
        ]
        for col, item in enumerate(items):  # Populate table
            self.results_table.setItem(0, col, QTableWidgetItem(item))

        self.report_text = (  # Generate report text
            f"🌐 API Test Report for {self.url_input.text().strip()}\n{'=' * 60}\n"
            f"Method: {self.method_combo.currentText()}\n"
            f"Status Code: {result['status_code']}\n"
            f"Response Time: {result['response_time']:.2f} seconds\n"
            f"Content Type: {result['content_type']}\n"
            f"Response Size: {result['size']:.2f} KB\n"
            f"Sample Data: {result['sample_data']}\n"
            f"\n💡 Recommendations:\n"
            f"- Check if response time is acceptable (< 2s is ideal).\n"
            f"- Ensure status code is 200 or 201 for successful requests.\n"
        )
        self.result_area.setText(self.report_text)  # Display report in text area

        self.progress_bar.setVisible(False)  # Hide progress bar
        self.test_button.setEnabled(True)  # Re-enable test button
        self.save_button.setEnabled(True)  # Enable save button
        self.send_to_reports_button.setEnabled(True)  # Enable send button
        logger.info("API test results displayed successfully")  # Log success

    def show_error(self, message: str) -> None:
        """Display an error message."""
        self.result_area.setText(f"❌ Error: {message}")  # Show error in result area
        self.progress_bar.setVisible(False)  # Hide progress bar
        self.test_button.setEnabled(True)  # Re-enable test button
        logger.error(f"Error shown: {message}")  # Log error

    def save_report(self, format_type: str) -> None:
        """Save the report in the specified format."""
        if not self.report_text:  # Check if there’s a report to save
            QMessageBox.warning(self, "Warning", "No report to save.")  # Show warning
            return

        file_types = {  # Define file types for save dialog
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
                    file.write(self.report_text)
            elif format_type == "pdf":  # Save as PDF
                from fpdf import FPDF
                pdf = FPDF()  # Create PDF object
                pdf.add_page()  # Add a page
                pdf.set_font("Arial", size=10)  # Set font
                pdf.multi_cell(0, 5, self.report_text.encode('latin-1', 'replace').decode('latin-1'))  # Write text, handling encoding
                pdf.output(file_path)  # Save PDF
            elif format_type == "json":  # Save as JSON
                data = self.api_results[0]  # Get first result
                with open(file_path, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=4)  # Write JSON
            elif format_type == "csv":  # Save as CSV
                data = self.api_results[0]  # Get first result
                with open(file_path, "w", newline='', encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=["status_code", "response_time", "content_type", "size",
                                                              "sample_data"])  # Create CSV writer
                    writer.writeheader()  # Write header
                    writer.writerow(data)  # Write row
            elif format_type == "xlsx":  # Save as Excel
                if pd is None:  # Check if pandas is available
                    raise ImportError("pandas and openpyxl are required for Excel export.")
                df = pd.DataFrame(self.api_results)  # Create DataFrame
                df.to_excel(file_path, index=False)  # Save to Excel

            QMessageBox.information(self, "✅ Success", f"Report saved as {format_type.upper()}.")  # Show success message
        except Exception as e:  # Handle save errors
            QMessageBox.critical(self, "❌ Error", f"Failed to save report as {format_type.upper()}: {str(e)}")  # Show error message

    def send_report_to_reports_page(self) -> None:
        """Send the report to the Reports page."""
        if not self.report_text:  # Check if there’s a report to send
            QMessageBox.warning(self, "Warning", "No report to send.")  # Show warning
            return
        report_name, ok = QInputDialog.getText(self, "Report Name", "Enter a name for this report:")  # Prompt for report name
        if ok and report_name.strip() and self.reports_page:  # Check if input is valid and reports_page exists
            self.reports_page.add_report(report_name.strip(), self.report_text)  # Add report to Reports page
            QMessageBox.information(self, "✅ Success", "Report sent to Reports Page!")  # Show success message

    def reset_page(self) -> None:
        """Reset the page to its initial state."""
        self.url_input.clear()  # Clear URL input
        self.body_input.clear()  # Clear body input
        self.headers_input.clear()  # Clear headers input
        self.method_combo.setCurrentIndex(0)  # Reset method to GET
        self.results_table.clearContents()  # Clear table contents
        self.results_table.setRowCount(0)  # Reset table rows
        self.result_area.clear()  # Clear result area
        self.progress_bar.setVisible(False)  # Hide progress bar
        self.progress_bar.setValue(0)  # Reset progress
        self.test_button.setEnabled(True)  # Re-enable test button
        self.save_button.setEnabled(False)  # Disable save button
        self.send_to_reports_button.setEnabled(False)  # Disable send button
        self.api_results = []  # Clear results list
        if hasattr(self, 'test_thread'):  # If test thread exists
            self.test_thread.quit()  # Quit the thread
            self.test_thread.wait()  # Wait for thread to finish

# Thread class for API testing in the background
class ApiTesterThread(QThread):
    """Separate thread for testing all types of APIs."""
    finished = pyqtSignal()  # Signal emitted when testing is complete
    result = pyqtSignal(dict)  # Signal to emit test result
    error = pyqtSignal(str)  # Signal to emit error messages
    progress = pyqtSignal(int, str)  # Signal to update progress

    def __init__(self, url: str, method: str, body: Dict[str, Any], headers: Dict[str, Any]):
        super().__init__()  # Call parent class (QThread) constructor
        self.url = url  # Store API URL
        self.method = method.upper()  # Store HTTP method in uppercase
        self.body = body  # Store request body/parameters
        self.headers = headers  # Store request headers

    def run(self):
        """Execute the API test with support for all HTTP methods."""
        try:
            self.progress.emit(50, f"Testing API with {self.method}...")  # Update progress to 50%
            start_time = time.time()  # Record start time

            # Set default headers
            final_headers = {"User-Agent": "Mozilla/5.0"}  # Default user agent
            if self.headers:  # If custom headers are provided
                final_headers.update(self.headers)  # Update with custom headers

            # Execute request based on method
            if self.method == "GET":
                response = requests.get(self.url, headers=final_headers, params=self.body if self.body else None,
                                        timeout=10)  # GET request
            elif self.method == "POST":
                response = requests.post(self.url, headers=final_headers, json=self.body, timeout=10)  # POST request
            elif self.method == "PUT":
                response = requests.put(self.url, headers=final_headers, json=self.body, timeout=10)  # PUT request
            elif self.method == "DELETE":
                response = requests.delete(self.url, headers=final_headers, json=self.body, timeout=10)  # DELETE request
            else:
                raise ValueError(f"Unsupported HTTP method: {self.method}")  # Raise error for unsupported method

            response.raise_for_status()  # Raise exception for HTTP errors
            response_time = time.time() - start_time  # Calculate response time

            content_type = response.headers.get("Content-Type", "Unknown")  # Get content type
            size_kb = len(response.content) / 1024  # Calculate response size in KB
            sample_data = response.text[:200] if "json" not in content_type.lower() else json.dumps(response.json(),
                                                                                                    ensure_ascii=False)[:200]  # Get sample data

            result = {  # Create result dictionary
                "status_code": response.status_code,
                "response_time": response_time,
                "content_type": content_type,
                "size": size_kb,
                "sample_data": sample_data
            }
            self.result.emit(result)  # Emit result signal
            self.progress.emit(100, "Test Completed")  # Update progress to 100%
        except requests.RequestException as e:  # Handle HTTP request errors
            self.error.emit(f"Failed to fetch API data: {str(e)}")  # Emit error signal
            self.progress.emit(0, "Test Failed")  # Reset progress
        except Exception as e:  # Handle other errors
            self.error.emit(f"Error during API test: {str(e)}")  # Emit error signal
            self.progress.emit(0, "Test Failed")  # Reset progress
        self.finished.emit()  # Emit finished signal


if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication

    # إنشاء تطبيق PyQt
    app = QApplication(sys.argv)

    # إنشاء نافذة اختبار API (بدون ارتباط بصفحة التقارير أو إشارة الوضع الداكن لأغراض الاختبار)
    window = ApiTesterPage(reports_page=None, dark_mode_signal=None)
    window.show()

    # تشغيل التطبيق
    sys.exit(app.exec())