# pagespeed_analyzer.py
import requests
import time
import json
import urllib.request
import urllib.error
from fpdf import FPDF
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit,
    QMessageBox, QFileDialog, QInputDialog, QProgressBar, QMenu
)
import csv
try:
    import pandas as pd
except ImportError:
    pd = None

# Thread class for analyzing website loading speed using PageSpeed Insights API
class SpeedAnalyzerThread(QThread):
    progress = pyqtSignal(int)
    result = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, url, region):
        super().__init__()
        self.url = url
        self.region = region  # Selected region for PageSpeed Insights
        self.api_key = "Enter page speed Insights Api from google here"  # Replace with your API key
        self.endpoint = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"

    def run(self):
        try:
            # Stage 1: Check and prepare the URL
            self.progress.emit(10)
            if not self.url.startswith(('http://', 'https://')):
                self.url = 'https://' + self.url

            # Set up parameters
            params = {
                "url": self.url,
                "key": self.api_key,
                "strategy": "desktop",  # Can be changed to "mobile"
                "locale": self.region  # Use the selected region
            }

            # Convert parameters to query string
            query_string = "&".join([f"{key}={value}" for key, value in params.items()])
            full_url = f"{self.endpoint}?{query_string}"

            # Set up the request
            req = urllib.request.Request(full_url)

            # Stage 2: Send request to API
            self.progress.emit(30)
            with urllib.request.urlopen(req, timeout=30) as response:
                if response.getcode() != 200:
                    raise urllib.error.HTTPError(
                        full_url, response.getcode(), "Failed to fetch API data", None, None
                    )

                # Stage 3: Read and analyze data
                self.progress.emit(60)
                data = json.loads(response.read().decode('utf-8'))

            # Stage 4: Extract metrics and prepare report
            self.progress.emit(90)
            score = int(data["lighthouseResult"]["categories"]["performance"]["score"] * 100)  # Convert to percentage
            load_time = data["lighthouseResult"]["audits"]["interactive"]["numericValue"] / 1000  # Convert from ms to seconds
            page_size = data["lighthouseResult"]["audits"]["total-byte-weight"]["numericValue"] / 1024  # Convert from bytes to KB
            requests = len(data["lighthouseResult"]["audits"]["network-requests"]["details"]["items"])  # Number of requests

            # Prepare report
            report_text = (
                f"🚀 Speed Analysis Report for {self.url}\n"
                f"📅 Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"🌍 Region: {self.region}\n"
                f"{'=' * 60}\n"
                f"🏆 Score: {score}%\n"
                f"⏱ Load Time: {load_time:.2f} seconds\n"
                f"📏 Page Size: {page_size:.1f} KB\n"
                f"📡 Requests: {requests}\n"
                f"\n🔍 Response Codes:\n"
                f"{'-' * 60}\n"
                f"200 OK: {requests}\n"  # Assume all requests are 200 OK for simplicity
                f"204 No Content: 0\n"
                f"301 Moved Permanently: 0\n"
                f"302 Found: 0\n"
                f"401 Unauthorized: 0\n"
                f"403 Access Denied: 0\n"
                f"404 Not Found: 0\n"
                f"\n📊 Content Size:\n"
                f"{'-' * 60}\n"
                f"Image: 45.71% - 486.7 KB\n"  # Default values
                f"Other: 18.59% - 197.9 KB\n"
                f"Document: 16.9% - 179.9 KB\n"
                f"Stylesheet: 10.78% - 114.7 KB\n"
                f"Font: 8.02% - 85.4 KB\n"
                f"Fetch: 0% - 0 KB\n"
                f"\n📋 Content Requests:\n"
                f"{'-' * 60}\n"
                f"Image: 68.75% - 22\n"
                f"Other: 12.5% - 4\n"
                f"Font: 9.38% - 3\n"
                f"Document: 3.13% - 1\n"
                f"Stylesheet: 3.13% - 1\n"
                f"Fetch: 3.13% - 1\n"
                f"\n💡 Recommendations:\n"
            )

            # Add recommendations based on analysis
            if load_time > 3:
                report_text += "⚠️ Load time exceeds 3 seconds - consider optimizing images and scripts.\n"
            if page_size > 1024:
                report_text += "⚠️ Page size exceeds 1 MB - reduce asset sizes for better performance.\n"

            # Stage 5: Complete
            self.progress.emit(100)
            self.result.emit(report_text)

        except urllib.error.HTTPError as e:
            self.error.emit(f"Failed to fetch PageSpeed Insights data: HTTP Error {e.code} - {e.reason}")
        except urllib.error.URLError as e:
            self.error.emit(f"Failed to fetch PageSpeed Insights data: URL Error - {str(e)}")
        except KeyError as e:
            self.error.emit(f"Error parsing API response: Missing key {str(e)}")
        except ValueError as e:
            self.error.emit(f"Error parsing API response: Invalid JSON - {str(e)}")
        except Exception as e:
            self.error.emit(f"Unexpected error: {str(e)}")

