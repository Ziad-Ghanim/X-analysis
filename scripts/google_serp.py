#Note: The API key is for testing purposes only and is limited and will be discontinued soon.

import requests  # Import requests module for HTTP requests
import random  # Import random module for selecting user agents
import time  # Import time module for delays to avoid rate limits
import logging  # Import logging module for error and debug logging
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox, QFileDialog, QInputDialog,
    QHBoxLayout, QProgressBar, QMenu, QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox, QComboBox
)  # Import PyQt6 widgets for GUI construction
from PyQt6.QtCore import Qt, QThread, pyqtSignal  # Import PyQt6 core classes for threading and signals
from PyQt6.QtGui import QIcon, QDesktopServices  # Import GUI utilities for icons and opening URLs
from PyQt6.QtCore import QUrl  # Import QUrl for handling URLs
from fpdf import FPDF  # Import FPDF for PDF generation
import json  # Import json module for JSON file handling
import csv  # Import csv module for CSV file handling
from urllib.parse import urlparse  # Import urlparse for URL parsing

try:
    import pandas as pd  # Attempt to import pandas for Excel file handling
except ImportError:
    pd = None  # Set pandas to None if import fails

# Set up logging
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

class GoogleSerpCrawler(QThread):
    """Thread to fetch Google SERP results using Google Custom Search API"""
    progress = pyqtSignal(int)  # Signal to update progress percentage
    result = pyqtSignal(dict)  # Signal to emit fetched results
    error = pyqtSignal(str)  # Signal to emit error messages

    def __init__(self, url, keywords="", country="United States of America", max_results=30):
        super().__init__()  # Call parent class (QThread) constructor
        self.target_url = url  # User's target URL to check rank for
        self.keywords = keywords  # Search keywords
        self.country = country  # Selected country
        self.max_results = max_results  # Maximum number of results (default 30)
        self.api_key = "Enter Google Custom Search API Here"  #  Google Custom Search API
        self.cse_id = "Enter Custom Search Engine ID"  # Google Custom Search Engine ID
        self.base_url = "https://www.googleapis.com/customsearch/v1"  # Google Custom Search API base URL

    def fetch_search_results(self):
        """Fetch search results using Google Custom Search API"""
        try:
            headers = {"User-Agent": random.choice(USER_AGENTS)}  # Random user agent for request
            params = {
                "key": self.api_key,  # API key
                "cx": self.cse_id,  # Custom Search Engine ID
                "q": self.keywords,  # Search query
                "gl": self.country[:2].lower(),  # Country code (first two letters, lowercase)
                "num": 10,  # Number of results per request (API limit)
                "start": 1  # Starting index for pagination
            }

            titles = []  # List to store search results
            for start in range(1, self.max_results + 1, 10):  # Paginate to get up to max_results
                params["start"] = start  # Update start index
                response = requests.get(self.base_url, params=params, headers=headers, timeout=10)  # Send API request
                response.raise_for_status()  # Raise exception for HTTP errors
                data = response.json()  # Parse JSON response

                if "error" in data:  # Check for API errors
                    raise ValueError(f"API error: {data['error'].get('message', 'Unknown error')}")

                items = data.get("items", [])  # Get search result items
                for i, result in enumerate(items, start):  # Iterate over items with rank
                    titles.append({
                        "title": result.get("title", "Not available"),  # Extract title
                        "url": result.get("link", "Not available")  # Extract URL
                    })
                    self.progress.emit(int((len(titles) / self.max_results) * 100))  # Emit progress percentage
                    time.sleep(0.5)  # Delay to avoid rate limits

                if len(titles) >= self.max_results:  # Stop if max results reached
                    break

            return titles[:self.max_results]
        except Exception as e:  # Handle errors
            logger.error(f"Error fetching results: {e}")
            self.error.emit(f"Error: {str(e)}")
            return []

    def run(self):

        try:
            search_results = self.fetch_search_results()  #
            if not search_results:  # Check if results are empty
                self.error.emit("No results found.")
                return

            results_data = {"organic_results": []}  # Dictionary to store results
            target_rank = -1  # Initialize target rank as not found

            for i, result in enumerate(search_results, 1):  # Populate results with ranks
                results_data["organic_results"].append({"rank": i, "title": result["title"], "url": result["url"]})
                parsed_target = urlparse(self.target_url).netloc.lower()  # Parse target URL domain
                parsed_result = urlparse(result["url"]).netloc.lower()
                if parsed_target in parsed_result:  # Check if target URL matches
                    target_rank = i  #
                    break

            # Generate rank text
            rank_text = (
                f"🔍 Search Results for Keyword: '{self.keywords}' in {self.country}\n"
                f"{'=' * 60}\n"
            )
            if target_rank > 0:  # If target URL found in top 30
                rank_text += f"-((Your URL ({self.target_url}) ranks at: {target_rank} within the top 30 results 👍))-"
            else:  # If not found
                rank_text += f"--((Your URL ({self.target_url}) is not within the top 30 results 👎))--"

            results_data["rank_text"] = rank_text  # Add rank text to results
            self.result.emit(results_data)  # Emit results
        except Exception as e:  # Handle unexpected errors
            self.error.emit(f"Error while fetching data: {str(e)}")  # Emit error signal

