import json  # Import json module for JSON file handling
import requests  # Import requests module for synchronous HTTP requests
from urllib.parse import urlparse, urljoin  # Import URL parsing utilities
from bs4 import BeautifulSoup  # Import BeautifulSoup for HTML parsing
import aiohttp  # Import aiohttp for asynchronous HTTP requests
import asyncio  # Import asyncio for asynchronous operations
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox, QFileDialog, QInputDialog,
    QHBoxLayout, QProgressBar, QTableWidget, QTableWidgetItem, QHeaderView, QMenu, QLabel as QtLabel
)  # Import PyQt6 widgets for GUI construction
from PyQt6.QtCore import Qt, QThread, pyqtSignal  # Import PyQt6 core classes for threading and signals
import time  # Import time module (unused in this code but imported)
import random  # Import random module for selecting user agents
import logging  # Import logging module for error and debug logging
import sys  # Import sys module (used in main block)
import csv  # Import csv module for CSV file handling
from typing import List, Dict  # Import typing hints for better code readability

try:
    import pandas as pd  # Attempt to import pandas for Excel file handling
except ImportError:
    pd = None  # Set pandas to None if import fails

logger = logging.getLogger(__name__)  # Initialize logger for this module

# List of User Agents for simulating different browsers/devices
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
]

