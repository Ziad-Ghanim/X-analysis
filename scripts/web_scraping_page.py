# Import libraries for HTTP requests and HTML parsing
import requests
from bs4 import BeautifulSoup

# Import PyQt6 modules for GUI components
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox, QHBoxLayout, QFileDialog, QInputDialog, QProgressBar, QMenu, QApplication
)
# Import Qt core module for alignment and other constants
from PyQt6.QtCore import Qt

# Import FPDF for PDF generation and CSV for CSV file handling
from fpdf import FPDF
import csv
import json

# Try to import pandas for Excel file handling; set to None if not available
try:
    import pandas as pd
except ImportError:
    pd = None

import sys  # Import sys module for system-related operations
import logging  # Import logging module for debug/error logging

logger = logging.getLogger(__name__)  # Create logger instance for this module

# Define the WebScrapingPage class, a QWidget for scraping website data
class WebScrapingPage(QWidget):
    def __init__(self, reports_page, dark_mode_signal=None):
        super().__init__()  # Call parent QWidget constructor
        self.reports_page = reports_page  # Reference to the Reports page for sending reports
        self.selected_button = None  # Track the currently selected display button (Soup or Parsed)
        self.is_dark_mode = False  # Track dark mode state (default: light mode)
        # Define progress_bar and progress_label early to avoid attribute access errors
        self.progress_bar = QProgressBar()  # Progress bar widget for visual feedback
        self.progress_label = QLabel("Processing: Waiting...")  # Label to show processing status
        if dark_mode_signal:  # If dark mode signal is provided
            self.dark_mode_signal = dark_mode_signal  # Store the signal
            self.dark_mode_signal.connect(self.update_style)  # Connect signal to style update method
        self.init_ui()  # Initialize the user interface

    # Method to set up the UI layout for the Web Scraping page
    def init_ui(self):
        layout = QVBoxLayout()  # Main vertical layout for the page

        # Page title
        self.title_label = QLabel("🌐 Web Scraping Tool")  # Title label with emoji
        self.update_title_style()  # Apply styling to the title
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # Center-align the title
        layout.addWidget(self.title_label)  # Add title to the layout

        # Website URL input field
        self.url_input = QLineEdit()  # Text input for website URL
        self.url_input.setPlaceholderText("Enter website URL (e.g., https://example.com)")  # Placeholder text
        self.url_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px;")  # Style input field
        layout.addWidget(self.url_input)  # Add input field to layout

        # Buttons for selecting data display type
        button_layout = QHBoxLayout()  # Horizontal layout for display buttons
        self.show_soup_button = QPushButton("Show as Soup")  # Button to show raw HTML soup
        self.show_soup_button.setStyleSheet("background-color: #95a5a6; color: white; font-weight: bold; padding: 8px; border-radius: 4px;")  # Style the button
        self.show_soup_button.clicked.connect(lambda: self.on_show_button_clicked(self.show_soup_button))  # Connect to button click handler
        self.show_soup_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor on hover
        button_layout.addWidget(self.show_soup_button)  # Add button to layout

        self.show_parsed_button = QPushButton("Show Parsed Data")  # Button to show parsed data
        self.show_parsed_button.setStyleSheet("background-color: #95a5a6; color: white; font-weight: bold; padding: 8px; border-radius: 4px;")  # Style the button
        self.show_parsed_button.clicked.connect(lambda: self.on_show_button_clicked(self.show_parsed_button))  # Connect to button click handler
        self.show_parsed_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor on hover
        button_layout.addWidget(self.show_parsed_button)  # Add button to layout

        layout.addLayout(button_layout)  # Add button layout to main layout

        # Scrape button to initiate website scraping
        self.scrape_button = QPushButton("Scrape Website")  # Button to start scraping
        self.scrape_button.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 8px; border-radius: 4px;")  # Style the button
        self.scrape_button.clicked.connect(self.scrape_website)  # Connect to scrape method
        self.scrape_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor on hover
        self.scrape_button.setEnabled(False)  # Initially disabled until a display type is selected
        layout.addWidget(self.scrape_button)  # Add button to layout

        # Progress label for status updates
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)  # Center-align the label
        self.update_progress_style()  # Apply styling to progress label
        layout.addWidget(self.progress_label)  # Add label to layout

        # Progress bar for visual feedback
        self.progress_bar.setVisible(False)  # Initially hidden
        self.update_progress_style()  # Apply styling to progress bar
        layout.addWidget(self.progress_bar)  # Add progress bar to layout

        # Output area to display scraping results
        self.output_area = QTextEdit()  # Text area for results
        self.output_area.setReadOnly(True)  # Make it read-only
        self.update_output_area_style()  # Apply styling to output area
        layout.addWidget(self.output_area)  # Add output area to layout

        # Buttons for saving and sending the report
        save_button_layout = QHBoxLayout()  # Horizontal layout for save/send buttons
        self.save_button = QPushButton("💾 Save As")  # Button to save the report
        self.save_button.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;")  # Style the button
        self.save_button.setEnabled(False)  # Initially disabled
        self.save_menu = QMenu(self)  # Create a dropdown menu for save options
        self.save_menu.addAction("Save as TXT", lambda: self.save_report("txt"))  # Add TXT save option
        self.save_menu.addAction("Save as PDF", lambda: self.save_report("pdf"))  # Add PDF save option
        self.save_menu.addAction("Save as JSON", lambda: self.save_report("json"))  # Add JSON save option
        self.save_menu.addAction("Save as CSV", lambda: self.save_report("csv"))  # Add CSV save option
        self.save_menu.addAction("Save as Excel", lambda: self.save_report("xlsx"))  # Add Excel save option
        self.save_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor on hover
        self.save_button.setMenu(self.save_menu)  # Attach menu to save button
        save_button_layout.addWidget(self.save_button)  # Add save button to layout

        self.send_to_reports_button = QPushButton("📤 Send to Reports")  # Button to send report to Reports page
        self.send_to_reports_button.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;")  # Style the button
        self.send_to_reports_button.clicked.connect(self.send_to_reports)  # Connect to send method
        self.send_to_reports_button.setEnabled(False)  # Initially disabled
        self.send_to_reports_button.setCursor(Qt.CursorShape.PointingHandCursor)  # Set hand cursor on hover
        save_button_layout.addWidget(self.send_to_reports_button)  # Add send button to layout

        layout.addLayout(save_button_layout)  # Add save/send layout to main layout
        self.setLayout(layout)  # Set the main layout for the widget

    # Method to update UI styles based on dark mode state
    def update_style(self, is_dark_mode):
        self.is_dark_mode = is_dark_mode  # Update dark mode state
        self.update_title_style()  # Update title styling
        self.update_progress_style()  # Update progress bar and label styling
        self.update_output_area_style()  # Update output area styling

    # Method to update the title label style based on dark mode
    def update_title_style(self):
        self.title_label.setStyleSheet(
            "font-size: 20px; font-weight: bold; color: #ffffff;" if self.is_dark_mode else
            "font-size: 20px; font-weight: bold; color: #2c3e50;"
        )  # Set title style based on mode

    # Method to update the progress bar and label style based on dark mode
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
        )  # Set progress bar style based on mode
        self.progress_label.setStyleSheet("color: #ffffff;" if self.is_dark_mode else "color: #2c3e50;")  # Set label style

    # Method to update the output area style based on dark mode
    def update_output_area_style(self):
        self.output_area.setStyleSheet(
            "padding: 10px; border: 1px solid #bdc3c7; font-family: Consolas; background-color: #2c3e50; color: #ffffff;"
            if self.is_dark_mode else
            "padding: 10px; border: 1px solid #ecf0f1; font-family: Consolas;"
        )  # Set output area style based on mode

    # Method to handle clicks on display type buttons (Soup or Parsed)
    def on_show_button_clicked(self, button):
        url = self.url_input.text().strip()  # Get URL from input field

        if not url:
            QMessageBox.warning(self, "⚠️ Warning", "Please enter a website URL.")  # Warn if URL is empty
            return

        if self.selected_button:  # If another button was previously selected
            self.selected_button.setStyleSheet("background-color: #95a5a6; color: white; font-weight: bold; padding: 8px; border-radius: 4px;")  # Reset its style

        self.selected_button = button  # Set the clicked button as selected
        self.selected_button.setStyleSheet("background-color: #2ecc71; color: white; font-weight: bold; padding: 8px; border-radius: 4px;")  # Highlight selected button
        self.scrape_button.setEnabled(True)  # Enable the scrape button

    # Method to scrape the website and display results based on selected button
    def scrape_website(self):
        url = self.url_input.text().strip()  # Get URL from input field

        if not url:
            QMessageBox.warning(self, "⚠️ Warning", "Please enter a website URL.")  # Warn if URL is empty
            return

        # Show progress bar during fetching (visual only, no real progress tracking)
        self.progress_bar.setVisible(True)  # Make progress bar visible
        self.progress_label.setText("Processing: Fetching data...")  # Update status label

        try:
            response = requests.get(url)  # Fetch website content
            response.raise_for_status()  # Raise exception for bad status codes

            self.soup = BeautifulSoup(response.text, 'html.parser')  # Parse HTML with BeautifulSoup
            self.show_soup_button.setEnabled(True)  # Enable soup button
            self.show_parsed_button.setEnabled(True)  # Enable parsed data button
            self.save_button.setEnabled(True)  # Enable save button
            self.send_to_reports_button.setEnabled(True)  # Enable send button

            if self.selected_button == self.show_soup_button:  # If "Show as Soup" is selected
                self.show_as_soup()  # Display raw HTML
            elif self.selected_button == self.show_parsed_button:  # If "Show Parsed Data" is selected
                self.show_parsed_data()  # Display parsed data

        except requests.exceptions.RequestException as e:
            self.output_area.setText(f"❌ Error: Failed to fetch the website. {str(e)}")  # Show request error
        except Exception as e:
            self.output_area.setText(f"❌ Error: {str(e)}")  # Show general error

        # Hide progress bar after completion
        self.progress_bar.setVisible(False)  # Hide progress bar
        self.progress_label.setText("")  # Clear status label

    # Method to display raw HTML soup in the output area
    def show_as_soup(self):
        if hasattr(self, 'soup'):  # Check if soup object exists
            self.output_area.setText(str(self.soup))  # Display raw HTML as string

    # Method to display parsed data (title, meta description, links) in the output area
    def show_parsed_data(self):
        if hasattr(self, 'soup'):  # Check if soup object exists
            title = self.soup.title.string if self.soup.title else "No title found"  # Extract page title
            meta_desc = self.soup.find('meta', attrs={'name': 'description'})  # Find meta description tag
            description = meta_desc['content'] if meta_desc else "No description found"  # Extract description
            links = [a['href'] for a in self.soup.find_all('a', href=True)]  # Extract all links

            # Format the parsed data as text
            result_text = f"🌐 Website: {self.url_input.text()}\n"
            result_text += "=" * 50 + "\n"
            result_text += f"📌 Title: {title}\n"
            result_text += f"📌 Meta Description: {description}\n"
            result_text += "🔗 Links:\n"
            for link in links:
                result_text += f"- {link}\n"

            self.output_area.setText(result_text)  # Display parsed data in output area

    # Method to save the report in various formats
    def save_report(self, format_type):
        if not hasattr(self, 'soup'):  # Check if data has been scraped
            QMessageBox.warning(self, "⚠️ Warning", "No data to save. Scrape a website first!")  # Warn if no data
            return

        report_data = self.output_area.toPlainText()  # Get current text from output area

        # Convert data to dictionary format for structured formats (JSON, CSV, Excel)
        if format_type in ["json", "csv", "xlsx"]:
            parsed_data = self.show_parsed_data()  # Call to ensure latest parsed data
            if hasattr(self, 'soup'):  # Check if soup object exists
                title = self.soup.title.string if self.soup.title else "No title found"  # Extract title
                meta_desc = self.soup.find('meta', attrs={'name': 'description'})  # Find meta description
                description = meta_desc['content'] if meta_desc else "No description found"  # Extract description
                links = [a['href'] for a in self.soup.find_all('a', href=True)]  # Extract links
                data = [{
                    "website": self.url_input.text(),
                    "title": title,
                    "meta_description": description,
                    "links": links
                }]  # Structure data as a list of dictionaries
            else:
                data = [{"content": report_data}]  # Fallback for unstructured data
        else:
            data = report_data  # Use raw text for TXT and PDF

        # Define file type filters for save dialog
        file_types = {
            "txt": "Text Files (*.txt)",
            "pdf": "PDF Files (*.pdf)",
            "json": "JSON Files (*.json)",
            "csv": "CSV Files (*.csv)",
            "xlsx": "Excel Files (*.xlsx)"
        }

        # Open save dialog to get file path
        file_path, _ = QFileDialog.getSaveFileName(self, "📂 Save Report", "",
                                                   file_types.get(format_type, "Text Files (*.txt)"))
        if not file_path:
            return  # Exit if no file path selected

        try:
            if format_type == "txt":  # Save as plain text
                with open(file_path, "w", encoding="utf-8") as file:
                    file.write(report_data)
            elif format_type == "pdf":  # Save as PDF
                pdf = FPDF()  # Create PDF instance
                pdf.add_page()  # Add a page
                pdf.set_font("Arial", size=12)  # Set font
                pdf.multi_cell(0, 10, report_data)  # Add text to PDF
                pdf.output(file_path)  # Save PDF file
            elif format_type == "json":  # Save as JSON
                with open(file_path, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=4)  # Write JSON with indentation
            elif format_type == "csv":  # Save as CSV
                with open(file_path, "w", newline='', encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=["website", "title", "meta_description", "links"])  # Create CSV writer
                    writer.writeheader()  # Write header row
                    writer.writerows(data)  # Write data rows
            elif format_type == "xlsx":  # Save as Excel
                if pd is None:
                    raise ImportError("pandas and openpyxl are required for Excel export. Install them using 'pip install pandas openpyxl'.")  # Check for pandas
                df = pd.DataFrame(data)  # Create pandas DataFrame
                # Convert list of links to a string since Excel doesn’t support lists directly
                df['links'] = df['links'].apply(lambda x: ', '.join(x) if isinstance(x, list) else x)
                df.to_excel(file_path, index=False)  # Save to Excel file

            QMessageBox.information(self, "✅ Success", f"Report saved successfully as {format_type.upper()}.")  # Show success message
        except Exception as e:
            QMessageBox.critical(self, "❌ Error", f"Error while saving report: {str(e)}")  # Show error message

    # Method to send the report to the Reports page
    def send_to_reports(self):
        if not hasattr(self, 'soup'):  # Check if data has been scraped
            QMessageBox.warning(self, "⚠️ Warning", "No data to send. Scrape a website first!")  # Warn if no data
            return

        report_name, ok = QInputDialog.getText(self, "📄 Report Name", "Enter a name for this report:")  # Prompt for report name
        if ok and report_name.strip():  # If name provided
            report_content = self.output_area.toPlainText()  # Get current text from output area
            self.reports_page.add_report(report_name.strip(), report_content)  # Add report to Reports page
            QMessageBox.information(self, "✅ Success", "Report sent to Reports Page!")  # Show success message

# Dummy class to simulate a reports page for standalone testing
class DummyReportsPage:
    def add_report(self, name: str, content: str) -> None:
        logger.info(f"Report '{name}' added with content:\n{content}")

# الكلاس WebScrapingPage كما هو بدون تغيير
# (تم حذفه هنا للاختصار، لكن يجب الاحتفاظ به في الكود الأصلي)

# Main entry point for standalone execution
if __name__ == "__main__":
    # Setting up basic logging configuration
    logging.basicConfig(level=logging.INFO)

    # Creating the PyQt6 application instance
    app = QApplication(sys.argv)

    # Creating a dummy reports page for standalone mode
    reports_page = DummyReportsPage()

    # Creating and showing the WebScrapingPage window
    window = WebScrapingPage(reports_page=reports_page)
    window.show()

    # Starting the application event loop
    sys.exit(app.exec())