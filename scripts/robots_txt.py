import requests  # Import requests module for HTTP requests
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox, QFileDialog, QInputDialog, QHBoxLayout, QProgressBar, QMenu, QTableWidget, QTableWidgetItem,QApplication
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

class RobotsTxtThread(QThread):
    progress = pyqtSignal(int)  # Signal to update progress percentage
    result = pyqtSignal(str, list, list, list)  # Signal to emit report text and separate lists for disallowed, allowed, and sitemap entries
    error = pyqtSignal(str)  # Signal to emit error messages

    def __init__(self, url):
        """Initialize thread with URL"""
        super().__init__()  # Call parent class (QThread) constructor
        self.url = url  # Store URL to analyze robots.txt for

    def run(self):
        """Execute robots.txt analysis in thread"""
        try:
            headers = {"User-Agent": "Mozilla/5.0"}  # Set a basic user agent to mimic a browser
            robots_url = f"{self.url}/robots.txt"  # Construct robots.txt URL
            response = requests.get(robots_url, headers=headers, timeout=10)  # Fetch robots.txt content
            response.raise_for_status()  # Raise exception for bad status codes
            robots_content = response.text  # Get content as text

            # Parse content into separate lists
            lines = robots_content.splitlines()  # Split content into lines
            disallowed = [line for line in lines if line.lower().startswith("disallow:")]  # Extract Disallow entries
            allowed = [line for line in lines if line.lower().startswith("allow:")]  # Extract Allow entries
            sitemap = [line for line in lines if line.lower().startswith("sitemap:")]  # Extract Sitemap entries

            # Generate report text with summary and recommendations
            report_text = (
                f"🤖 Robots.txt Analysis for {self.url}\n"  # Report header with URL
                f"📅 Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"  # Timestamp
                f"{'=' * 60}\n"  # Separator
                f"Summary:\n"  # Summary section
                f"- Disallowed Paths: {len(disallowed)}\n"  # Count of disallowed paths
                f"- Allowed Paths: {len(allowed)}\n"  # Count of allowed paths
                f"- Sitemaps Found: {len(sitemap)}\n"  # Count of sitemaps
                f"\n💡 Recommendations:\n"  # Recommendations section
            )
            if not disallowed and not allowed:  # If no disallowed or allowed entries
                report_text += "⚠️ Empty or minimal robots.txt - consider specifying allowed/disallowed paths.\n"
            if not sitemap:  # If no sitemap entries
                report_text += "⚠️ No sitemap found - add a 'Sitemap: <URL>' entry for better crawling.\n"
            if "Disallow: /" in [d.lower() for d in disallowed]:  # If full site disallow is present
                report_text += "⚠️ Full site disallow detected - this may block search engines completely.\n"

            self.progress.emit(100)  # Emit 100% progress (simple analysis)
            self.result.emit(report_text, disallowed, allowed, sitemap)  # Emit report and lists
        except requests.RequestException as e:  # Handle HTTP-related errors
            self.error.emit(f"Failed to fetch robots.txt: {str(e)}")
        except Exception as e:  # Handle other errors
            self.error.emit(f"Error during analysis: {str(e)}")

