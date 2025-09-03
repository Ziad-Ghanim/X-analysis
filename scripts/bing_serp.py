import logging  # Import logging module for error and debug logging
import random  # Import random module for selecting user agents and adding delays
import time  # Import time module for adding delays and timestamps
import requests  # Import requests module for HTTP requests
from bs4 import BeautifulSoup  # Import BeautifulSoup for HTML parsing
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox, QFileDialog, QInputDialog,
    QHBoxLayout, QProgressBar, QMenu, QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox, QComboBox
)  # Import PyQt6 widgets for GUI construction
from PyQt6.QtCore import Qt, QThread, pyqtSignal  # Import PyQt6 core classes for threading and signals
from PyQt6.QtGui import QIcon, QDesktopServices  # Import GUI utilities for icons and opening URLs
from PyQt6.QtCore import QUrl  # Import QUrl for handling URLs in Qt
from fpdf import FPDF  # Import FPDF for generating PDF files
import json  # Import json module for JSON data handling
import csv  # Import csv module for CSV file handling
from urllib.parse import urlparse  # Import urlparse for URL parsing
import asyncio  # Import asyncio for asynchronous operations
import sys
try:
    import pandas as pd  # Attempt to import pandas for Excel file handling
except ImportError:
    pd = None  # Set pandas to None if import fails

# Setup logging
logger = logging.getLogger(__name__)  # Initialize logger for this module

# List of User Agents for simulating different browsers/devices
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) Gecko/20100101 Firefox/124.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14.0; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13.5; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (X11; Linux x86_64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_5) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.5 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36 Edg/123.0.0.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 Edg/122.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36 Edg/123.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 Edg/122.0.0.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36 OPR/123.0.0.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 OPR/122.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36 OPR/123.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 OPR/122.0.0.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Brave Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Vivaldi/6.0.0.0 Chrome/123.0.0.0 Safari/537.36",
]

# List of countries for country selection dropdown
COUNTRIES = [
    "United States of America", "Canada", "United Kingdom", "Germany", "France", "Italy", "Spain",
    "Japan", "China", "India", "Australia", "Brazil", "Russia", "South Africa", "Saudi Arabia",
    "Egypt", "Turkey", "Mexico", "Argentina", "United Arab Emirates"
]

# Dictionary for translations (English and Arabic)
translations = {
    "en": {
        "Bing SERP Analyzer": "Bing SERP Analyzer",
        "Your Rank": "Your Rank",
        "Enter your website URL to find your rank:": "Enter your website URL to find your rank:",
        "Enter keyword and select country:": "Enter keyword and select country:",
        "Enter a keyword (e.g., 'Odoo' or 'seo tips')": "Enter a keyword (e.g., 'Odoo' or 'seo tips')",
        "Select country:": "Select country:",
        "🚀 Check Your Rank": "🚀 Check Your Rank",
        "⭮": "⭮",  # No translation needed (symbol)
        "💾 Save As": "💾 Save As",
        "📤 Send to Reports": "📤 Send to Reports",
        "Bing Results (Top 30)": "Bing Results (Top 30)",
        "Rank": "Rank",
        "Website": "Website",
        "Warning": "Warning",
        "Please enter a website URL.": "Please enter a website URL.",
        "Please enter a keyword to find your rank.": "Please enter a keyword to find your rank.",
        "No report to save. Check rank first.": "No report to save. Check rank first.",
        "✅ Success": "✅ Success",
        "Report saved as": "Report saved as",
        "❌ Error": "❌ Error",
        "Error while saving report:": "Error while saving report:",
        "No report to send. Check rank first.": "No report to send. Check rank first.",
        "Report Name": "Report Name",
        "Enter a name for this report:": "Enter a name for this report:",
        "Report sent to Reports Page!": "Report sent to Reports Page!"
    },
    "ar": {
        "Bing SERP Analyzer": "محلل نتائج بحث بينج",
        "Your Rank": "رتبة موقعك",
        "Enter your website URL to find your rank:": "أدخل رابط موقعك الإلكتروني للعثور على رتبتك:",
        "Enter keyword and select country:": "أدخل كلمة مفتاحية واختر الدولة:",
        "Enter a keyword (e.g., 'Odoo' or 'seo tips')": "أدخل كلمة مفتاحية (مثل 'Odoo' أو 'نصائح سيو')",
        "Select country:": "اختر الدولة:",
        "🚀 Check Your Rank": "🚀 تحقق من رتبتك",
        "⭮": "⭮",
        "💾 Save As": "💾 احفظ كـ",
        "📤 Send to Reports": "📤 أرسل إلى التقارير",
        "Bing Results (Top 30)": "نتائج بينج (أعلى 30)",
        "Rank": "الرتبة",
        "Website": "الموقع",
        "Warning": "تحذير",
        "Please enter a website URL.": "من فضلك أدخل رابط موقع إلكتروني.",
        "Please enter a keyword to find your rank.": "من فضلك أدخل كلمة مفتاحية للعثور على رتبتك.",
        "No report to save. Check rank first.": "لا يوجد تقرير للحفظ. تحقق من الرتبة أولاً.",
        "✅ Success": "✅ نجاح",
        "Report saved as": "تم حفظ التقرير كـ",
        "❌ Error": "❌ خطأ",
        "Error while saving report:": "خطأ أثناء حفظ التقرير:",
        "No report to send. Check rank first.": "لا يوجد تقرير للإرسال. تحقق من الرتبة أولاً.",
        "Report Name": "اسم التقرير",
        "Enter a name for this report:": "أدخل اسمًا لهذا التقرير:",
        "Report sent to Reports Page!": "تم إرسال التقرير إلى صفحة التقارير!"
    }
}

