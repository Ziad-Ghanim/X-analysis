import requests  # Import requests module for HTTP requests
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox, QFileDialog, QInputDialog, QHBoxLayout, QProgressBar, QMenu
)  # Import PyQt6 widgets for GUI construction
from PyQt6.QtCore import Qt, QThread, pyqtSignal  # Import Qt core classes for GUI and threading
from fpdf import FPDF  # Import FPDF for PDF generation
import time  # Import time module for timestamp generation
import json  # Import json module for JSON file handling
import csv  # Import csv module for CSV file handling
try:
    import pandas as pd  # Attempt to import pandas for Excel file handling
except ImportError:
    pd = None  # Set pandas to None if import fails

class MobileSupportThread(QThread):
    """Thread class for testing mobile support asynchronously"""
    progress = pyqtSignal(int)  # Signal to update progress percentage
    result = pyqtSignal(str)  # Signal to emit mobile support test report
    error = pyqtSignal(str)  # Signal to emit error messages

    def __init__(self, url):
        """Initialize thread with URL"""
        super().__init__()  # Call parent class (QThread) constructor
        self.url = url  # Store URL to test mobile support for

    def run(self):
        """Execute mobile support test in thread"""
        try:
            headers = {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1"}  # Simulate iPhone browser
            response = requests.get(self.url, headers=headers, timeout=10)  # Fetch URL content
            response.raise_for_status()  # Raise exception for bad status codes
            content = response.text.lower()  # Convert content to lowercase for analysis

            # Construct report text
            report_text = (
                f"📱 Mobile Support Test for {self.url}\n"  # Report header with URL
                f"📅 Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"  # Timestamp
                f"{'=' * 60}\n"  # Separator
            )

            # Simple mobile support analysis
            viewport = "viewport" in content  # Check for viewport meta tag
            responsive_css = any(keyword in content for keyword in ["media", "max-width", "min-width"])  # Check for responsive CSS keywords
            mobile_status = "✅ Mobile-friendly" if viewport and responsive_css else "⚠️ Not fully mobile-friendly"  # Determine status

            report_text += f"Mobile Status: {mobile_status}\n"  # Add mobile status
            report_text += f"Viewport Meta Tag Found: {'Yes' if viewport else 'No'}\n"  # Add viewport result
            report_text += f"Responsive CSS Detected: {'Yes' if responsive_css else 'No'}\n"  # Add CSS result
            report_text += "\n💡 Recommendations:\n"  # Recommendations section
            if not viewport:  # If no viewport tag
                report_text += "⚠️ Add a viewport meta tag (e.g., <meta name='viewport' content='width=device-width, initial-scale=1'>).\n"  # Recommendation
            if not responsive_css:  # If no responsive CSS
                report_text += "⚠️ Add responsive CSS (e.g., media queries) for better mobile support.\n"  # Recommendation

            self.progress.emit(100)  # Emit 100% progress (simple analysis)
            self.result.emit(report_text)  # Emit completed report
        except Exception as e:  # Handle errors
            self.error.emit(f"Error during analysis: {str(e)}")  # Emit error message

class MobileSupportTest(QWidget):
    def __init__(self, reports_page, dark_mode_signal=None):
        """Initialize MobileSupportTest widget"""
        super().__init__()  # Call parent class (QWidget) constructor
        self.reports_page = reports_page  # Reference to Reports page for sending reports
        self.setWindowTitle("📱 Mobile Support Test")  # Set window title
        self.setGeometry(300, 200, 600, 400)  # Set window size and position
        self.report_text = None  # Store generated report text
        self.is_dark_mode = False  # Track dark mode state (default: off)
        self.progress_bar = QProgressBar()  # Progress bar widget
        self.progress_label = QLabel("Processing: Waiting...")  # Progress status label
        if dark_mode_signal:  # If dark mode signal provided
            self.dark_mode_signal = dark_mode_signal  # Store signal
            self.dark_mode_signal.connect(self.update_style)  # Connect signal to style update
        self.init_ui()  # Initialize UI

    def init_ui(self):
        """Initialize the user interface"""
        layout = QVBoxLayout()  # Main vertical layout

        # Page title
        self.title_label = QLabel("📱 Mobile Support Test")  # Title with mobile emoji
        self.update_title_style()  # Apply initial style
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # Center-align title
        layout.addWidget(self.title_label)  # Add title to layout

        # URL input field
        self.url_input = QLineEdit()  # Text input for URL
        self.url_input.setPlaceholderText("Enter website URL (e.g., https://example.com)")  # Set placeholder
        self.url_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px;")  # Style input
        layout.addWidget(QLabel("Website URL:"))  # Add label
        layout.addWidget(self.url_input)  # Add input to layout

        # Control buttons layout
        control_layout = QHBoxLayout()  # Horizontal layout for buttons
        self.test_button = QPushButton("🚀 Test Mobile Support")  # Button to start test
        self.test_button.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 8px; border-radius: 4px;")  # Style button
        self.test_button.clicked.connect(self.test_mobile_support)  # Connect to test method
        self.test_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor
        control_layout.addWidget(self.test_button)  # Add button to layout

        self.refresh_button = QPushButton("⭮")  # Button to reset page
        self.refresh_button.setStyleSheet("background-color: #95a5a6; color: white; font-size: 16px; padding: 5px; border-radius: 4px; max-width: 40px;")  # Style button
        self.refresh_button.setToolTip("Reset Page")  # Add tooltip
        self.refresh_button.clicked.connect(self.reset_page)  # Connect to reset method
        self.refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor
        control_layout.addWidget(self.refresh_button)  # Add button to layout

        layout.addLayout(control_layout)  # Add control layout to main layout

        # Progress label
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # Center-align label
        self.update_progress_style()  # Apply initial style (for label)
        layout.addWidget(self.progress_label)  # Add label to layout

        # Progress bar
        self.progress_bar.setVisible(False)  # Hide initially
        self.update_progress_style()  # Apply initial style (for bar)
        layout.addWidget(self.progress_bar)  # Add progress bar to layout

        # Result area
        self.result_textedit = QTextEdit()  # Text area for displaying results
        self.result_textedit.setReadOnly(True)  # Make read-only
        self.update_result_textedit_style()  # Apply initial style
        layout.addWidget(self.result_textedit)  # Add to layout

        # Save and Send buttons
        button_layout = QHBoxLayout()  # Horizontal layout for buttons
        self.save_button = QPushButton("💾 Save As")  # Save button
        self.save_button.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;")  # Style button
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
        self.send_to_reports_button.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;")  # Style button
        self.send_to_reports_button.clicked.connect(self.send_report_to_reports_page)  # Connect to send method
        self.send_to_reports_button.setEnabled(False)  # Disable initially
        self.send_to_reports_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor
        button_layout.addWidget(self.send_to_reports_button)  # Add to layout

        layout.addLayout(button_layout)  # Add button layout to main layout
        self.setLayout(layout)  # Set main layout

    def update_style(self, is_dark_mode):
        """Update UI styles based on dark/light mode"""
        self.is_dark_mode = is_dark_mode  # Update dark mode flag
        self.update_title_style()  # Update title style
        self.update_progress_style()  # Update progress style
        self.update_result_textedit_style()  # Update result area style

    def update_title_style(self):
        """Update title label style"""
        self.title_label.setStyleSheet(
            "font-size: 20px; font-weight: bold; color: #ffffff;" if self.is_dark_mode else
            "font-size: 20px; font-weight: bold; color: #2c3e50;"
        )  # White in dark mode, dark gray in light mode

    def update_progress_style(self):
        """Update progress bar and label style"""
        self.progress_bar.setStyleSheet(
            """
            QProgressBar {
                border: 2px solid #bdc3c7;
                border-radius: 5px;
                background-color: #2c3e50;
                height: 20px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #e74c3c;  # Red in dark mode
                border-radius: 3px;
                width: 10px;
                margin: 0.5px;
            }
            """ if self.is_dark_mode else """
            QProgressBar {
                border: 2px solid #bdc3c7;
                border-radius: 5px;
                background-color: #f0f0f0;
                height: 20px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #2ecc71;  # Green in light mode
                border-radius: 3px;
                width: 10px;
                margin: 0.5px;
            }
            """
        )  # Style progress bar
        self.progress_label.setStyleSheet("color: #ffffff;" if self.is_dark_mode else "color: #2c3e50;")  # White or dark gray for label

    def update_result_textedit_style(self):
        """Update result text area style"""
        self.result_textedit.setStyleSheet(
            "padding: 10px; border: 1px solid #bdc3c7; font-family: Arial; font-size: 14px; background-color: #2c3e50; color: #ffffff;"
            if self.is_dark_mode else
            "padding: 10px; border: 1px solid #ecf0f1; font-family: Arial; font-size: 14px;"
        )  # Dark mode: dark background, white text; Light mode: default background, dark text

    def test_mobile_support(self):
        """Initiate mobile support test"""
        url = self.url_input.text().strip()  # Get URL
        if not url:  # Check if URL is empty
            QMessageBox.warning(self, "Warning", "Please enter a website URL.")  # Show warning
            return

        self.progress_bar.setVisible(True)  # Show progress bar
        self.progress_label.setText("Processing: Fetching data...")  # Update label
        self.progress_bar.setValue(0)  # Reset progress
        self.test_button.setEnabled(False)  # Disable test button
        self.result_textedit.clear()  # Clear result area

        self.worker = MobileSupportThread(url)  # Create test thread
        self.worker.progress.connect(self.update_progress)  # Connect progress signal
        self.worker.result.connect(self.display_results)  # Connect result signal
        self.worker.error.connect(self.show_error)  # Connect error signal
        self.worker.start()  # Start thread

    def update_progress(self, value):
        """Update progress bar and label"""
        self.progress_bar.setValue(value)  # Set progress value
        self.progress_label.setText(f"Processing: {value}%")  # Update label

    def display_results(self, report_text):
        """Display test results"""
        self.report_text = report_text  # Store report text
        self.result_textedit.setText(report_text)  # Display in result area
        self.save_button.setEnabled(True)  # Enable save button
        self.send_to_reports_button.setEnabled(True)  # Enable send button
        self.progress_bar.setVisible(False)  # Hide progress bar
        self.progress_label.setText("Processing: Waiting...")  # Reset label
        self.test_button.setEnabled(True)  # Enable test button
        if self.reports_page:  # If reports page exists
            self.reports_page.add_report("Mobile Support Test", report_text)  # Send report

    def show_error(self, message):
        """Display error message"""
        self.result_textedit.setText(f"❌ Error: {message}")  # Show error in result area
        self.progress_bar.setVisible(False)  # Hide progress bar
        self.progress_label.setText("Processing: Waiting...")  # Reset label
        self.test_button.setEnabled(True)  # Enable test button

    def reset_page(self):
        """Reset the page to initial state"""
        self.url_input.clear()  # Clear URL input
        self.result_textedit.clear()  # Clear result area
        self.progress_bar.setVisible(False)  # Hide progress bar
        self.progress_label.setText("Processing: Waiting...")  # Reset label
        self.save_button.setEnabled(False)  # Disable save button
        self.send_to_reports_button.setEnabled(False)  # Disable send button
        self.report_text = None  # Clear report text

    def save_report(self, format_type):
        """Save report in specified format"""
        if not self.report_text:  # Check if report exists
            QMessageBox.warning(self, "Warning", "No report to save. Test mobile support first.")  # Show warning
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
                pdf = FPDF()  # Create PDF object
                pdf.add_page()  # Add a page
                pdf.set_font("Arial", size=10)  # Set font and size
                pdf.multi_cell(0, 5, self.report_text.encode('latin-1', 'replace').decode('latin-1'))  # Write text (latin-1 encoding workaround)
                pdf.output(file_path)  # Save PDF
            elif format_type == "json":  # Save as JSON
                data = {
                    "url": self.url_input.text().strip(),  # URL
                    "report": self.report_text.split("\n")  # Report as list of lines
                }
                with open(file_path, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=4)  # Write JSON
            elif format_type == "csv":  # Save as CSV
                lines = self.report_text.split("\n")  # Split report into lines
                data = [{"line": line} for line in lines if line.strip()]  # Create list of dicts
                with open(file_path, "w", newline='', encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=["line"])  # Create CSV writer
                    writer.writeheader()  # Write header
                    writer.writerows(data)  # Write rows
            elif format_type == "xlsx":  # Save as Excel
                if pd is None:  # Check if pandas is available
                    raise ImportError("pandas and openpyxl are required for Excel export. Install them using 'pip install pandas openpyxl'.")
                lines = self.report_text.split("\n")  # Split report into lines
                data = [{"line": line} for line in lines if line.strip()]  # Create list of dicts
                df = pd.DataFrame(data)  # Create DataFrame
                df.to_excel(file_path, index=False)  # Save to Excel
            QMessageBox.information(self, "✅ Success", f"Report saved as {format_type.upper()}.")  # Show success message
        except Exception as e:  # Handle save errors
            QMessageBox.critical(self, "❌ Error", f"Error while saving report: {str(e)}")  # Show error message

    def send_report_to_reports_page(self):
        """Send report to Reports page"""
        if not self.report_text:  # Check if report exists
            QMessageBox.warning(self, "Warning", "No report to send. Test mobile support first.")  # Show warning
            return
        report_name, ok = QInputDialog.getText(self, "Report Name", "Enter a name for this report:")  # Prompt for name
        if ok and report_name.strip() and self.reports_page:  # Check if input is valid and reports page exists
            self.reports_page.add_report(report_name.strip(), self.report_text)  # Send report
            QMessageBox.information(self, "✅ Success", "Report sent to Reports Page!")  # Show success message


if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    import sys

    # إنشاء تطبيق PyQt
    app = QApplication(sys.argv)

    # إنشاء نافذة Mobile Support Test (بدون ارتباط بصفحة التقارير أو إشارة الوضع الداكن لأغراض الاختبار)
    window = MobileSupportTest(reports_page=None, dark_mode_signal=None)
    window.show()

    # تشغيل التطبيق
    sys.exit(app.exec())