class RobotsTxtPage(QWidget):
    def __init__(self, reports_page, dark_mode_signal=None):
        """Initialize RobotsTxtPage widget"""
        super().__init__()  # Call parent class (QWidget) constructor
        self.reports_page = reports_page  # Reference to Reports page for sending reports
        self.setWindowTitle("🤖 Robots.txt Analyzer")  # Set window title
        self.setGeometry(300, 200, 600, 400)  # Set window size and position
        self.report_text = None  # Store generated report text
        self.is_dark_mode = False  # Track dark mode state (default: off)
        if dark_mode_signal:  # If dark mode signal provided
            self.dark_mode_signal = dark_mode_signal  # Store signal
            self.dark_mode_signal.connect(self.update_style)  # Connect signal to style update
        self.init_ui()  # Initialize UI

    def init_ui(self):
        """Initialize the user interface"""
        layout = QVBoxLayout()  # Main vertical layout

        # Page title
        self.title_label = QLabel("🤖 Robots.txt Analyzer")  # Title with robot emoji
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
        self.analyze_button = QPushButton("🚀 Analyze Robots.txt")  # Button to start analysis
        self.analyze_button.setStyleSheet("""
            background-color: #3498db; 
            color: white; 
            font-weight: bold; 
            padding: 8px; 
            border-radius: 4px;
        """)  # Style button
        self.analyze_button.clicked.connect(self.analyze_robots_txt)  # Connect to analysis method
        self.analyze_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor
        control_layout.addWidget(self.analyze_button)  # Add button to layout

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

        # Progress bar
        self.progress_bar = QProgressBar()  # Progress bar widget
        self.progress_bar.setVisible(False)  # Hide initially
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #bdc3c7;
                border-radius: 5px;
                background-color: #f0f0f0;
                height: 20px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #27ae60;
                border-radius: 3px;
                width: 10px;
                margin: 0.5px;
            }
        """)  # Style progress bar (green chunks)
        layout.addWidget(self.progress_bar)  # Add to layout

        # Table for displaying data
        self.robots_table = QTableWidget()  # Table widget
        self.robots_table.setColumnCount(3)  # Set 3 columns
        self.robots_table.setHorizontalHeaderLabels(["#", "Type", "Value"])  # Set column headers
        self.robots_table.setColumnWidth(0, 30)  # "#" - narrow column
        self.robots_table.setColumnWidth(1, 100)  # "Type" - medium column
        self.robots_table.setColumnWidth(2, 400)  # "Value" - wide column
        self.update_table_style()  # Apply initial style
        layout.addWidget(self.robots_table)  # Add to layout

        # Result area for summary and recommendations
        self.result_area = QTextEdit()  # Text area for displaying results
        self.result_area.setReadOnly(True)  # Make read-only
        self.result_area.setStyleSheet("padding: 10px; border: 1px solid #ecf0f1; font-family: Consolas;")  # Initial style (light mode)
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
        self.send_to_reports_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor
        self.send_to_reports_button.setEnabled(False)  # Disable initially
        button_layout.addWidget(self.send_to_reports_button)  # Add to layout

        layout.addLayout(button_layout)  # Add button layout to main layout
        self.setLayout(layout)  # Set main layout

    def update_style(self, is_dark_mode):
        """Update UI styles based on dark/light mode"""
        self.is_dark_mode = is_dark_mode  # Update dark mode flag
        self.update_title_style()  # Update title style
        self.update_table_style()  # Update table style

    def update_title_style(self):
        """Update title label style"""
        if self.is_dark_mode:
            self.title_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #ffffff;")  # White for dark mode
        else:
            self.title_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #2c3e50;")  # Dark gray for light mode

    def update_table_style(self):
        """Update table style"""
        self.robots_table.setStyleSheet("""
            QTableWidget { 
                border: 1px solid #bdc3c7; 
                border-radius: 4px; 
                font-size: 12px; 
                background-color: #2c3e50; 
                color: #ffffff; 
            }
            QHeaderView::section { 
                background-color: #1a1a1a; 
                color: #ffffff; 
                padding: 5px; 
                font-weight: bold; 
            }
        """ if self.is_dark_mode else """
            QTableWidget { 
                border: 1px solid #bdc3c7; 
                border-radius: 4px; 
                font-size: 12px; 
            }
            QHeaderView::section { 
                background-color: #3498db; 
                color: white; 
                padding: 5px; 
                font-weight: bold; 
            }
        """)  # Dark mode: dark background, white text; Light mode: light background, blue headers

    def analyze_robots_txt(self):
        """Initiate robots.txt analysis"""
        url = self.url_input.text().strip()  # Get URL
        if not url:  # Check if URL is empty
            QMessageBox.warning(self, "Warning", "Please enter a website URL.")
            return
        if not url.startswith(('http://', 'https://')):  # Ensure URL has protocol
            url = f"https://{url}"
            self.url_input.setText(url)
        self.progress_bar.setVisible(True)  # Show progress bar
        self.progress_bar.setValue(0)  # Reset progress
        self.analyze_button.setEnabled(False)  # Disable analyze button
        self.robots_table.clearContents()  # Clear table contents
        self.robots_table.setRowCount(0)  # Reset table rows
        self.result_area.clear()  # Clear result area
        self.worker = RobotsTxtThread(url)  # Create analysis thread
        self.worker.progress.connect(self.update_progress)  # Connect progress signal
        self.worker.result.connect(self.display_results)  # Connect result signal
        self.worker.error.connect(self.show_error)  # Connect error signal
        self.worker.start()  # Start thread

    def update_progress(self, value):
        """Update progress bar"""
        self.progress_bar.setValue(value)  # Set progress value

    def display_results(self, report_text, disallowed, allowed, sitemap):
        """Display analysis results"""
        self.report_text = report_text  # Store report text for saving

        # Populate table with entries
        entries = [(d, "Disallow") for d in disallowed] + [(a, "Allow") for a in allowed] + [(s, "Sitemap") for s in sitemap]  # Combine all entries
        self.robots_table.setRowCount(len(entries))  # Set table row count
        for row, (value, entry_type) in enumerate(entries):
            self.robots_table.setItem(row, 0, QTableWidgetItem(str(row + 1)))  # Row number
            self.robots_table.setItem(row, 1, QTableWidgetItem(entry_type))  # Type (Disallow/Allow/Sitemap)
            self.robots_table.setItem(row, 2, QTableWidgetItem(value))  # Value (path or URL)

        # Display summary and recommendations in result area
        self.result_area.setText(report_text)

        self.save_button.setEnabled(True)  # Enable save button
        self.send_to_reports_button.setEnabled(True)  # Enable send button
        self.progress_bar.setVisible(False)  # Hide progress bar
        self.analyze_button.setEnabled(True)  # Enable analyze button
        if self.reports_page:  # If reports page exists
            self.reports_page.add_report(f"Robots.txt - {self.url_input.text().strip()}", report_text)  # Send report

    def show_error(self, message):
        """Display error message"""
        self.result_area.setText(f"❌ Error: {message}")  # Show error in result area
        self.progress_bar.setVisible(False)  # Hide progress bar
        self.analyze_button.setEnabled(True)  # Enable analyze button

    def reset_page(self):
        """Reset the page to initial state"""
        self.url_input.clear()  # Clear URL input
        self.robots_table.clearContents()  # Clear table contents
        self.robots_table.setRowCount(0)  # Reset table rows
        self.result_area.clear()  # Clear result area
        self.progress_bar.setVisible(False)  # Hide progress bar
        self.save_button.setEnabled(False)  # Disable save button
        self.send_to_reports_button.setEnabled(False)  # Disable send button
        self.report_text = None  # Clear report text

    def save_report(self, format_type):
        """Save report in specified format"""
        if not self.report_text:  # Check if report exists
            QMessageBox.warning(self, "Warning", "No report to save. Analyze robots.txt first.")
            return
        file_types = {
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
                data = {"report": self.report_text}  # Simple JSON structure
                with open(file_path, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=4)  # Write JSON
            elif format_type == "csv":  # Save as CSV
                with open(file_path, "w", newline='', encoding="utf-8") as file:
                    writer = csv.writer(file)  # Create CSV writer
                    writer.writerow(["Robots.txt Report"])  # Write header
                    for line in self.report_text.splitlines():  # Write each line
                        writer.writerow([line])
            elif format_type == "xlsx":  # Save as Excel
                if pd is None:  # Check if pandas is available
                    raise ImportError("pandas and openpyxl are required for Excel export.")
                df = pd.DataFrame(self.report_text.splitlines(), columns=["Robots.txt Report"])  # Create DataFrame
                df.to_excel(file_path, index=False)  # Save to Excel
            QMessageBox.information(self, "✅ Success", f"Report saved as {format_type.upper()}.")
        except Exception as e:  # Handle save errors
            QMessageBox.critical(self, "❌ Error", f"Failed to save report as {format_type.upper()}: {str(e)}")

    def send_report_to_reports_page(self):
        """Send report to Reports page"""
        if not self.report_text:  # Check if report exists
            QMessageBox.warning(self, "Warning", "No report to send. Analyze robots.txt first.")
            return
        report_name, ok = QInputDialog.getText(self, "Report Name", "Enter a name for this report:")  # Prompt for name
        if ok and report_name.strip() and self.reports_page:  # Check if input is valid and reports page exists
            self.reports_page.add_report(report_name.strip(), self.report_text)  # Send report
            QMessageBox.information(self, "✅ Success", "Report sent to Reports Page!")

if __name__ == "__main__":
    import sys  # استيراد sys للتعامل مع argv

    # إنشاء مثيل للتطبيق
    app = QApplication(sys.argv)

    # إنشاء نافذة RobotsTxtPage
    window = RobotsTxtPage(reports_page=None)  # تمرير None لأننا لا نستخدم ReportsPage هنا
    window.show()  # إظهار النافذة

    # تشغيل حلقة الأحداث
    sys.exit(app.exec())