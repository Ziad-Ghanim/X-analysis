# Explanatory comment: Importing libraries for HTTP requests, HTML parsing, PyQt6 widgets, threading, PDF generation, and data handling
import requests
from bs4 import BeautifulSoup
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox,
    QFormLayout, QFileDialog, QInputDialog, QHBoxLayout, QProgressBar, QMenu
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from fpdf import FPDF
import time
import json
import csv
# Explanatory comment: Attempting to import pandas for Excel export, with a fallback if not installed
try:
    import pandas as pd
except ImportError:
    pd = None

# Explanatory comment: Defining a thread class to extract meta tags asynchronously to avoid UI freezing
class MetaTagsExtractorThread(QThread):
    """Thread for extracting meta tags"""
    progress = pyqtSignal(int)  # Explanatory comment: Signal to update the progress bar
    result = pyqtSignal(str)   # Explanatory comment: Signal to send the extracted meta tags report
    error = pyqtSignal(str)    # Explanatory comment: Signal to send error messages

    def __init__(self, url):
        super().__init__()
        # Explanatory comment: Initializing the thread with the URL to analyze
        self.url = url

    def run(self):
        # Explanatory comment: Main function to fetch and analyze meta tags
        try:
            headers = {"User-Agent": "Mozilla/5.0"}  # Explanatory comment: Setting a user-agent to mimic a browser
            response = requests.get(self.url, headers=headers, timeout=10)
            response.raise_for_status()  # Explanatory comment: Raises an exception for bad HTTP status codes
            soup = BeautifulSoup(response.text, 'html.parser')

            meta_tags = soup.find_all("meta")  # Explanatory comment: Extracting all meta tags from the HTML
            title_tag = soup.title.string if soup.title else "No Title Found"  # Explanatory comment: Getting the page title

            # Explanatory comment: Building the initial report text with URL, timestamp, and title
            report_text = (
                f"📑 Meta Tags Analysis for {self.url}\n"
                f"📅 Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"{'=' * 60}\n"
                f"Title: {title_tag} ({len(title_tag)} characters)\n"
                f"{'-' * 60}\n"
            )

            if not meta_tags:
                report_text += "❌ No Meta Tags Found!\n"  # Explanatory comment: Handling case with no meta tags
            else:
                report_text += "Extracted Meta Tags:\n"
                # Explanatory comment: Iterating over meta tags to include them in the report
                for i, tag in enumerate(meta_tags):
                    name = tag.get("name", tag.get("property", "Unnamed"))
                    content = tag.get("content", "No Content")
                    report_text += f"🔹 {name}: {content}\n"
                    self.progress.emit(int((i + 1) / len(meta_tags) * 100))  # Explanatory comment: Updating progress

                # Explanatory comment: Adding SEO recommendations based on meta tag analysis
                report_text += "\n💡 SEO Recommendations:\n"
                desc_tag = soup.find("meta", {"name": "description"})
                desc_content = desc_tag["content"] if desc_tag else ""
                if not desc_content:
                    report_text += "⚠️ No meta description found - add one for better SEO.\n"
                elif len(desc_content) > 160:
                    report_text += f"⚠️ Meta description exceeds 160 chars ({len(desc_content)}) - shorten it.\n"
                if len(title_tag) > 60:
                    report_text += f"⚠️ Title exceeds 60 chars ({len(title_tag)}) - shorten it for better SEO.\n"

            self.result.emit(report_text)  # Explanatory comment: Emitting the final report
        except Exception as e:
            self.error.emit(f"Error fetching data: {str(e)}")  # Explanatory comment: Emitting errors if they occur

