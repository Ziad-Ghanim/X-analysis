# links_analyzer.py
import requests
import time
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin
from PyQt6.QtGui import QBrush, QColor
from fpdf import FPDF
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QUrl
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, 
    QMessageBox, QFileDialog, QInputDialog, QProgressBar, QMenu, QTableWidget, 
    QTableWidgetItem, QHeaderView
)
import json
import csv
try:
    import pandas as pd
except ImportError:
    pd = None
from PyQt6.QtGui import QDesktopServices

# Thread class for analyzing internal/external links
class InternalLinksAnalyzerThread(QThread):
    progress = pyqtSignal(int)
    result = pyqtSignal(list)
    error = pyqtSignal(str)

    def __init__(self, url, link_type):
        super().__init__()
        self.url = url
        self.link_type = link_type  # "internal" or "external"

    def run(self):
        try:
            headers = {"User-Agent": "Mozilla/5.0"}
            response = requests.get(self.url, headers=headers, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            links = soup.find_all('a', href=True)

            base_domain = urlparse(self.url).netloc
            link_data = []

            for i, link in enumerate(links):
                href = link['href']
                full_url = urljoin(self.url, href)
                parsed_href = urlparse(full_url)
                is_internal = (parsed_href.netloc == base_domain or not parsed_href.netloc)
                if (self.link_type == "internal" and is_internal) or (self.link_type == "external" and not is_internal):
                    link_data.append({
                        "url": full_url,
                        "text": link.get_text(strip=True) or "No text"
                    })
                self.progress.emit(int((i + 1) / len(links) * 100) if links else 100)

            self.result.emit(link_data)
        except requests.RequestException as e:
            self.error.emit(f"Failed to fetch website: {str(e)}")
        except Exception as e:
            self.error.emit(f"Error during analysis: {str(e)}")

# UI class for the Internal/External Links Analyzer tab
class InternalLinksAnalyzerTab(QWidget):
    def __init__(self, reports_page=None, dark_mode_signal=None):
        super().__init__()
        self.reports_page = reports_page
        self.report_text = None
        self.is_dark_mode = False
        self.link_type = None
        self.progress_bar = QProgressBar()
        self.progress_label = QLabel("Processing: Waiting...")
        if dark_mode_signal:
            self.dark_mode_signal = dark_mode_signal
            self.dark_mode_signal.connect(self.update_style)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        self.title_label = QLabel("🔗 Internal & External Link Analysis")
        self.update_title_style()
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.title_label)

        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Enter website URL (e.g., https://example.com)")
        self.url_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px;")
        layout.addWidget(self.url_input)

        link_type_layout = QHBoxLayout()
        self.link_type_button = QPushButton("Select Link Type")
        self.link_type_button.setStyleSheet(
            "background-color: #95a5a6; color: white; font-weight: bold; padding: 8px; border-radius: 4px; max-width: 140px")
        self.link_type_menu = QMenu(self)
        self.link_type_menu.addAction("Internal Links", lambda: self.set_link_type("internal"))
        self.link_type_menu.addAction("External Links", lambda: self.set_link_type("external"))
        self.link_type_button.setMenu(self.link_type_menu)
        self.link_type_button.setCursor(Qt.CursorShape.PointingHandCursor)
        link_type_layout.addWidget(self.link_type_button)
        layout.addLayout(link_type_layout)

        control_layout = QHBoxLayout()
        self.analyze_button = QPushButton("🚀 Link Analysis")
        self.analyze_button.setStyleSheet(
            "background-color: #3498db; color: white; font-weight: bold; padding: 8px; border-radius: 4px;")
        self.analyze_button.clicked.connect(self.analyze_links)
        self.analyze_button.setCursor(Qt.CursorShape.PointingHandCursor)
        control_layout.addWidget(self.analyze_button)

        self.refresh_button = QPushButton("⭮")
        self.refresh_button.setStyleSheet(
            "background-color: #95a5a6; color: white; font-size: 16px; padding: 5px; border-radius: 4px; max-width: 40px;")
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

        self.result_table = QTableWidget()
        self.result_table.setColumnCount(2)
        self.result_table.setHorizontalHeaderLabels(["URL", "Link Text"])
        self.result_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.update_table_style()
        layout.addWidget(self.result_table)

        button_layout = QHBoxLayout()
        self.save_button = QPushButton("💾 Save As")
        self.save_button.setStyleSheet(
            "background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;")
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
        self.send_to_reports_button.setStyleSheet(
            "background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;")
        self.send_to_reports_button.clicked.connect(self.send_report_to_reports_page)
        self.send_to_reports_button.setEnabled(False)
        self.send_to_reports_button.setCursor(Qt.CursorShape.PointingHandCursor)
        button_layout.addWidget(self.send_to_reports_button)

        layout.addLayout(button_layout)
        self.setLayout(layout)

    def update_style(self, is_dark_mode):
        self.is_dark_mode = is_dark_mode
        self.update_title_style()
        self.update_progress_style()
        self.update_table_style()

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

    def update_table_style(self):
        self.result_table.setStyleSheet(
            """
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
        self.result_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    def set_link_type(self, link_type):
        self.link_type = link_type
        self.link_type_button.setText(f"Selected: {self.link_type.capitalize()} Links")

    def analyze_links(self):
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Warning", "Please enter a website URL.")
            return
        if not self.link_type:
            QMessageBox.warning(self, "Warning", "Please select a link type (Internal or External).")
            return

        self.progress_bar.setVisible(True)
        self.progress_label.setText("Processing: Fetching data...")
        self.progress_bar.setValue(0)
        self.analyze_button.setEnabled(False)
        self.result_table.clearContents()
        self.result_table.setRowCount(0)

        self.worker = InternalLinksAnalyzerThread(url, self.link_type)
        self.worker.progress.connect(self.update_progress)
        self.worker.result.connect(self.display_results)
        self.worker.error.connect(self.show_error)
        self.worker.start()

    def update_progress(self, value):
        self.progress_bar.setValue(value)
        self.progress_label.setText(f"Processing: {value}%")

    def display_results(self, link_data):
        self.report_text = "\n".join([f"{item['url']} - {item['text']}" for item in link_data])
        self.result_table.setRowCount(len(link_data) + 1)  # +1 for total links row

        total_item = QTableWidgetItem(f"Total Links: {len(link_data)}")
        total_item.setFlags(total_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        self.result_table.setItem(0, 0, total_item)
        self.result_table.setItem(0, 1, QTableWidgetItem(""))

        for row, item in enumerate(link_data, 1):
            url_item = QTableWidgetItem(item["url"])
            url_item.setForeground(QBrush(QColor("blue")))
            url_item.setFlags(url_item.flags() | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)
            url_item.setData(Qt.ItemDataRole.UserRole, item["url"])

            text_item = QTableWidgetItem(item["text"])

            self.result_table.setItem(row, 0, url_item)
            self.result_table.setItem(row, 1, text_item)

        self.result_table.cellClicked.connect(self.open_url)

        self.save_button.setEnabled(True)
        self.send_to_reports_button.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.progress_label.setText("Processing: Waiting...")
        self.analyze_button.setEnabled(True)
        if self.reports_page:
            self.reports_page.add_report(f"{self.link_type.capitalize()} Link Analysis", self.report_text)

    def open_url(self, row, column):
        if column == 0:
            item = self.result_table.item(row, column)
            if item:
                url = item.data(Qt.ItemDataRole.UserRole)
                if url:
                    QDesktopServices.openUrl(QUrl(url))

    def show_error(self, message):
        self.result_table.clearContents()
        self.result_table.setRowCount(0)
        QMessageBox.critical(self, "Error", message)
        self.progress_bar.setVisible(False)
        self.progress_label.setText("Processing: Waiting...")
        self.analyze_button.setEnabled(True)

    def reset_page(self):
        self.url_input.clear()
        self.result_table.clearContents()
        self.result_table.setRowCount(0)
        self.progress_bar.setVisible(False)
        self.progress_label.setText("Processing: Waiting...")
        self.save_button.setEnabled(False)
        self.send_to_reports_button.setEnabled(False)
        self.link_type = None
        self.link_type_button.setText("Select Link Type")
        self.report_text = None

    def save_report(self, format_type):
        if not self.report_text:
            QMessageBox.warning(self, "Warning", "No report to save. Analyze links first.")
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
                data = [{"url": item["url"], "text": item["text"]} for item in self.result_table_data()]
                with open(file_path, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=4)
            elif format_type == "csv":
                data = [{"url": item["url"], "text": item["text"]} for item in self.result_table_data()]
                with open(file_path, "w", newline='', encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=["url", "text"])
                    writer.writeheader()
                    writer.writerows(data)
            elif format_type == "xlsx":
                if pd is None:
                    raise ImportError("pandas and openpyxl are required for Excel export. Install them using 'pip install pandas openpyxl'.")
                data = [{"url": item["url"], "text": item["text"]} for item in self.result_table_data()]
                df = pd.DataFrame(data)
                df.to_excel(file_path, index=False)
            QMessageBox.information(self, "✅ Success", f"Report saved as {format_type.upper()}.")
        except Exception as e:
            QMessageBox.critical(self, "❌ Error", f"Error while saving report: {str(e)}")

    def result_table_data(self):
        data = []
        for row in range(1, self.result_table.rowCount()):  # Skip the total links row
            url = self.result_table.item(row, 0).text() if self.result_table.item(row, 0) else ""
            text = self.result_table.item(row, 1).text() if self.result_table.item(row, 1) else ""
            data.append({"url": url, "text": text})
        return data

    def send_report_to_reports_page(self):
        if not self.report_text:
            QMessageBox.warning(self, "Warning", "No report to send. Analyze links first.")
            return
        report_name, ok = QInputDialog.getText(self, "Report Name", "Enter a name for this report:")
        if ok and report_name.strip() and self.reports_page:
            self.reports_page.add_report(report_name.strip(), self.report_text)
            QMessageBox.information(self, "✅ Success", "Report sent to Reports Page!")

if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    import sys
    app = QApplication(sys.argv)
    window = InternalLinksAnalyzerTab(reports_page=None, dark_mode_signal=None)
    window.show()
    sys.exit(app.exec())