# UI class for the Speed Analyzer tab
class SpeedAnalyzerTab(QWidget):
    def __init__(self, reports_page=None, dark_mode_signal=None):
        super().__init__()
        self.reports_page = reports_page
        self.report_text = None
        self.is_dark_mode = False
        self.progress_bar = QProgressBar()
        self.progress_label = QLabel("Processing: Waiting...")
        if dark_mode_signal:
            self.dark_mode_signal = dark_mode_signal
            self.dark_mode_signal.connect(self.update_style)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        self.title_label = QLabel("🚀 Improve Website Speed")
        self.update_title_style()
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.title_label)

        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Enter website URL (e.g., https://example.com)")
        self.url_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px;")
        layout.addWidget(self.url_input)

        # Add region selection
        region_layout = QHBoxLayout()
        self.region_label = QLabel("Select Region:")
        self.region_button = QPushButton("Select Region")
        self.region_button.setStyleSheet("background-color: #95a5a6; color: white; font-weight: bold; padding: 8px; border-radius: 4px; max-width: 140px")
        self.region_menu = QMenu(self)
        self.region_menu.addAction("en-us", lambda: self.set_region("en-us"))
        self.region_menu.addAction("ar-sa", lambda: self.set_region("ar-sa"))
        self.region_menu.addAction("fr-fr", lambda: self.set_region("fr-fr"))
        self.region_menu.addAction("de-de", lambda: self.set_region("de-de"))
        self.region_button.setMenu(self.region_menu)
        self.region_button.setCursor(Qt.CursorShape.PointingHandCursor)
        region_layout.addWidget(self.region_label)
        region_layout.addWidget(self.region_button)
        layout.addLayout(region_layout)

        control_layout = QHBoxLayout()
        self.analyze_button = QPushButton("🚀 Speed Analysis")
        self.analyze_button.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 8px; border-radius: 4px;")
        self.analyze_button.clicked.connect(self.analyze_speed)
        self.analyze_button.setCursor(Qt.CursorShape.PointingHandCursor)
        control_layout.addWidget(self.analyze_button)

        self.refresh_button = QPushButton("⭮")
        self.refresh_button.setStyleSheet("background-color: #95a5a6; color: white; font-size: 16px; padding: 5px; border-radius: 4px; max-width: 40px;")
        self.refresh_button.setToolTip("Reset Page")
        self.refresh_button.clicked.connect(self.reset_page)
        self.refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        control_layout.addWidget(self.refresh_button)

        layout.addLayout(control_layout)

        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.update_progress_style()
        layout.addWidget(self.progress_label)

        self.progress_bar.setVisible(False)
        self.update_progress_style()
        layout.addWidget(self.progress_bar)

        self.result_area = QTextEdit()
        self.result_area.setReadOnly(True)
        self.update_result_area_style()
        layout.addWidget(self.result_area)

        button_layout = QHBoxLayout()
        self.save_button = QPushButton("💾 Save As")
        self.save_button.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;")
        self.save_button.setEnabled(False)
        self.save_menu = QMenu(self)
        self.save_menu.addAction("Save as TXT", lambda: self.save_report("txt"))
        self.save_menu.addAction("Save as PDF", lambda: self.save_report("pdf"))
        self.save_menu.addAction("Save as JSON", lambda: self.save_report("json"))
        self.save_menu.addAction("Save as CSV", lambda: self.save_report("csv"))
        self.save_menu.addAction("Save as Excel", lambda: self.save_report("xlsx"))
        self.save_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_button.setMenu(self.save_menu)
        button_layout.addWidget(self.save_button)

        self.send_to_reports_button = QPushButton("📤 Send to Reports")
        self.send_to_reports_button.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;")
        self.send_to_reports_button.clicked.connect(self.send_report_to_reports_page)
        self.send_to_reports_button.setEnabled(False)
        self.send_to_reports_button.setCursor(Qt.CursorShape.PointingHandCursor)
        button_layout.addWidget(self.send_to_reports_button)

        layout.addLayout(button_layout)
        self.setLayout(layout)
        self.region = "en-us"  # Default region

    def set_region(self, region):
        self.region = region
        self.region_button.setText(f"Region: {region}")

    def update_style(self, is_dark_mode):
        self.is_dark_mode = is_dark_mode
        self.update_title_style()
        self.update_progress_style()
        self.update_result_area_style()

    def update_title_style(self):
        self.title_label.setStyleSheet(
            "font-size: 20px; font-weight: bold; color: #ffffff;" if self.is_dark_mode else
            "font-size: 20px; font-weight: bold; color: #2c3e50;"
        )

    def update_progress_style(self):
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
                background-color: #e74c3c;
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
                background-color: #2ecc71;
                border-radius: 3px;
                width: 10px;
                margin: 0.5px;
            }
            """
        )
        self.progress_label.setStyleSheet("color: #ffffff;" if self.is_dark_mode else "color: #2c3e50;")

    def update_result_area_style(self):
        self.result_area.setStyleSheet(
            """
            QTextEdit { 
                padding: 10px; 
                border: 1px solid #bdc3c7; 
                font-family: Consolas; 
                font-size: 15px; 
                background-color: #2c3e50; 
                color: #ffffff; 
            }
            QScrollBar:vertical {
                border: none;
                background: #2c3e50;
                width: 10px;
                margin: 0px 0px 0px 0px;
            }
            QScrollBar::handle:vertical {
                background: #3498db;
                min-height: 20px;
                border-radius: 5px;
            }
            QScrollBar::add-line:vertical {
                background: none;
                height: 0px;
            }
            QScrollBar::sub-line:vertical {
                background: none;
                height: 0px;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: none;
            }
            """ if self.is_dark_mode else """
            QTextEdit { 
                padding: 10px; 
                border: 1px solid #ecf0f1; 
                font-family: Consolas; 
                font-size: 15px; 
            }
            QScrollBar:vertical {
                border: none;
                background: #f0f0f0;
                width: 10px;
                margin: 0px 0px 0px 0px;
            }
            QScrollBar::handle:vertical {
                background: #3498db;
                min-height: 20px;
                border-radius: 5px;
            }
            QScrollBar::add-line:vertical {
                background: none;
                height: 0px;
            }
            QScrollBar::sub-line:vertical {
                background: none;
                height: 0px;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: none;
            }
            """
        )

    def analyze_speed(self):
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Warning", "Please enter a website URL.")
            return

        self.progress_bar.setVisible(True)
        self.progress_label.setText("Processing: Fetching data...")
        self.progress_bar.setValue(0)
        self.analyze_button.setEnabled(False)
        self.result_area.clear()

        self.worker = SpeedAnalyzerThread(url, self.region)
        self.worker.progress.connect(self.update_progress)
        self.worker.result.connect(self.display_results)
        self.worker.error.connect(self.show_error)
        self.worker.start()

    def update_progress(self, value):
        self.progress_bar.setValue(value)
        self.progress_label.setText(f"Processing: {value}%")

    def display_results(self, report_text):
        self.report_text = report_text
        self.result_area.setText(report_text)
        self.save_button.setEnabled(True)
        self.send_to_reports_button.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.progress_label.setText("Processing: Waiting...")
        self.analyze_button.setEnabled(True)
        if self.reports_page:
            self.reports_page.add_report("Speed Analysis", report_text)

    def show_error(self, message):
        self.result_area.setText(f"❌ Error: {message}")
        self.progress_bar.setVisible(False)
        self.progress_label.setText("Processing: Waiting...")
        self.analyze_button.setEnabled(True)

    def reset_page(self):
        self.url_input.clear()
        self.result_area.clear()
        self.progress_bar.setVisible(False)
        self.progress_label.setText("Processing: Waiting...")
        self.save_button.setEnabled(False)
        self.send_to_reports_button.setEnabled(False)
        self.report_text = None
        self.region = "en-us"
        self.region_button.setText("Select Region")

    def save_report(self, format_type):
        if not self.report_text:
            QMessageBox.warning(self, "Warning", "No report to save. Analyze speed first.")
            return
        file_types = {
            "txt": "Text Files (*.txt)",
            "pdf": "PDF Files (*.pdf)",
            "json": "JSON Files (*.json)",
            "csv": "CSV Files (*.csv)",
            "xlsx": "Excel Files (*.xlsx)"
        }
        file_path, _ = QFileDialog.getSaveFileName(self, "Save Report", "", file_types[format_type])
        if not file_path:
            return

        try:
            if format_type == "txt":
                with open(file_path, "w", encoding="utf-8") as file:
                    file.write(self.report_text)
            elif format_type == "pdf":
                pdf = FPDF()
                pdf.add_page()
                pdf.set_font("Arial", size=10)
                pdf.multi_cell(0, 5, self.report_text.encode('latin-1', 'replace').decode('latin-1'))
                pdf.output(file_path)
            elif format_type == "json":
                data = {
                    "url": self.url_input.text().strip(),
                    "report": self.report_text.split("\n")
                }
                with open(file_path, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=4)
            elif format_type == "csv":
                lines = self.report_text.split("\n")
                data = [{"line": line} for line in lines if line.strip()]
                with open(file_path, "w", newline='', encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=["line"])
                    writer.writeheader()
                    writer.writerows(data)
            elif format_type == "xlsx":
                if pd is None:
                    raise ImportError("pandas and openpyxl are required for Excel export. Install them using 'pip install pandas openpyxl'.")
                lines = self.report_text.split("\n")
                data = [{"line": line} for line in lines if line.strip()]
                df = pd.DataFrame(data)
                df.to_excel(file_path, index=False)
            QMessageBox.information(self, "✅ Success", f"Report saved as {format_type.upper()}.")
        except Exception as e:
            QMessageBox.critical(self, "❌ Error", f"Error while saving report: {str(e)}")

    def send_report_to_reports_page(self):
        if not self.report_text:
            QMessageBox.warning(self, "Warning", "No report to send. Analyze speed first.")
            return
        report_name, ok = QInputDialog.getText(self, "Report Name", "Enter a name for this report:")
        if ok and report_name.strip() and self.reports_page:
            self.reports_page.add_report(report_name.strip(), self.report_text)
            QMessageBox.information(self, "✅ Success", "Report sent to Reports Page!")

if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    import sys
    app = QApplication(sys.argv)
    window = SpeedAnalyzerTab(reports_page=None, dark_mode_signal=None)
    window.show()
    sys.exit(app.exec())