class CrawlerabilityTestPage(QWidget):
    progress_updated = pyqtSignal(int, str)  # Signal to update progress with percentage and message

    def __init__(self, reports_page, dark_mode_signal=None):
        super().__init__()  # Call parent class (QWidget) constructor
        self.reports_page = reports_page  # Reference to Reports page for sending reports
        self.report_text = None  # Store generated report text
        self.is_dark_mode = False  # Track dark mode state (default: off)
        self.crawl_results = []  # List to store crawl results
        self.visited_urls = set()  # Set to track visited URLs
        self.total_pages_to_crawl = 0  # Counter for total pages to crawl
        if dark_mode_signal:  # If dark mode signal provided
            self.dark_mode_signal = dark_mode_signal  # Store signal
            self.dark_mode_signal.connect(self.update_style)  # Connect signal to style update
        self.init_ui()  # Initialize UI
        self.progress_updated.connect(self.update_progress_bar)  # Connect progress signal to update method

    def init_ui(self):
        """Initialize the user interface"""
        layout = QVBoxLayout()  # Main vertical layout

        # Title
        self.title_label = QLabel("🕷️ Crawlerability Test")  # Title with spider emoji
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
        self.analyze_button = QPushButton("🚀 Test Crawlerability")  # Button to start crawl test
        self.analyze_button.setStyleSheet("""
            background-color: #3498db; 
            color: white; 
            font-weight: bold; 
            padding: 8px; 
            border-radius: 4px;
        """)  # Style button
        self.analyze_button.clicked.connect(self.test_crawlerability)  # Connect to test method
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

        # Progress label and bar
        self.progress_label = QtLabel("Crawling: 0/0 pages")  # Progress status label
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # Center-align label
        self.progress_label.setStyleSheet("color: #ffffff;" if self.is_dark_mode else "color: #2c3e50; font-size: 14px;")  # Initial style
        layout.addWidget(self.progress_label)  # Add label to layout

        self.progress_bar = QProgressBar()  # Progress bar widget
        self.progress_bar.setVisible(False)  # Hide initially
        self.update_progress_style()  # Apply initial style
        layout.addWidget(self.progress_bar)  # Add progress bar to layout

        # Crawl results table
        self.crawl_table = QTableWidget()  # Table for displaying crawl results
        self.crawl_table.setColumnCount(6)  # Set 6 columns
        self.crawl_table.setHorizontalHeaderLabels(
            ["#", "URL", "Status Code", "Crawlable", "Blocked by Robots.txt", "Recommendations"])  # Set column headers
        self.crawl_table.setColumnWidth(0, 30)  # Set column widths
        self.crawl_table.setColumnWidth(1, 450)
        self.crawl_table.setColumnWidth(2, 200)
        self.crawl_table.setColumnWidth(3, 200)
        self.crawl_table.setColumnWidth(4, 200)
        self.crawl_table.setColumnWidth(5, 220)
        self.update_table_style()  # Apply initial style
        layout.addWidget(self.crawl_table)  # Add table to layout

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
        self.save_button.setMenu(self.save_menu)  # Attach menu
        self.save_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor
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
        """Update crawl table style"""
        self.crawl_table.setStyleSheet("""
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
            "padding: 12px; border: 2px solid #bdc3c7; font-family: Consolas; background-color: #2c3e50; color: #ffffff; font-size: 16px; border-radius: 6px;"
            if self.is_dark_mode else
            "padding: 12px; border: 2px solid #ecf0f1; font-family: Consolas; font-size: 16px; border-radius: 6px;"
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

    async def test_crawlerability_async(self, url: str, max_depth: int = 2) -> List[Dict]:
        """Test crawlerability asynchronously"""
        self.crawl_results = []  # Clear previous crawl results
        self.visited_urls = set()  # Clear visited URLs
        self.total_pages_to_crawl = 0  # Reset total pages counter
        robots_rules = await self.fetch_robots_txt(url)  # Fetch robots.txt rules

        async def crawl_page(session, url: str, depth: int = 0):
            """Recursively crawl a page"""
            if depth > max_depth or url in self.visited_urls:  # Stop if depth exceeded or URL visited
                return
            self.visited_urls.add(url)  # Add URL to visited set
            self.total_pages_to_crawl += 1  # Increment total pages
            headers = {'User-Agent': random.choice(USER_AGENTS)}  # Random user agent
            try:
                async with session.get(url, headers=headers, timeout=20) as response:  # Fetch URL
                    status = response.status  # Get status code
                    text = await response.text() if status == 200 else ""  # Get text if successful
                    soup = BeautifulSoup(text, 'html.parser') if status == 200 else None  # Parse HTML if successful

                    crawlable = status == 200  # Determine if crawlable
                    blocked_by_robots = self.is_blocked_by_robots(url, robots_rules)  # Check robots.txt
                    recommendations = self.generate_recommendations(status, blocked_by_robots, soup)  # Generate recommendations

                    self.crawl_results.append({  # Add result to list
                        "url": url,
                        "status_code": status,
                        "crawlable": "Yes" if crawlable else "No",
                        "blocked_by_robots": "Yes" if blocked_by_robots else "No",
                        "recommendations": recommendations
                    })

                    progress = min(int((len(self.visited_urls) / (self.total_pages_to_crawl + 1)) * 80), 80)  # Calculate progress
                    self.progress_updated.emit(progress, f"Crawling: {len(self.visited_urls)} pages")  # Emit progress

                    if status == 200 and soup:  # If successful, crawl linked pages
                        links = [urljoin(url, a.get('href')) for a in soup.find_all('a', href=True)]  # Extract links
                        tasks = [crawl_page(session, link, depth + 1) for link in links
                                 if link not in self.visited_urls and depth < max_depth]  # Create crawl tasks
                        await asyncio.gather(*tasks)  # Execute tasks concurrently
            except Exception as e:  # Handle crawl errors
                logger.error(f"Error crawling {url}: {str(e)}")  # Log error
                self.crawl_results.append({  # Add error result
                    "url": url,
                    "status_code": "Error",
                    "crawlable": "No",
                    "blocked_by_robots": self.is_blocked_by_robots(url, robots_rules),
                    "recommendations": f"Error occurred: {str(e)}"
                })
                progress = min(int((len(self.visited_urls) / (self.total_pages_to_crawl + 1)) * 80), 80)  # Calculate progress
                self.progress_updated.emit(progress, f"Crawling: {len(self.visited_urls)} pages")  # Emit progress

        async with aiohttp.ClientSession() as session:  # Create async session
            await crawl_page(session, url)  # Start crawling from root URL

        self.progress_updated.emit(80, f"Crawling completed: {len(self.crawl_results)} pages")  # Emit completion
        return self.crawl_results  # Return crawl results

    async def fetch_robots_txt(self, url: str) -> List[str]:
        """Fetch and parse robots.txt asynchronously"""
        robots_url = f"{url}/robots.txt"  # Construct robots.txt URL
        try:
            async with aiohttp.ClientSession() as session:  # Create async session
                async with session.get(robots_url, headers={'User-Agent': random.choice(USER_AGENTS)}, timeout=10) as response:  # Fetch robots.txt
                    if response.status == 200:  # If successful
                        text = await response.text()  # Get text
                        return [line.strip() for line in text.splitlines() if line.strip() and not line.startswith('#')]  # Parse rules
        except Exception as e:  # Handle fetch errors
            logger.error(f"Error fetching robots.txt from {robots_url}: {str(e)}")  # Log error
        return []  # Return empty list on failure

    def is_blocked_by_robots(self, url: str, robots_rules: List[str]) -> bool:
        """Check if URL is blocked by robots.txt"""
        path = urlparse(url).path  # Get URL path
        for rule in robots_rules:  # Iterate over rules
            if rule.lower().startswith("disallow:"):  # Check for disallow rule
                disallowed_path = rule.split(":", 1)[1].strip()  # Extract path
                if disallowed_path and (path.startswith(disallowed_path) or disallowed_path == "/"):  # Check if path matches
                    return True
        return False  # Not blocked

    def generate_recommendations(self, status: int, blocked_by_robots: bool, soup: BeautifulSoup) -> str:
        """Generate crawlability recommendations"""
        recommendations = []  # List for recommendations
        if status != 200:  # Check for HTTP errors
            recommendations.append(f"Fix HTTP {status} error.")
        if blocked_by_robots:  # Check if blocked by robots.txt
            recommendations.append("Remove or adjust 'Disallow' rule in robots.txt.")
        if soup and not soup.find_all("a", href=True):  # Check for lack of links
            recommendations.append("Add internal links to improve crawlability.")
        return "; ".join(recommendations) if recommendations else "No issues detected."  # Join or default message

    def update_progress_bar(self, value: int, text: str) -> None:
        """Update progress bar and label"""
        self.progress_bar.setValue(value)  # Set progress value
        self.progress_label.setText(text)  # Update label text
        from PyQt6.QtWidgets import QApplication  # Import QApplication locally
        QApplication.processEvents()  # Process GUI events

    def test_crawlerability(self) -> None:
        """Initiate crawlerability test"""
        url = self.url_input.text().strip()  # Get URL
        if not url:  # Check if URL is empty
            QMessageBox.warning(self, "Warning", "Please enter a website URL.")  # Show warning
            return
        if not url.startswith(('http://', 'https://')):  # Ensure URL has protocol
            url = f"https://{url}"
            self.url_input.setText(url)  # Update input with protocol

        # Validate URL before crawling
        try:
            headers = {'User-Agent': random.choice(USER_AGENTS)}  # Random user agent
            response = requests.get(url, headers=headers, timeout=5, stream=False)  # Test URL
            if response.status_code != 200:  # Check status
                QMessageBox.warning(self, "Invalid URL", f"The URL '{url}' is invalid or returned status code {response.status_code}. Please check the URL and try again.")
                return
        except requests.RequestException as e:  # Handle request errors
            QMessageBox.warning(self, "Invalid URL", f"The URL '{url}' is invalid or unreachable: {str(e)}. Please check the URL and try again.")
            return

        self.progress_bar.setVisible(True)  # Show progress bar
        self.progress_bar.setValue(0)  # Reset progress
        self.analyze_button.setEnabled(False)  # Disable analyze button
        self.crawl_table.clearContents()  # Clear table
        self.crawl_table.setRowCount(0)  # Reset table rows
        self.result_area.clear()  # Clear result area
        self.total_pages_to_crawl = 0  # Reset counter
        logger.info(f"Starting crawlerability test for {url}")  # Log start

        self.crawl_thread = QThread()  # Create crawl thread
        self.crawler = CrawlabilityTester(self)  # Create crawler object
        self.crawler.moveToThread(self.crawl_thread)  # Move crawler to thread
        self.crawl_thread.started.connect(lambda: self.crawler.test(url, max_depth=2))  # Connect thread start to test
        self.crawler.finished.connect(self.crawl_thread.quit)  # Connect finish to thread quit
        self.crawler.finished.connect(self.crawl_thread.deleteLater)  # Clean up thread
        self.crawler.progress_updated.connect(self.update_progress_bar)  # Connect progress signal
        self.crawl_thread.finished.connect(self.finish_analysis)  # Connect thread finish to result display
        self.crawl_thread.start()  # Start thread

    def finish_analysis(self) -> None:
        """Finish analysis and prepare results"""
        total_pages = len(self.crawl_results)  # Get total pages crawled
        unique_pages = sorted(list({r["url"]: r for r in self.crawl_results}.values()), key=lambda x: x["url"])  # Get unique pages
        self.progress_updated.emit(90, f"Preparing results: {len(unique_pages)} pages")  # Emit progress update
        self.display_results(unique_pages, total_pages)  # Display results

    def display_results(self, results: List[Dict], total_pages: int) -> None:
        """Display crawlability test results"""
        try:
            # Filter results to show only crawlable pages in table
            crawlable_results = [r for r in results if r["crawlable"] == "Yes"]
            logger.info(f"Displaying {len(crawlable_results)} crawlable results")  # Log display start
            self.crawl_table.setRowCount(len(crawlable_results))  # Set table row count
            for row, result in enumerate(crawlable_results):  # Populate table
                items = [
                    str(row + 1), result["url"], str(result["status_code"]), result["crawlable"],
                    result["blocked_by_robots"], result["recommendations"]
                ]
                for col, item in enumerate(items):  # Add items to table
                    self.crawl_table.setItem(row, col, QTableWidgetItem(str(item) if item else "N/A"))

            # Generate full report text with all results
            self.report_text = "\n".join([
                f"Report: Crawlerability Test - {self.url_input.text().strip()}\n{'=' * 60}\n" +
                "\n".join([f"{i + 1}. {r['url']} | Status: {r['status_code']} | Crawlable: {r['crawlable']} | "
                           f"Blocked by Robots.txt: {r['blocked_by_robots']} | Recommendations: {r['recommendations']}"
                           for i, r in enumerate(results)])
            ])

            # Calculate statistics based on all results
            crawlable_count = sum(1 for r in results if r["crawlable"] == "Yes")  # Count crawlable pages
            blocked_count = sum(1 for r in results if r["blocked_by_robots"] == "Yes")  # Count blocked pages
            self.result_area.setText(  # Display summary in result area
                f"🕷️ Crawlerability Test Results for {self.url_input.text().strip()}\n"
                f"{'=' * 60}\n"
                f"📊 Total Pages Crawled: {total_pages}\n"
                f"✅ Crawlable Pages: {crawlable_count}\n"
                f"🚫 Pages Blocked by Robots.txt: {blocked_count}\n"
                f"🌟 Unique Pages Tested: {len(results)}\n"
                f"\n💡 Recommendations:\n"
                f"  - Ensure all critical pages are accessible to crawlers.\n"
                f"  - Review robots.txt to remove unintended blocks.\n"
                f"  - Add internal links to enhance site crawlability."
            )

            self.progress_updated.emit(100, f"Results displayed: {len(crawlable_results)} crawlable pages")  # Emit completion
            self.progress_bar.setVisible(False)  # Hide progress bar
            self.analyze_button.setEnabled(True)  # Enable analyze button
            self.save_button.setEnabled(total_pages > 0)  # Enable save button if data exists
            self.send_to_reports_button.setEnabled(total_pages > 0)  # Enable send button if data exists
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
                data = [{"url": r["url"], "status_code": r["status_code"], "crawlable": r["crawlable"],
                         "blocked_by_robots": r["blocked_by_robots"], "recommendations": r["recommendations"]}
                        for r in self.crawl_results]  # Prepare data
                with open(file_path, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=4)  # Write JSON
            elif format_type == "csv":  # Save as CSV
                data = [{"url": r["url"], "status_code": r["status_code"], "crawlable": r["crawlable"],
                         "blocked_by_robots": r["blocked_by_robots"], "recommendations": r["recommendations"]}
                        for r in self.crawl_results]  # Prepare data
                with open(file_path, "w", newline='', encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=["url", "status_code", "crawlable", "blocked_by_robots",
                                                              "recommendations"])  # Create CSV writer
                    writer.writeheader()  # Write header
                    writer.writerows(data)  # Write rows
            elif format_type == "xlsx":  # Save as Excel
                if pd is None:  # Check if pandas is available
                    raise ImportError("pandas and openpyxl are required for Excel export. Install them using 'pip install pandas openpyxl'.")
                data = [{"url": r["url"], "status_code": r["status_code"], "crawlable": r["crawlable"],
                         "blocked_by_robots": r["blocked_by_robots"], "recommendations": r["recommendations"]}
                        for r in self.crawl_results]  # Prepare data
                df = pd.DataFrame(data)  # Create DataFrame
                df.to_excel(file_path, index=False)  # Save to Excel

            QMessageBox.information(self, "✅ Success", f"Report saved as {format_type.upper()}.")  # Show success message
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
        """Clear URL field and results area only, consistent with previous files"""
        self.url_input.clear()  # Clear URL input
        self.crawl_table.clearContents()  # Clear table
        self.crawl_table.setRowCount(0)  # Reset table rows
        self.result_area.clear()  # Clear result area
        logger.info("URL field and results cleared successfully.")  # Log reset

class CrawlabilityTester(QThread):
    finished = pyqtSignal()  # Signal to indicate test completion
    progress_updated = pyqtSignal(int, str)  # Signal to update progress

    def __init__(self, parent):
        super().__init__()  # Call parent class (QThread) constructor
        self.parent = parent  # Store parent reference
        self.url = None  # Placeholder for URL
        self.max_depth = 2  # Default max crawl depth

    def test(self, url: str, max_depth: int) -> None:
        """Set URL and depth, then run test"""
        self.url = url  # Set URL
        self.max_depth = max_depth  # Set max depth
        asyncio.run(self.run_test())  # Run async test

    async def run_test(self) -> None:
        """Execute crawlability test in thread"""
        self.parent.crawl_results = await self.parent.test_crawlerability_async(self.url, self.max_depth)  # Perform test
        self.finished.emit()  # Emit finished signal


if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication

    # إنشاء تطبيق PyQt
    app = QApplication(sys.argv)

    # إنشاء نافذة Crawlerability Test (بدون ارتباط بصفحة التقارير أو إشارة الوضع الداكن لأغراض الاختبار)
    window = CrawlerabilityTestPage(reports_page=None, dark_mode_signal=None)
    window.show()

    # تشغيل التطبيق
    sys.exit(app.exec())