# Explanatory comment: Defining the UI class for the Meta Tags Analyzer page
class MetaTagsPage(QWidget):
    def __init__(self, reports_page, dark_mode_signal=None):
        super().__init__()
        # Explanatory comment: Initializing with a reports page reference and dark mode signal
        self.reports_page = reports_page
        self.report_text = None
        self.is_dark_mode = False
        # Explanatory comment: Defining progress bar and label here to avoid attribute errors
        self.progress_bar = QProgressBar()
        self.progress_label = QLabel("Processing: 0%")
        if dark_mode_signal:
            self.dark_mode_signal = dark_mode_signal
            self.dark_mode_signal.connect(self.update_style)  # Explanatory comment: Connecting dark mode signal
        self.init_ui()

    def init_ui(self):
        # Explanatory comment: Setting up the user interface layout and widgets
        layout = QVBoxLayout()

        # Explanatory comment: Page title setup
        self.title_label = QLabel("📑 Meta Tags Analyzer")
        self.update_title_style()
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.title_label)

        # Explanatory comment: URL input field setup
        form_layout = QFormLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Enter website URL (e.g., https://example.com)")
        self.url_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px;")
        form_layout.addRow("Website URL:", self.url_input)
        layout.addLayout(form_layout)

        # Explanatory comment: Control buttons layout (Extract and Reset)
        control_layout = QHBoxLayout()
        self.extract_button = QPushButton("🚀 Extract Meta Tags")
        self.extract_button.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 8px; border-radius: 4px;")
        self.extract_button.clicked.connect(self.extract_meta_tags)
        self.extract_button.setCursor(Qt.CursorShape.PointingHandCursor)
        control_layout.addWidget(self.extract_button)

        self.refresh_button = QPushButton("⭮")
        self.refresh_button.setStyleSheet("background-color: #95a5a6; color: white; font-size: 16px; padding: 5px; border-radius: 4px; max-width: 40px;")
        self.refresh_button.setToolTip("Reset Page")
        self.refresh_button.clicked.connect(self.reset_page)
        self.refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        control_layout.addWidget(self.refresh_button)

        layout.addLayout(control_layout)

        # Explanatory comment: Progress label setup
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.progress_label)

        # Explanatory comment: Progress bar setup
        self.progress_bar.setVisible(False)
        self.update_progress_style()
        layout.addWidget(self.progress_bar)

        # Explanatory comment: Result display area setup
        self.result_area = QTextEdit()
        self.result_area.setReadOnly(True)
        self.update_result_area_style()
        layout.addWidget(self.result_area)

        # Explanatory comment: Save and Send buttons layout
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
        self.save_button.setMenu(self.save_menu)
        self.save_button.setCursor(Qt.CursorShape.PointingHandCursor)
        button_layout.addWidget(self.save_button)

        self.send_to_reports_button = QPushButton("📤 Send to Reports")
        self.send_to_reports_button.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;")
        self.send_to_reports_button.clicked.connect(self.send_report_to_reports_page)
        self.send_to_reports_button.setEnabled(False)
        self.send_to_reports_button.setCursor(Qt.CursorShape.PointingHandCursor)
        button_layout.addWidget(self.send_to_reports_button)

        layout.addLayout(button_layout)
        self.setLayout(layout)

    def update_style(self, is_dark_mode):
        # Explanatory comment: Function to toggle between dark and light mode styles
        self.is_dark_mode = is_dark_mode
        self.update_title_style()
        self.update_progress_style()
        self.update_result_area_style()

    def update_title_style(self):
        # Explanatory comment: Updates the title style based on dark mode
        self.title_label.setStyleSheet(
            "font-size: 20px; font-weight: bold; color: #ffffff;" if self.is_dark_mode else
            "font-size: 20px; font-weight: bold; color: #2c3e50;"
        )

    def update_progress_style(self):
        # Explanatory comment: Updates the progress bar style for dark/light mode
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
        # Explanatory comment: Updates the result area style, including scrollbars, for dark/light mode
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
                background: #2c3e50;  /* Matches QTextEdit background */
                width: 10px;
                margin: 0px 0px 0px 0px;
            }
            QScrollBar::handle:vertical {
                background: #3498db;  /* Blue handle for visibility */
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
            if self.is_dark_mode else
            """
            QTextEdit {
                padding: 10px;
                border: 1px solid #ecf0f1;
                font-family: Consolas;
                font-size: 15px;
                background-color: #ffffff;  /* White background for light mode */
                color: #2c3e50;
            }
            QScrollBar:vertical {
                border: none;
                background: #f0f0f0;  /* Light background */
                width: 10px;
                margin: 0px 0px 0px 0px;
            }
            QScrollBar::handle:vertical {
                background: #3498db;  /* Blue handle for visibility */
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

    def extract_meta_tags(self):
        # Explanatory comment: Initiates the meta tags extraction process
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "⚠️ Warning", "Please enter a website URL.")
            return

        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.progress_label.setText("Processing: 0%")
        self.extract_button.setEnabled(False)
        self.result_area.clear()

        self.worker = MetaTagsExtractorThread(url)
        self.worker.progress.connect(self.update_progress)
        self.worker.result.connect(self.display_results)
        self.worker.error.connect(self.show_error)
        self.worker.start()

    def update_progress(self, value):
        # Explanatory comment: Updates the progress bar and label during extraction
        self.progress_bar.setValue(value)
        self.progress_label.setText(f"Processing: {value}%")

    def display_results(self, report_text):
        # Explanatory comment: Displays the extracted meta tags report in the UI
        self.report_text = report_text
        self.result_area.setText(report_text)
        self.save_button.setEnabled(True)
        self.send_to_reports_button.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.extract_button.setEnabled(True)
        if self.reports_page:
            self.reports_page.add_report("Meta Tags Analysis", report_text)

    def show_error(self, message):
        # Explanatory comment: Displays error messages in the UI
        self.result_area.setText(f"❌ Error: {message}")
        self.progress_bar.setVisible(False)
        self.extract_button.setEnabled(True)

    def reset_page(self):
        # Explanatory comment: Resets the page to its initial state
        self.url_input.clear()
        self.result_area.clear()
        self.progress_bar.setVisible(False)
        self.progress_bar.setValue(0)
        self.progress_label.setText("Processing: 0%")
        self.save_button.setEnabled(False)
        self.send_to_reports_button.setEnabled(False)
        self.report_text = None

    def save_report(self, format_type):
        # Explanatory comment: Handles saving the report in various formats
        if not self.report_text:
            QMessageBox.warning(self, "⚠️ Warning", "No data to save. Extract Meta Tags first!")
            return

        file_types = {
            "txt": "Text Files (*.txt)",
            "pdf": "PDF Files (*.pdf)",
            "json": "JSON Files (*.json)",
            "csv": "CSV Files (*.csv)",
            "xlsx": "Excel Files (*.xlsx)"
        }

        file_path, _ = QFileDialog.getSaveFileName(self, "📂 Save Report", "", file_types[format_type])
        if not file_path:
            return

        try:
            if format_type == "txt":
                with open(file_path, "w", encoding="utf-8") as file:
                    file.write(self.report_text)
            elif format_type == "pdf":
                from reportlab.pdfgen import canvas
                from reportlab.lib.pagesizes import letter

                # Explanatory comment: Creating a PDF using ReportLab for better UTF-8 support
                c = canvas.Canvas(file_path, pagesize=letter)
                c.setFont("Helvetica", 12)  # Explanatory comment: Using a supported font
                y = 750  # Explanatory comment: Starting vertical position
                lines = self.report_text.split("\n")
                for line in lines:
                    if line.strip():  # Explanatory comment: Skipping empty lines
                        c.drawString(50, y, line)  # Explanatory comment: Drawing text
                        y -= 15  # Explanatory comment: Moving down
                        if y < 50:  # Explanatory comment: Adding a new page if needed
                            c.showPage()
                            y = 750
                c.save()
            elif format_type == "json":
                lines = self.report_text.split("\n")
                data = {"url": self.url_input.text().strip(), "meta_tags": []}
                for line in lines:
                    if "🔹" in line:
                        name, content = line.split("🔹")[1].split(": ", 1)
                        data["meta_tags"].append({"name": name.strip(), "content": content.strip()})
                with open(file_path, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=4)
            elif format_type == "csv":
                lines = self.report_text.split("\n")
                data = [{"name": line.split("🔹")[1].split(": ", 1)[0].strip(),
                         "content": line.split("🔹")[1].split(": ", 1)[1].strip()}
                        for line in lines if "🔹" in line]
                with open(file_path, "w", newline='', encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=["name", "content"])
                    writer.writeheader()
                    writer.writerows(data)
            elif format_type == "xlsx":
                if pd is None:
                    raise ImportError(
                        "pandas and openpyxl are required for Excel export. Install them using 'pip install pandas openpyxl'.")
                lines = self.report_text.split("\n")
                data = [{"name": line.split("🔹")[1].split(": ", 1)[0].strip(),
                         "content": line.split("🔹")[1].split(": ", 1)[1].strip()}
                        for line in lines if "🔹" in line]
                df = pd.DataFrame(data)
                df.to_excel(file_path, index=False)

            QMessageBox.information(self, "✅ Success", f"Report saved successfully as {format_type.upper()}.")
        except Exception as e:
            QMessageBox.critical(self, "❌ Error", f"Error while saving report: {str(e)}")

    def send_report_to_reports_page(self):
        # Explanatory comment: Sends the report to the reports page with a user-defined name
        if not self.report_text:
            QMessageBox.warning(self, "⚠️ Warning", "No data to send. Extract Meta Tags first!")
            return

        report_name, ok = QInputDialog.getText(self, "📄 Report Name", "Enter a name for this report:")
        if ok and report_name.strip():
            report_content = self.report_text
            self.reports_page.add_report(report_name.strip(), report_content)
            QMessageBox.information(self, "✅ Success", "Report sent to Reports Page!")


if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    import sys

    # إنشاء تطبيق PyQt
    app = QApplication(sys.argv)

    # إنشاء نافذة Meta Tags Analyzer (بدون ارتباط بصفحة التقارير أو إشارة الوضع الداكن لأغراض الاختبار)
    window = MetaTagsPage(reports_page=None, dark_mode_signal=None)
    window.show()

    # تشغيل التطبيق
    sys.exit(app.exec())