# Thread class for crawling Bing SERP results
class BingSerpCrawler(QThread):
    """Thread for crawling the top 30 Bing SERP results."""
    progress = pyqtSignal(int)  # Signal to update progress
    result = pyqtSignal(dict)  # Signal to emit results
    error = pyqtSignal(str)  # Signal to emit errors

    def __init__(self, url, keywords="", country="United States of America", max_results=30):
        super().__init__()  # Call parent class (QThread) constructor
        self.target_url = url  # Target website URL to check rank for
        self.keywords = keywords  # Search keywords
        self.country = country  # Selected country (not currently used in search URL)
        self.max_results = max_results  # Maximum number of results to fetch

    async def fetch_search_results(self, keyword: str, max_results: int) -> list:
        """Fetch the top 30 results from Bing using pagination."""
        headers = {"User-Agent": random.choice(USER_AGENTS)}  # Select random user agent
        results = []  # List to store search result URLs

        for start in range(0, max_results, 10):  # Iterate in steps of 10 (Bing pagination)
            search_url = f"https://www.bing.com/search?q={keyword}&first={start}"  # Construct Bing search URL
            try:
                response = requests.get(search_url, headers=headers, timeout=10)  # Fetch search page
                response.raise_for_status()  # Raise exception for HTTP errors
                soup = BeautifulSoup(response.text, 'html.parser')  # Parse HTML

                for item in soup.find_all('li', class_='b_algo'):  # Find all organic result items
                    link = item.find('a')  # Extract link
                    if link and link.get('href'):  # Check if link exists
                        results.append(link['href'])  # Add URL to results
                        if len(results) >= max_results:  # Stop if max results reached
                            break
                time.sleep(random.uniform(1, 3))  # Random delay to avoid rate limiting
            except requests.RequestException as e:  # Handle request errors
                logger.error(f"Error fetching Bing results: {e}")  # Log error
                self.error.emit(f"Connection error: {str(e)}")  # Emit error signal
                return results  # Return partial results

            if len(results) >= max_results:  # Break if max results reached
                break

        return results[:max_results]  # Return up to max_results

    async def crawl_serp(self):
        """Crawl search results and determine the target website's rank."""
        search_results = await self.fetch_search_results(self.keywords, self.max_results)  # Fetch results

        if not search_results:  # Check if no results were found
            self.error.emit("No results found.")  # Emit error signal
            return

        results_data = {"organic_results": []}  # Dictionary to store results
        target_rank = -1  # Initialize target rank as not found

        # Clean and parse the target URL
        target_url_clean = self.target_url.lower().strip().rstrip('/')  # Normalize target URL
        if not target_url_clean.startswith(('http://', 'https://')):  # Add protocol if missing
            target_url_clean = 'https://' + target_url_clean
        target_domain = urlparse(target_url_clean).netloc.lower()  # Extract domain only (e.g., www.example.com)

        for i, url in enumerate(search_results, 1):  # Iterate over results with rank
            results_data["organic_results"].append({"rank": i, "website": url})  # Add result to data
            # Clean and parse the result URL
            url_clean = url.lower().strip().rstrip('/')  # Normalize result URL
            result_domain = urlparse(url_clean).netloc.lower()  # Extract domain only

            # Compare domains instead of full URLs
            if target_domain == result_domain:  # If target domain matches result domain
                target_rank = i  # Set target rank
                break  # Stop searching once found
            self.progress.emit(int((i / self.max_results) * 100))  # Update progress

        # Generate rank text
        rank_text = (
            f"🔍 Search Results for Keyword: '{self.keywords}' in {self.country}\n"
            f"{'=' * 60}\n"
        )
        if target_rank > 0:  # If target was found
            rank_text += f"-((Your URL ({self.target_url}) ranks at: {target_rank} within the top 30 results 👍))-"
        else:  # If target was not found
            rank_text += f"--((Your URL ({self.target_url}) is not within the top 30 results 👎))--"

        results_data["rank_text"] = rank_text  # Add rank text to results data
        self.result.emit(results_data)  # Emit results signal

    def run(self):
        """Run the crawl in a separate thread."""
        try:
            asyncio.run(self.crawl_serp())  # Execute asynchronous crawl
        except Exception as e:  # Handle unexpected errors
            self.error.emit(f"Error during crawling: {str(e)}")  # Emit error signal