class GoogleSerpPage(QWidget):
    """Interface for Google SERP Analysis"""
    def __init__(self, reports_page=None, dark_mode_signal=None):
        super().__init__()  # Call parent class (QWidget) constructor
        self.reports_page = reports_page  # Reference to Reports page for sending reports
        self.setWindowTitle("Google SERP Analyzer")  # Set window title
        self.setWindowIcon(QIcon("icon.png"))  # Set window icon (assumes icon.png exists)
        self.setGeometry(300, 200, 600, 900)  # Set window position and size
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

        # Title
        title_label = QLabel("Google SERP Analyzer")  # Title label
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # Center-align title
        title_label.setStyleSheet(""" 
            font-size: 24px; font-weight: bold; color: #ffffff;
        """ if self.is_dark_mode else """
            font-size: 24px; font-weight: bold; color: #2c3e50;
        """)  # Style based on dark mode
        layout.addWidget(title_label)  # Add title to layout

        # Your Rank Section
        your_rank_group = QGroupBox("Your Rank")  # Group box for rank input
        your_rank_layout = QVBoxLayout()  # Vertical layout for group

        self.url_input = QLineEdit()  # Text input for URL
        self.url_input.setPlaceholderText("Enter your website URL (e.g., https://example.com)")  # Set placeholder
        self.url_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px;")  # Style input
        your_rank_layout.addWidget(QLabel("Enter your website URL to check its rank:"))  # Add label
        your_rank_layout.addWidget(self.url_input)  # Add URL input

        # Keyword and country layout (aligned with Bing file structure)
        your_rank_layout.addWidget(QLabel("Enter keyword and select country:"))  # Add label

        keyword_country_layout = QHBoxLayout()  # Horizontal layout for keyword and country

        self.keywords_input = QLineEdit()  # Text input for keywords
        self.keywords_input.setPlaceholderText("Enter a keyword (e.g., 'Odoo' or 'seo tips')")  # Set placeholder
        self.keywords_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px;")  # Style input
        keyword_country_layout.addWidget(self.keywords_input)  # Add keyword input

        country_label = QLabel("Select country:")  # Country selection label
        keyword_country_layout.addWidget(country_label)  # Add label

        self.country_combo = QComboBox()  # Dropdown for country selection
        self.country_combo.addItems(COUNTRIES)  # Add countries
        self.country_combo.setCurrentText("United States of America")  # Set default
        self.country_combo.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px;")  # Style dropdown
        keyword_country_layout.addWidget(self.country_combo)  # Add dropdown

        your_rank_layout.addLayout(keyword_country_layout)  # Add keyword/country layout to group

        # Buttons layout
        button_layout = QHBoxLayout()  # Horizontal layout for buttons
        self.rank_button = QPushButton("🚀 Check Your Rank")  # Button to check rank
        self.rank_button.setStyleSheet(
            "background-color: #3498db; color: white; font-weight: bold; padding: 8px; border-radius: 4px;"
        )  # Style button
        self.rank_button.clicked.connect(self.check_your_rank)  # Connect to check method
        self.rank_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor
        button_layout.addWidget(self.rank_button)  # Add button

        self.refresh_button = QPushButton("⭮")  # Button to reset page
        self.refresh_button.setStyleSheet(
            "background-color: #95a5a6; color: white; font-size: 16px; padding: 5px; border-radius: 4px; max-width: 40px;"
        )  # Style button
        self.refresh_button.setToolTip("Reset the page")  # Add tooltip
        self.refresh_button.clicked.connect(self.reset_page)  # Connect to reset method
        self.refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor
        button_layout.addWidget(self.refresh_button)  # Add button

        your_rank_layout.addLayout(button_layout)  # Add buttons to group
        self.rank_textedit = QTextEdit()  # Text area for rank result
        self.rank_textedit.setReadOnly(True)  # Make read-only
        self.rank_textedit.setMaximumHeight(100)  # Limit height
        self.update_rank_textedit_style()  # Apply initial style
        your_rank_layout.addWidget(self.rank_textedit)  # Add to group

        your_rank_group.setLayout(your_rank_layout)  # Set group layout
        layout.addWidget(your_rank_group)  # Add group to main layout

        # Progress bar and label
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # Center-align label
        self.update_progress_style()  # Apply initial style
        layout.addWidget(self.progress_label)  # Add label to layout

        self.progress_bar.setVisible(False)  # Hide progress bar initially
        self.update_progress_style()  # Apply initial style
        layout.addWidget(self.progress_bar)  # Add progress bar to layout

        # Google Results Section
        google_results_group = QGroupBox("Google Results (Top 30)")  # Group box for results
        google_results_layout = QVBoxLayout()  # Vertical layout for group
        self.results_table = QTableWidget()  # Table for search results
        self.results_table.setColumnCount(2)  # Set 2 columns
        self.results_table.setHorizontalHeaderLabels(["Rank", "Title"])  # Set column headers
        self.results_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)  # Stretch columns
        self.results_table.setMinimumHeight(400)  # Set minimum height
        self.update_table_style()  # Apply initial style
        self.results_table.itemClicked.connect(self.open_link)  # Connect click to open URL
        google_results_layout.addWidget(self.results_table)  # Add table to group

        google_results_group.setLayout(google_results_layout)  # Set group layout
        layout.addWidget(google_results_group)  # Add group to main layout

        # Save and Send buttons
        button_layout = QHBoxLayout()  # Horizontal layout for buttons
        self.save_button = QPushButton("💾 Save As")  # Save button
        self.save_button.setStyleSheet(
            "background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;"
        )  # Style button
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
        self.send_to_reports_button.setStyleSheet(
            "background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;"
        )  # Style button
        self.send_to_reports_button.clicked.connect(self.send_report_to_reports_page)  # Connect to send method
        self.send_to_reports_button.setEnabled(False)  # Disable initially
        self.send_to_reports_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor
        button_layout.addWidget(self.send_to_reports_button)  # Add to layout

        layout.addLayout(button_layout)  # Add button layout to main layout
        self.setLayout(layout)  # Set main layout

    def update_style(self, is_dark_mode):
        """Update UI styles based on dark/light mode"""
        self.is_dark_mode = is_dark_mode  # Update dark mode flag
        self.update_progress_style()  # Update progress style
        self.update_rank_textedit_style()  # Update rank text area style
        self.update_table_style()  # Update table style

    def update_progress_style(self):
        """Update progress bar and label style"""
        self.progress_bar.setStyleSheet(
            "QProgressBar { border: 2px solid #bdc3c7; border-radius: 5px; background-color: #2c3e50; height: 20px; text-align: center; }"
            "QProgressBar::chunk { background-color: #e74c3c; border-radius: 3px; width: 10px; margin: 0.5px; }"
            if self.is_dark_mode else
            "QProgressBar { border: 2px solid #bdc3c7; border-radius: 5px; background-color: #f0f0f0; height: 20px; text-align: center; }"
            "QProgressBar::chunk { background-color: #2ecc71; border-radius: 3px; width: 10px; margin: 0.5px; }"
        )  # Dark theme (red chunk) or light theme (green chunk)
        self.progress_label.setStyleSheet("color: #ffffff;" if self.is_dark_mode else "color: #2c3e50;")  # White or dark gray

    def update_rank_textedit_style(self):
        """Update rank text area style"""
        self.rank_textedit.setStyleSheet(
            "padding: 10px; border: 1px solid #bdc3c7; font-family: Arial; font-size: 14px; background-color: #2c3e50; color: #ffffff;"
            if self.is_dark_mode else
            "padding: 10px; border: 1px solid #ecf0f1; font-family: Arial; font-size: 14px;"
        )  # Dark theme or light theme

    def update_table_style(self):
        """Update results table style"""
        self.results_table.setStyleSheet(
            "QTableWidget { border: 1px solid #bdc3c7; border-radius: 4px; font-size: 12px; background-color: #2c3e50; color: #ffffff; }"
            "QHeaderView::section { background-color: #1a1a1a; color: #ffffff; padding: 5px; font-weight: bold; }"
            "QTableWidget::item { padding: 5px; }"
            if self.is_dark_mode else
            "QTableWidget { border: 1px solid #bdc3c7; border-radius: 4px; font-size: 12px; background-color: #ffffff; color: #2c3e50; }"
            "QHeaderView::section { background-color: #3498db; color: white; padding: 5px; font-weight: bold; }"
            "QTableWidget::item { padding: 5px; }"
        )  # Dark theme or light theme
        self.results_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)  # Stretch columns

    def check_your_rank(self):
        """Initiate rank checking"""
        url = self.url_input.text().strip()  # Get URL
        keywords = self.keywords_input.text().strip()  # Get keywords
        country = self.country_combo.currentText()  # Get country
        if not url or not keywords:  # Check if inputs are empty
            QMessageBox.warning(self, "Warning", "Please enter both a URL and a keyword.")  # Show warning
            return

        self.progress_bar.setVisible(True)  # Show progress bar
        self.progress_label.setText("Processing: Fetching data...")  # Update label
        self.progress_bar.setValue(0)  # Reset progress
        self.rank_button.setEnabled(False)  # Disable rank button
        self.rank_textedit.clear()  # Clear rank text
        self.results_table.clearContents()  # Clear table
        self.results_table.setRowCount(0)  # Reset table rows

        self.worker = GoogleSerpCrawler(url, keywords, country, max_results=30)  # Create worker thread
        self.worker.progress.connect(self.update_progress)  # Connect progress signal
        self.worker.result.connect(self.display_results)  # Connect result signal
        self.worker.error.connect(self.show_error)  # Connect error signal
        self.worker.start()  # Start thread

    def update_progress(self, value):
        """Update progress bar and label"""
        self.progress_bar.setValue(value)  # Set progress value
        self.progress_label.setText(f"Processing: {value}%")  # Update label

    def display_results(self, result):
        """Display fetched results"""
        self.report_text = result["rank_text"]  # Store rank text
        self.rank_textedit.setText(self.report_text)  # Display rank text
        results_list = result["organic_results"]  # Get organic results

        self.results_table.setRowCount(len(results_list))  # Set table row count
        for row, item in enumerate(results_list):  # Populate table
            self.results_table.setItem(row, 0, QTableWidgetItem(str(item["rank"])))  # Rank column
            title_item = QTableWidgetItem(item["title"])  # Title column
            title_item.setData(Qt.ItemDataRole.UserRole, item["url"])  # Store URL
            title_item.setForeground(Qt.GlobalColor.blue)  # Blue text for clickable link
            self.results_table.setItem(row, 1, title_item)  # Add title item

        self.save_button.setEnabled(True)  # Enable save button
        self.send_to_reports_button.setEnabled(True)  # Enable send button
        self.progress_bar.setVisible(False)  # Hide progress bar
        self.progress_label.setText("Processing: Waiting...")  # Reset label
        self.rank_button.setEnabled(True)  # Enable rank button

    def open_link(self, item):
        """Open URL when clicking on Title column"""
        if item.column() == 1:  # Title column
            url = item.data(Qt.ItemDataRole.UserRole)  # Get stored URL
            if url:  # If URL exists
                QDesktopServices.openUrl(QUrl(url))  # Open in browser

    def show_error(self, message):
        """Display error message"""
        self.rank_textedit.setText(f"❌ {message}")  # Show error in text area
        self.progress_bar.setVisible(False)  # Hide progress bar
        self.progress_label.setText("Processing: Waiting...")  # Reset label
        self.rank_button.setEnabled(True)  # Enable rank button

    def reset_page(self):
        """Reset the page to initial state"""
        self.url_input.clear()  # Clear URL input
        self.keywords_input.clear()  # Clear keywords input
        self.country_combo.setCurrentText("United States of America")  # Reset country
        self.rank_textedit.clear()  # Clear rank text
        self.results_table.clearContents()  # Clear table
        self.results_table.setRowCount(0)  # Reset table rows
        self.progress_bar.setVisible(False)  # Hide progress bar
        self.progress_label.setText("Processing: Waiting...")  # Reset label
        self.save_button.setEnabled(False)  # Disable save button
        self.send_to_reports_button.setEnabled(False)  # Disable send button
        self.report_text = None  # Clear report text

    def save_report(self, format_type):
        """Save the report in specified format"""
        if not self.report_text:  # Check if there’s a report
            QMessageBox.warning(self, "Warning", "No report to save.")  # Show warning
            return
        file_path, _ = QFileDialog.getSaveFileName(self, "Save Report", "",
                                                   f"{format_type.upper()} Files (*.{format_type})")  # Open save dialog
        if not file_path:  # Check if user canceled
            return

        try:
            if format_type == "txt":  # Save as TXT
                with open(file_path, "w", encoding="utf-8") as file:
                    file.write(self.report_text)  # Write report text
            elif format_type == "pdf":  # Save as PDF
                from reportlab.pdfgen import canvas  # Import ReportLab canvas
                from reportlab.lib.pagesizes import letter  # Import letter page size

                # Create Canvas object using ReportLab
                c = canvas.Canvas(file_path, pagesize=letter)  # Initialize PDF
                c.setFont("Helvetica", 12)  # Set font (supports basic UTF-8)
                y = 750  # Starting vertical position
                lines = self.report_text.split("\n")  # Split text into lines
                for line in lines:  # Iterate over lines
                    if line.strip():  # Skip empty lines
                        c.drawString(50, y, line)  # Draw text
                        y -= 15  # Move down
                        if y < 50:  # If bottom reached, add new page
                            c.showPage()
                            y = 750
                c.save()  # Save PDF
            elif format_type == "json":  # Save as JSON
                with open(file_path, "w", encoding="utf-8") as file:
                    json.dump({"report": self.report_text}, file, indent=4)  # Write JSON
            elif format_type == "csv":  # Save as CSV
                with open(file_path, "w", newline='', encoding="utf-8") as file:
                    writer = csv.writer(file)  # Create CSV writer
                    writer.writerow(["Report"])  # Write header
                    writer.writerow([self.report_text])  # Write report
            elif format_type == "xlsx":  # Save as Excel
                if pd is None:  # Check if pandas is available
                    raise ImportError("Install pandas and openpyxl for Excel support.")
                pd.DataFrame({"Report": [self.report_text]}).to_excel(file_path, index=False)  # Write to Excel
            QMessageBox.information(self, "Success", f"Report saved as {format_type.upper()}.")  # Show success message
        except Exception as e:  # Handle save errors
            QMessageBox.critical(self, "Error", f"Failed to save report: {str(e)}")  # Show error message

    def send_report_to_reports_page(self):
        """Send report to Reports page"""
        if not self.report_text or not self.reports_page:  # Check if report and reports_page exist
            return
        report_name, ok = QInputDialog.getText(self, "Report Name", "Enter a name for this report:")  # Prompt for name
        if ok and report_name:  # Check if input is valid
            self.reports_page.add_report(report_name, self.report_text)  # Send report
            QMessageBox.information(self, "Success", "Report sent to Reports page!")  # Show success message


if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    import sys

    # إنشاء تطبيق PyQt
    app = QApplication(sys.argv)

    # إنشاء نافذة Google SERP Analyzer (بدون ارتباط بصفحة التقارير أو إشارة الوضع الداكن لأغراض الاختبار)
    window = GoogleSerpPage(reports_page=None, dark_mode_signal=None)
    window.show()

    # تشغيل التطبيق
    sys.exit(app.exec())