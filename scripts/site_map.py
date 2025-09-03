# Explanatory comment: Importing libraries for JSON handling, HTTP requests, URL parsing, HTML parsing, async operations, PyQt6 GUI components, threading, time, random, logging, CSV handling, typing, and datetime
import json
import requests
from urllib.parse import urlparse
from bs4 import BeautifulSoup
import aiohttp
import asyncio
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox, QFileDialog, QInputDialog,
    QHBoxLayout, QProgressBar, QTableWidget, QTableWidgetItem, QHeaderView, QMenu, QLabel as QtLabel, QApplication
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QColor
import time
import random
import logging
import sys
import csv
from typing import List, Dict
from datetime import datetime

# Explanatory comment: Attempting to import pandas for Excel export, with a fallback if not installed
try:
    import pandas as pd
except ImportError:
    pd = None

# Explanatory comment: Setting up a logger for debugging and error tracking
logger = logging.getLogger(__name__)

# Explanatory comment: List of user agents to rotate for web requests to mimic different browsers
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    # ... (يمكن إضافة المزيد من User Agents إذا لزم الأمر)
]

# Explanatory comment: UI class for analyzing sitemap files using PyQt6
class SitemapAnalyzerPage(QWidget):
    """Explanatory comment: Class for the Sitemap Analyzer interface using PyQt6."""
    progress_updated = pyqtSignal(int, str)  # Explanatory comment: Signal to update progress UI

    def __init__(self, reports_page, dark_mode_signal=None):
        super().__init__()
        self.reports_page = reports_page
        self.report_text = None
        self.is_dark_mode = False
        self.sitemap_urls = []  # Explanatory comment: Stores sitemap URL data
        if dark_mode_signal:
            self.dark_mode_signal = dark_mode_signal
            self.dark_mode_signal.connect(self.update_style)
        self.init_ui()
        self.progress_updated.connect(self.update_progress_bar)

    def init_ui(self):
        """Explanatory comment: Initializes the user interface."""
        layout = QVBoxLayout()
        self.title_label = QLabel("🗺️ Professional Sitemap Analyzer")
        self.update_title_style()
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.title_label)

        # Explanatory comment: Input field for URL
        form_layout = QVBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Enter website URL (e.g., https://example.com)")
        self.url_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px; font-size: 14px;")
        form_layout.addWidget(QLabel("Website URL:"))
        form_layout.addWidget(self.url_input)
        layout.addLayout(form_layout)

        control_layout = QHBoxLayout()
        self.analyze_button = QPushButton("🚀 Analyze Sitemap")
        self.analyze_button.setStyleSheet("""
            background-color: #3498db; 
            color: white; 
            font-weight: bold; 
            padding: 8px; 
            border-radius: 4px;
        """)
        self.analyze_button.clicked.connect(self.analyze_sitemap)
        self.analyze_button.setCursor(Qt.CursorShape.PointingHandCursor)
        control_layout.addWidget(self.analyze_button)

        self.refresh_button = QPushButton("⭮")
        self.refresh_button.setStyleSheet("""
            background-color: #95a5a6; 
            color: white; 
            font-size: 16px; 
            padding: 5px; 
            border-radius: 4px; 
            max-width: 40px;
        """)
        self.refresh_button.setToolTip("Reset Page")
        self.refresh_button.clicked.connect(self.reset_page)
        self.refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        control_layout.addWidget(self.refresh_button)

        layout.addLayout(control_layout)

        self.progress_label = QtLabel("Processing: 0 URLs")
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.progress_label.setStyleSheet(
            "color: #ffffff;" if self.is_dark_mode else "color: #2c3e50; font-size: 14px;")
        layout.addWidget(self.progress_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setStyleSheet("""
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
        """ if not self.is_dark_mode else """
            QProgressBar {
                border: 2px solid #bdc3c7;
                border-radius: 5px;
                background-color: #2c3e50;
                height: 20px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #2ecc71;
                border-radius: 3px;
                width: 10px;
                margin: 0.5px;
            }
        """)
        layout.addWidget(self.progress_bar)

        self.sitemap_table = QTableWidget()
        self.sitemap_table.setColumnCount(5)
        self.sitemap_table.setHorizontalHeaderLabels(["URL", "Status", "Type", "Entries", "Visibility"])
        self.sitemap_table.setColumnWidth(0, 500)
        self.sitemap_table.setColumnWidth(1, 220)
        self.sitemap_table.setColumnWidth(2, 220)
        self.sitemap_table.setColumnWidth(3, 200)
        self.sitemap_table.setColumnWidth(4, 200)
        self.update_table_style()
        self.sitemap_table.itemClicked.connect(self.open_link)  # Explanatory comment: Adds click response
        layout.addWidget(self.sitemap_table)

        self.result_area = QTextEdit()
        self.result_area.setReadOnly(True)
        self.update_result_area_style()
        layout.addWidget(self.result_area)

        button_layout = QHBoxLayout()
        self.save_button = QPushButton("💾 Save As")
        self.save_button.setStyleSheet("""
            background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;
        """)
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
        self.send_to_reports_button.setStyleSheet("""
            background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;
        """)
        self.send_to_reports_button.clicked.connect(self.send_report_to_reports_page)
        self.send_to_reports_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.send_to_reports_button.setEnabled(False)
        button_layout.addWidget(self.send_to_reports_button)

        layout.addLayout(button_layout)
        self.setLayout(layout)

    def update_style(self, is_dark_mode: bool) -> None:
        # Explanatory comment: Updates UI styles based on dark mode setting
        self.is_dark_mode = is_dark_mode
        self.update_title_style()
        self.update_table_style()
        self.update_result_area_style()
        self.update_progress_style()

    def update_title_style(self) -> None:
        self.title_label.setStyleSheet(
            "font-size: 20px; font-weight: bold; color: #ffffff;" if self.is_dark_mode else "font-size: 20px; font-weight: bold; color: #2c3e50;"
        )

    def update_table_style(self) -> None:
        self.sitemap_table.setStyleSheet("""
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
        """)

    def update_result_area_style(self) -> None:
        self.result_area.setStyleSheet(
            "padding: 10px; border: 1px solid #bdc3c7; font-family: Consolas; background-color: #2c3e50; color: #ffffff;"
            if self.is_dark_mode else
            "padding: 10px; border: 1px solid #ecf0f1; font-family: Consolas;"
        )

    def update_progress_style(self) -> None:
        self.progress_bar.setStyleSheet("""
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
        """ if not self.is_dark_mode else """
            QProgressBar {
                border: 2px solid #bdc3c7;
                border-radius: 5px;
                background-color: #2c3e50;
                height: 20px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #2ecc71;
                border-radius: 3px;
                width: 10px;
                margin: 0.5px;
            }
        """)
        self.progress_label.setStyleSheet("color: #ffffff;" if self.is_dark_mode else "color: #2c3e50;")

    async def analyze_sitemap_async(self, url: str) -> List[Dict]:
        """Explanatory comment: Analyzes a sitemap and extracts URLs with additional details, increasing crawl depth."""
        self.sitemap_urls = []
        target_domain = urlparse(url).netloc
        sitemap_url = f"https://{target_domain}/sitemap.xml"

        # Explanatory comment: Extracting URLs from sitemap
        sitemap_entries = await self.fetch_sitemap_urls(sitemap_url)
        total_urls = len(sitemap_entries)
        processed_urls = 0

        self.progress_updated.emit(10, f"Found {total_urls} URLs in Sitemap")

        # Explanatory comment: Processing each sitemap entry
        async with aiohttp.ClientSession() as session:
            tasks = []
            for entry in sitemap_entries:
                tasks.append(self.process_sitemap_entry(session, entry))
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for result in results:
                if isinstance(result, dict):
                    self.sitemap_urls.append(result)
                processed_urls += 1
                progress = 10 + int((processed_urls / total_urls) * 80)  # Explanatory comment: Progress from 10% to 90%
                self.progress_updated.emit(progress, f"Processing: {processed_urls}/{total_urls} URLs")

        return self.sitemap_urls

    async def fetch_sitemap_urls(self, sitemap_url: str) -> List[Dict]:
        """Explanatory comment: Extracts URLs from a sitemap with additional details."""
        sitemap_entries = []
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(sitemap_url, headers={'User-Agent': random.choice(USER_AGENTS)}, timeout=20) as response:
                    if response.status == 200:
                        text = await response.text()
                        soup = BeautifulSoup(text, 'xml')
                        urls = soup.find_all('url')
                        for url in urls:
                            loc = url.find('loc').text.strip() if url.find('loc') else ""
                            lastmod = url.find('lastmod').text.strip() if url.find('lastmod') else "N/A"
                            changefreq = url.find('changefreq').text.strip() if url.find('changefreq') else "N/A"
                            priority = url.find('priority').text.strip() if url.find('priority') else "0.5"
                            sitemap_entries.append({
                                "url": loc,
                                "last_modified": lastmod,
                                "changefreq": changefreq,
                                "priority": priority
                            })
                        logger.info(f"Extracted {len(sitemap_entries)} URLs from {sitemap_url}")
                    else:
                        logger.warning(f"Sitemap not found at {sitemap_url} (Status: {response.status})")
        except Exception as e:
            logger.error(f"Error fetching sitemap {sitemap_url}: {str(e)}")
        return sitemap_entries

    async def process_sitemap_entry(self, session, entry: Dict) -> Dict:
        """Explanatory comment: Processes each sitemap entry and checks new fields."""
        url = entry["url"]
        try:
            async with session.get(url, headers={'User-Agent': random.choice(USER_AGENTS)}, timeout=10) as response:
                status = "Active" if response.status == 200 else "Inactive"
                content_type = response.headers.get('Content-Type', 'Unknown').split(';')[0]
                soup = BeautifulSoup(await response.text(), 'html.parser')
                entries = len(soup.find_all()) if soup else 0
                visibility = "Public" if "index" in (soup.find('meta', {'name': 'robots'})['content'] if soup.find('meta', {'name': 'robots'}) else "") else "Private"

                return {
                    "url": url,
                    "status": status,
                    "type": content_type,
                    "entries": str(entries),
                    "visibility": visibility
                }
        except Exception as e:
            logger.error(f"Error processing URL {url}: {str(e)}")
            return {
                "url": url,
                "status": "Error",
                "type": "Unknown",
                "entries": "0",
                "visibility": "Unknown"
            }

    def update_progress_bar(self, value: int, text: str) -> None:
        # Explanatory comment: Updates progress bar and label during processing
        self.progress_bar.setValue(value)
        self.progress_label.setText(text)
        from PyQt6.QtWidgets import QApplication
        QApplication.processEvents()

    def analyze_sitemap(self) -> None:
        # Explanatory comment: Initiates sitemap analysis
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Warning", "Please enter a website URL.")
            return
        if not url.startswith(('http://', 'https://')):
            url = f"https://{url}"
            self.url_input.setText(url)

        # Explanatory comment: Validating URL before analysis
        try:
            headers = {'User-Agent': random.choice(USER_AGENTS)}
            response = requests.get(url, headers=headers, timeout=5, stream=False)
            if response.status_code != 200:
                QMessageBox.warning(self, "Invalid URL", f"The URL '{url}' is invalid or returned status code {response.status_code}. Please check the URL and try again.")
                return
        except requests.RequestException as e:
            QMessageBox.warning(self, "Invalid URL", f"The URL '{url}' is invalid or unreachable: {str(e)}. Please check the URL and try again.")
            return

        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.analyze_button.setEnabled(False)
        self.sitemap_table.clearContents()
        self.sitemap_table.setRowCount(0)
        self.result_area.clear()
        logger.info(f"Starting sitemap analysis for {url}")

        self.analyze_thread = QThread()
        self.analyzer = SitemapAnalyzer(self)
        self.analyzer.moveToThread(self.analyze_thread)
        self.analyze_thread.started.connect(lambda: self.analyzer.analyze(url))
        self.analyzer.finished.connect(self.analyze_thread.quit)
        self.analyzer.finished.connect(self.analyze_thread.deleteLater)
        self.analyzer.progress_updated.connect(self.update_progress_bar)
        self.analyze_thread.finished.connect(self.finish_analysis)
        self.analyze_thread.start()

    def finish_analysis(self) -> None:
        # Explanatory comment: Finalizes analysis and prepares results
        total_urls = len(self.sitemap_urls)
        unique_urls = list({entry["url"]: entry for entry in self.sitemap_urls}.values())

        stats = {
            "url": f"Total URLs Found: {total_urls}",
            "status": "",
            "type": "",
            "entries": "",
            "visibility": ""
        }

        all_urls = sorted(unique_urls, key=lambda x: x["url"])
        all_urls.insert(0, stats)
        self.progress_updated.emit(90, f"Preparing results: {len(all_urls)} URLs")
        self.display_results(all_urls, total_urls)

    def display_results(self, urls: List[Dict], total_urls: int) -> None:
        # Explanatory comment: Displays analysis results in table and text area
        try:
            logger.info(f"Displaying {len(urls)} URLs")
            self.sitemap_table.setRowCount(len(urls))
            for row, entry in enumerate(urls):
                if "Total URLs Found" in entry["url"]:
                    items = [entry["url"], "", "", "", ""]
                else:
                    items = [
                        entry["url"],
                        entry["status"],
                        entry["type"],
                        entry["entries"],
                        entry["visibility"]
                    ]
                for col, item in enumerate(items):
                    table_item = QTableWidgetItem(str(item) if item else "N/A")
                    if col == 0 and "Total URLs Found" not in entry["url"]:  # Explanatory comment: "URL" column (link)
                        table_item.setData(Qt.ItemDataRole.UserRole, entry["url"])  # Explanatory comment: Stores full URL
                        table_item.setForeground(QColor("blue"))  # Explanatory comment: Makes text blue
                        table_item.setFont(table_item.font())  # Explanatory comment: Ensures formatting persists
                    self.sitemap_table.setItem(row, col, table_item)

            self.report_text = "\n".join([
                f"Report: Sitemap Analysis - {self.url_input.text().strip()}\n{'=' * 60}\n" +
                "\n".join([f"{i + 1}. {u['url']} | Status: {u['status']} | Type: {u['type']} | Entries: {u['entries']} | Visibility: {u['visibility']}"
                           for i, u in enumerate(u for u in urls if "Total URLs Found" not in u['url'])])
            ])

            self.result_area.setText(
                f"🗺️ Sitemap Overview for {self.url_input.text().strip()}\n{'=' * 60}\n"
                f"{urls[0]['url']}\n"
                f"Total URLs Found: {total_urls}\n"
                f"\n💡 Recommendations:\n"
                f"- Ensure all critical URLs are indexed.\n"
                f"- Update sitemap.xml regularly for better crawlability.\n"
            )

            self.progress_updated.emit(100, f"Results displayed: {len(urls)} URLs")
            self.progress_bar.setVisible(False)
            self.analyze_button.setEnabled(True)
            self.save_button.setEnabled(total_urls > 0)
            self.send_to_reports_button.setEnabled(total_urls > 0)
            logger.info("Results displayed successfully")
        except Exception as e:
            logger.error(f"Error displaying results: {str(e)}")
            self.show_error(f"Error displaying results: {str(e)}")

    def show_error(self, message: str) -> None:
        # Explanatory comment: Displays error messages
        self.result_area.setText(f"❌ Error: {message}")
        self.progress_bar.setVisible(False)
        self.progress_bar.setValue(0)
        self.analyze_button.setEnabled(True)
        logger.error(f"Error shown: {message}")

    def save_report(self, format_type: str) -> None:
        # Explanatory comment: Saves the report in specified format
        if not self.report_text:
            QMessageBox.warning(self, "Warning", "No report to save.")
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
                from fpdf import FPDF
                pdf = FPDF()
                pdf.add_page()
                pdf.set_font("Arial", size=10)
                pdf.multi_cell(0, 5, self.report_text.encode('latin-1', 'replace').decode('latin-1'))
                pdf.output(file_path)
            elif format_type == "json":
                data = [{"url": u["url"], "status": u["status"], "type": u["type"], "entries": u["entries"], "visibility": u["visibility"]}
                        for u in self.sitemap_urls if "Total URLs Found" not in u["url"]]
                with open(file_path, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=4)
            elif format_type == "csv":
                data = [{"url": u["url"], "status": u["status"], "type": u["type"], "entries": u["entries"], "visibility": u["visibility"]}
                        for u in self.sitemap_urls if "Total URLs Found" not in u["url"]]
                with open(file_path, "w", newline='', encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=["url", "status", "type", "entries", "visibility"])
                    writer.writeheader()
                    writer.writerows(data)
            elif format_type == "xlsx":
                if pd is None:
                    raise ImportError(
                        "pandas and openpyxl are required for Excel export. Install them using 'pip install pandas openpyxl'.")
                data = [{"url": u["url"], "status": u["status"], "type": u["type"], "entries": u["entries"], "visibility": u["visibility"]}
                        for u in self.sitemap_urls if "Total URLs Found" not in u["url"]]
                df = pd.DataFrame(data)
                df.to_excel(file_path, index=False)

            QMessageBox.information(self, "✅ Success", f"Report saved as {format_type.upper()}.")
        except Exception as e:
            QMessageBox.critical(self, "❌ Error", f"Failed to save report as {format_type.upper()}: {str(e)}")

    def send_report_to_reports_page(self) -> None:
        # Explanatory comment: Sends the report to the reports page
        if not self.report_text:
            QMessageBox.warning(self, "Warning", "No report to send.")
            return
        report_name, ok = QInputDialog.getText(self, "Report Name", "Enter a name for this report:")
        if ok and report_name.strip() and self.reports_page:
            self.reports_page.add_report(report_name.strip(), self.report_text)
            QMessageBox.information(self, "✅ Success", "Report sent to Reports Page!")

    def reset_page(self) -> None:
        """Explanatory comment: Clears URL field and result area only."""
        self.url_input.clear()
        self.sitemap_table.clearContents()
        self.sitemap_table.setRowCount(0)
        self.result_area.clear()
        logger.info("URL field and results cleared successfully.")

    def open_link(self, item):
        """Explanatory comment: Opens the URL when clicked."""
        if item.column() == 0:  # Explanatory comment: "URL" column
            url = item.data(Qt.ItemDataRole.UserRole)
            if url and url.startswith(('http://', 'https://')):
                from PyQt6.QtGui import QDesktopServices
                from PyQt6.QtCore import QUrl
                QDesktopServices.openUrl(QUrl(url))
            else:
                QMessageBox.warning(self, "Warning", "Invalid URL or not clickable.")

# Explanatory comment: Dummy class to simulate a reports page for standalone testing
class DummyReportsPage:
    def add_report(self, name: str, content: str) -> None:
        logger.info(f"Report '{name}' added with content:\n{content}")

# Explanatory comment: Thread class for running sitemap analysis asynchronously
class SitemapAnalyzer(QThread):
    finished = pyqtSignal()
    progress_updated = pyqtSignal(int, str)

    def __init__(self, parent):
        super().__init__()
        self.parent = parent
        self.url = None

    def analyze(self, url: str) -> None:
        # Explanatory comment: Initiates analysis with specified URL
        self.url = url
        asyncio.run(self.run_analysis())

    async def run_analysis(self) -> None:
        # Explanatory comment: Runs the asynchronous analysis and updates parent sitemap URLs
        self.parent.sitemap_urls = await self.parent.analyze_sitemap_async(self.url)
        self.finished.emit()

if __name__ == "__main__":
    # Explanatory comment: Setting up basic logging configuration
    logging.basicConfig(level=logging.INFO)

    # Explanatory comment: Creating the PyQt6 application instance
    app = QApplication(sys.argv)

    # Explanatory comment: Creating a dummy reports page for standalone mode
    reports_page = DummyReportsPage()

    # Explanatory comment: Creating and showing the SitemapAnalyzerPage window
    window = SitemapAnalyzerPage(reports_page=reports_page)
    window.show()

    # Explanatory comment: Starting the application event loop
    sys.exit(app.exec())