# Main widget class for Bing SERP analysis
class BingSerpPage(QWidget):
    """Interface for analyzing Bing SERP results."""
    def __init__(self, reports_page, dark_mode_signal=None, language_changed=None):
        super().__init__()  # Call parent class (QWidget) constructor
        self.reports_page = reports_page  # Reference to the Reports page for sending reports
        self.setWindowTitle("Bing SERP Analyzer")  # Set window title
        self.setWindowIcon(QIcon("icon.png"))  # Set window icon
        self.setGeometry(300, 200, 600, 900)  # Set window size and position
        self.report_text = None  # Store the generated report text
        self.is_dark_mode = False  # Track dark mode state (default: off)
        self.current_language = "en"  # Default language
        # Define progress bar and label here
        self.progress_bar = QProgressBar()  # Progress bar widget
        self.progress_label = QLabel("Processing: Waiting...")  # Progress status label
        if dark_mode_signal:  # If dark mode signal is provided
            self.dark_mode_signal = dark_mode_signal  # Store the signal
            self.dark_mode_signal.connect(self.update_style)  # Connect signal to style update method
        if language_changed:  # If language change signal is provided
            self.language_changed = language_changed  # Store the signal
            self.language_changed.connect(self.update_language)  # Connect signal to language update method
        self.init_ui()  # Initialize the UI

    def update_language(self, language):
        """Update the language based on settings."""
        self.current_language = language  # Set current language
        self.setWindowTitle(translations[self.current_language]["Bing SERP Analyzer"])  # Update window title
        self.update_ui_text()  # Update UI text

    def update_ui_text(self):
        """Update UI text based on the current language."""
        self.title_label.setText(translations[self.current_language]["Bing SERP Analyzer"])  # Update title
        self.your_rank_group.setTitle(translations[self.current_language]["Your Rank"])  # Update group title
        self.url_label.setText(translations[self.current_language]["Enter your website URL to find your rank:"])  # Update URL label
        self.url_input.setPlaceholderText(translations[self.current_language]["Enter your website URL to find your rank:"])  # Update URL placeholder
        self.keyword_label.setText(translations[self.current_language]["Enter keyword and select country:"])  # Update keyword label
        self.keywords_input.setPlaceholderText(translations[self.current_language]["Enter a keyword (e.g., 'Odoo' or 'seo tips')"])  # Update keyword placeholder
        self.country_label.setText(translations[self.current_language]["Select country:"])  # Update country label
        self.rank_button.setText(translations[self.current_language]["🚀 Check Your Rank"])  # Update rank button
        self.refresh_button.setToolTip(translations[self.current_language]["⭮"])  # Update refresh tooltip (symbol)
        self.save_button.setText(translations[self.current_language]["💾 Save As"])  # Update save button
        self.send_to_reports_button.setText(translations[self.current_language]["📤 Send to Reports"])  # Update send button
        self.bing_results_group.setTitle(translations[self.current_language]["Bing Results (Top 30)"])  # Update results group title
        self.results_table.setHorizontalHeaderLabels([translations[self.current_language]["Rank"], translations[self.current_language]["Website"]])  # Update table headers

    def init_ui(self):
        """Initialize the user interface."""
        layout = QVBoxLayout()  # Main vertical layout

        # Title
        self.title_label = QLabel("Bing SERP Analyzer")  # Create title label
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # Center-align title
        self.title_label.setStyleSheet(""" 
            font-size: 24px; font-weight: bold; color: #ffffff;
        """ if self.is_dark_mode else """
            font-size: 24px; font-weight: bold; color: #2c3e50;
        """)  # Style title based on dark mode
        layout.addWidget(self.title_label)  # Add title to layout

        # "Your Rank" section
        self.your_rank_group = QGroupBox("Your Rank")  # Group box for rank input
        your_rank_layout = QVBoxLayout()  # Vertical layout for rank section

        # URL input field
        self.url_label = QLabel("Enter your website URL to find your rank:")  # URL label
        your_rank_layout.addWidget(self.url_label)  # Add label to layout
        self.url_input = QLineEdit()  # Text input for URL
        self.url_input.setPlaceholderText("Enter your website URL to find your rank:")  # Set placeholder text
        self.url_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px;")  # Style the input
        your_rank_layout.addWidget(self.url_input)  # Add input to layout

        # Horizontal layout for keyword and country inputs
        keyword_country_layout = QHBoxLayout()  # Horizontal layout for keyword and country

        self.keyword_label = QLabel("Enter keyword and select country:")  # Keyword label
        your_rank_layout.addWidget(self.keyword_label)  # Add label to layout

        self.keywords_input = QLineEdit()  # Text input for keywords
        self.keywords_input.setPlaceholderText("Enter a keyword (e.g., 'Odoo' or 'seo tips')")  # Set placeholder text
        self.keywords_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px;")  # Style the input
        keyword_country_layout.addWidget(self.keywords_input)  # Add input to layout

        self.country_label = QLabel("Select country:")  # Country label
        keyword_country_layout.addWidget(self.country_label)  # Add label to layout

        self.country_combo = QComboBox()  # Dropdown for country selection
        self.country_combo.addItems(COUNTRIES)  # Add countries to dropdown
        self.country_combo.setCurrentText("United States of America")  # Set default country
        self.country_combo.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px;")  # Style the dropdown
        keyword_country_layout.addWidget(self.country_combo)  # Add dropdown to layout

        your_rank_layout.addLayout(keyword_country_layout)  # Add horizontal layout to vertical layout

        # Control buttons
        button_layout = QHBoxLayout()  # Horizontal layout for control buttons
        self.rank_button = QPushButton("🚀 Check Your Rank")  # Button to check rank
        self.rank_button.setStyleSheet(
            "background-color: #3498db; color: white; font-weight: bold; padding: 8px; border-radius: 4px;"
        )  # Style the button
        self.rank_button.clicked.connect(self.check_your_rank)  # Connect to rank check method
        self.rank_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor on hover
        button_layout.addWidget(self.rank_button)  # Add button to layout

        self.refresh_button = QPushButton("⭮")  # Button to reset page
        self.refresh_button.setStyleSheet(
            "background-color: #95a5a6; color: white; font-size: 16px; padding: 5px; border-radius: 4px; max-width: 40px;"
        )  # Style the button
        self.refresh_button.setToolTip("Reset Page")  # Add tooltip
        self.refresh_button.clicked.connect(self.reset_page)  # Connect to reset method
        self.refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor on hover
        button_layout.addWidget(self.refresh_button)  # Add button to layout

        your_rank_layout.addLayout(button_layout)  # Add button layout to rank section

        # Report text area
        self.rank_textedit = QTextEdit()  # Text edit for displaying rank report
        self.rank_textedit.setReadOnly(True)  # Make it read-only
        self.rank_textedit.setMaximumHeight(100)  # Limit height
        self.update_rank_textedit_style()  # Apply initial style
        your_rank_layout.addWidget(self.rank_textedit)  # Add to layout

        self.your_rank_group.setLayout(your_rank_layout)  # Set layout for rank group
        layout.addWidget(self.your_rank_group)  # Add rank group to main layout

        # Progress bar and label
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # Center-align progress label
        self.update_progress_style()  # Apply initial style to progress components
        layout.addWidget(self.progress_label)  # Add label to layout

        self.progress_bar.setVisible(False)  # Hide progress bar initially
        self.update_progress_style()  # Apply initial style to progress bar
        layout.addWidget(self.progress_bar)  # Add progress bar to layout

        # "Bing Results" section with enlarged table
        self.bing_results_group = QGroupBox("Bing Results (Top 30)")  # Group box for results
        bing_results_layout = QVBoxLayout()  # Vertical layout for results section

        self.results_table = QTableWidget()  # Table to display search results
        self.results_table.setColumnCount(2)  # Set number of columns
        self.results_table.setHorizontalHeaderLabels(["Rank", "Website"])  # Set column headers
        self.results_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)  # Stretch columns
        self.results_table.setMinimumHeight(400)  # Set minimum height for table
        self.update_table_style()  # Apply initial style to table
        self.results_table.itemClicked.connect(self.open_link)  # Connect click event to open link method
        bing_results_layout.addWidget(self.results_table)  # Add table to layout

        self.bing_results_group.setLayout(bing_results_layout)  # Set layout for results group
        layout.addWidget(self.bing_results_group, stretch=2)  # Add results group to main layout with stretch factor

        # Save and send buttons
        button_layout = QHBoxLayout()  # Horizontal layout for save/send buttons
        self.save_button = QPushButton("💾 Save As")  # Button to save report
        self.save_button.setStyleSheet(
            "background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;"
        )  # Style the button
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
        self.send_to_reports_button.setStyleSheet(
            "background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;"
        )  # Style the button
        self.send_to_reports_button.clicked.connect(self.send_report_to_reports_page)  # Connect to send method
        self.send_to_reports_button.setEnabled(False)  # Disable initially
        self.send_to_reports_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor on hover
        button_layout.addWidget(self.send_to_reports_button)  # Add button to layout

        layout.addLayout(button_layout)  # Add button layout to main layout
        self.setLayout(layout)  # Set the main layout for the widget
        self.update_ui_text()  # Update UI text based on current language

    def update_style(self, is_dark_mode):
        """Update UI styles based on dark mode state."""
        self.is_dark_mode = is_dark_mode  # Update dark mode flag
        self.update_progress_style()  # Update progress style
        self.update_rank_textedit_style()  # Update text edit style
        self.update_table_style()  # Update table style

    def update_progress_style(self):
        """Update the style of the progress bar and label."""
        self.progress_bar.setStyleSheet(
            "QProgressBar { border: 2px solid #bdc3c7; border-radius: 5px; background-color: #2c3e50; height: 20px; text-align: center; }"
            "QProgressBar::chunk { background-color: #e74c3c; border-radius: 3px; width: 10px; margin: 0.5px; }"
            if self.is_dark_mode else
            "QProgressBar { border: 2px solid #bdc3c7; border-radius: 5px; background-color: #f0f0f0; height: 20px; text-align: center; }"
            "QProgressBar::chunk { background-color: #2ecc71; border-radius: 3px; width: 10px; margin: 0.5px; }"
        )  # Style progress bar based on dark mode
        self.progress_label.setStyleSheet("color: #ffffff;" if self.is_dark_mode else "color: #2c3e50;")  # Style label

    def update_rank_textedit_style(self):
        """Update the style of the rank text edit area."""
        self.rank_textedit.setStyleSheet(
            "padding: 10px; border: 1px solid #bdc3c7; font-family: Arial; font-size: 14px; background-color: #2c3e50; color: #ffffff;"
            if self.is_dark_mode else
            "padding: 10px; border: 1px solid #ecf0f1; font-family: Arial; font-size: 14px;"
        )  # Style text edit based on dark mode

    def update_table_style(self):
        """Update the style of the results table."""
        self.results_table.setStyleSheet(
            "QTableWidget { border: 1px solid #bdc3c7; border-radius: 4px; font-size: 12px; background-color: #2c3e50; color: #ffffff; }"
            "QHeaderView::section { background-color: #1a1a1a; color: #ffffff; padding: 5px; font-weight: bold; }"
            "QTableWidget::item { padding: 5px; }"
            if self.is_dark_mode else
            "QTableWidget { border: 1px solid #bdc3c7; border-radius: 4px; font-size: 12px; background-color: #ffffff; color: #2c3e50; }"
            "QHeaderView::section { background-color: #3498db; color: white; padding: 5px; font-weight: bold; }"
            "QTableWidget::item { padding: 5px; }"
        )  # Style table based on dark mode
        self.results_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)  # Stretch columns

    def check_your_rank(self):
        """Initiate rank checking process."""
        url = self.url_input.text().strip()  # Get URL from input
        keywords = self.keywords_input.text().strip()  # Get keywords from input
        country = self.country_combo.currentText()  # Get selected country
        if not url:  # Check if URL is empty
            QMessageBox.warning(self, translations[self.current_language]["Warning"], translations[self.current_language]["Please enter a website URL."])  # Show warning
            return
        if not keywords:  # Check if keywords are empty
            QMessageBox.warning(self, translations[self.current_language]["Warning"], translations[self.current_language]["Please enter a keyword to find your rank."])  # Show warning
            return

        self.progress_bar.setVisible(True)  # Show progress bar
        self.progress_label.setText("Processing: Waiting...")  # Update progress label
        self.progress_bar.setValue(0)  # Reset progress
        self.rank_button.setEnabled(False)  # Disable rank button
        self.rank_textedit.clear()  # Clear text edit
        self.results_table.clearContents()  # Clear table contents
        self.results_table.setRowCount(0)  # Reset table rows

        self.worker = BingSerpCrawler(url, keywords, country, max_results=30)  # Create crawler instance
        self.worker.progress.connect(self.update_progress)  # Connect progress signal
        self.worker.result.connect(self.display_results)  # Connect result signal
        self.worker.error.connect(self.show_error)  # Connect error signal
        self.worker.start()  # Start the crawler thread

    def update_progress(self, value):
        """Update the progress bar and label."""
        self.progress_bar.setValue(value)  # Set progress value
        self.progress_label.setText(f"Processing: {value}%")  # Update label with percentage

    def display_results(self, result):
        """Display the rank check results."""
        self.report_text = result["rank_text"]  # Store report text
        self.rank_textedit.setText(self.report_text)  # Display report in text edit
        results_list = result["organic_results"]  # Get organic results

        self.results_table.setRowCount(len(results_list))  # Set table row count
        for row, item in enumerate(results_list):  # Populate table
            self.results_table.setItem(row, 0, QTableWidgetItem(str(item["rank"])))  # Rank column
            website_item = QTableWidgetItem(item["website"])  # Website column
            website_item.setData(Qt.ItemDataRole.UserRole, item["website"])  # Store URL for clicking
            website_item.setForeground(Qt.GlobalColor.blue)  # Set text color to blue
            self.results_table.setItem(row, 1, website_item)  # Add website item

        self.save_button.setEnabled(True)  # Enable save button
        self.send_to_reports_button.setEnabled(True)  # Enable send button
        self.progress_bar.setVisible(False)  # Hide progress bar
        self.progress_label.setText("Processing: Waiting...")  # Reset progress label
        self.rank_button.setEnabled(True)  # Re-enable rank button
        if self.reports_page:  # If reports page exists
            self.reports_page.add_report(
                f"Your Rank - {self.url_input.text().strip()} with '{self.keywords_input.text().strip()}' in {self.country_combo.currentText()}",
                self.report_text
            )  # Auto-add report to Reports page

    def open_link(self, item):
        """Open the clicked URL in the default browser."""
        if item.column() == 1:  # Check if clicked column is "Website" (index 1)
            url = item.data(Qt.ItemDataRole.UserRole)  # Get stored URL
            if url:  # If URL exists
                QDesktopServices.openUrl(QUrl(url))  # Open URL in browser

    def show_error(self, message):
        """Display an error message."""
        self.rank_textedit.setText(f"❌ Error: {message}")  # Show error in text edit
        self.results_table.clearContents()  # Clear table contents
        self.results_table.setRowCount(0)  # Reset table rows
        self.progress_bar.setVisible(False)  # Hide progress bar
        self.progress_label.setText("Processing: Waiting...")  # Reset progress label
        self.rank_button.setEnabled(True)  # Re-enable rank button

    def reset_page(self):
        """Reset the page to its initial state."""
        self.url_input.clear()  # Clear URL input
        self.keywords_input.clear()  # Clear keywords input
        self.country_combo.setCurrentText("United States of America")  # Reset country to default
        self.rank_textedit.clear()  # Clear text edit
        self.results_table.clearContents()  # Clear table contents
        self.results_table.setRowCount(0)  # Reset table rows
        self.progress_bar.setVisible(False)  # Hide progress bar
        self.progress_label.setText("Processing: Waiting...")  # Reset progress label
        self.save_button.setEnabled(False)  # Disable save button
        self.send_to_reports_button.setEnabled(False)  # Disable send button
        self.report_text = None  # Clear report text

    def save_report(self, format_type):
        """Save the report in the specified format."""
        if not self.report_text:  # Check if there’s a report to save
            QMessageBox.warning(self, translations[self.current_language]["Warning"],
                                translations[self.current_language]["No report to save. Check rank first."])  # Show warning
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
                from reportlab.pdfgen import canvas  # Import canvas for PDF generation
                from reportlab.lib.pagesizes import letter  # Import letter page size

                # Create a Canvas object using ReportLab
                c = canvas.Canvas(file_path, pagesize=letter)  # Initialize PDF canvas
                c.setFont("Helvetica", 10)  # Set font (supports UTF-8 indirectly via encoding)
                y = 750  # Starting vertical position
                lines = self.report_text.split("\n")  # Split text into lines
                for line in lines:  # Iterate over lines
                    if line.strip():  # Skip empty lines
                        c.drawString(50, y, line)  # Draw text on canvas
                        y -= 10  # Move down (adjusted spacing)
                        if y < 50:  # If bottom of page reached, add new page
                            c.showPage()
                            y = 750
                c.save()  # Save PDF
            elif format_type == "json":  # Save as JSON
                data = {  # Create JSON data
                    "url": self.url_input.text().strip(),
                    "keywords": self.keywords_input.text().strip(),
                    "country": self.country_combo.currentText(),
                    "report": self.report_text.split("\n")
                }
                with open(file_path, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=4)  # Write JSON
            elif format_type == "csv":  # Save as CSV
                lines = self.report_text.split("\n")  # Split text into lines
                data = [{"line": line} for line in lines if line.strip()]  # Create CSV data
                with open(file_path, "w", newline='', encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=["line"])  # Create CSV writer
                    writer.writeheader()  # Write header
                    writer.writerows(data)  # Write rows
            elif format_type == "xlsx":  # Save as Excel
                if pd is None:  # Check if pandas is available
                    raise ImportError(
                        "pandas and openpyxl are required for Excel export. Install them using 'pip install pandas openpyxl'.")
                lines = self.report_text.split("\n")  # Split text into lines
                data = [{"line": line} for line in lines if line.strip()]  # Create Excel data
                df = pd.DataFrame(data)  # Create DataFrame
                df.to_excel(file_path, index=False)  # Save to Excel
            QMessageBox.information(self, translations[self.current_language]["✅ Success"],
                                    translations[self.current_language]["Report saved as"] + f" {format_type.upper()}.")  # Show success message
        except Exception as e:  # Handle save errors
            QMessageBox.critical(self, translations[self.current_language]["❌ Error"],
                                 translations[self.current_language]["Error while saving report:"] + f" {str(e)}")  # Show error message

    def send_report_to_reports_page(self):
        """Send the report to the Reports page."""
        if not self.report_text:  # Check if there’s a report to send
            QMessageBox.warning(self, translations[self.current_language]["Warning"], translations[self.current_language]["No report to send. Check rank first."])  # Show warning
            return
        report_name, ok = QInputDialog.getText(self, translations[self.current_language]["Report Name"], translations[self.current_language]["Enter a name for this report:"])  # Prompt for report name
        if ok and report_name.strip() and self.reports_page:  # Check if input is valid and reports_page exists
            self.reports_page.add_report(report_name.strip(), self.report_text)  # Add report to Reports page
            QMessageBox.information(self, translations[self.current_language]["✅ Success"], translations[self.current_language]["Report sent to Reports Page!"])  # Show success message


if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication

    # إنشاء تطبيق PyQt
    app = QApplication(sys.argv)

    # إنشاء نافذة Bing SERP Analyzer (بدون ارتباط بصفحة التقارير أو إشارات الوضع الداكن/اللغة لأغراض الاختبار)
    window = BingSerpPage(reports_page=None, dark_mode_signal=None, language_changed=None)
    window.show()

    # تشغيل التطبيق
    sys.exit(app.exec())