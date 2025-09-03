# Import necessary libraries for creating the user interface and data analysis
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox, QFileDialog,
    QHBoxLayout, QProgressBar, QGridLayout, QApplication, QScrollArea
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap, QImage
import requests
import time
from bs4 import BeautifulSoup
import os


# Thread class for extracting images from a webpage
class ImageExtractorThread(QThread):
    progress = pyqtSignal(int)  # Signal to update progress bar
    result = pyqtSignal(list)  # Signal to send list of image URLs
    error = pyqtSignal(str)  # Signal to send error message

    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        try:
            # Set up request header to mimic a browser
            headers = {"User-Agent": "Mozilla/5.0"}
            response = requests.get(self.url, headers=headers, timeout=10)
            response.raise_for_status()  # Check for successful request
            soup = BeautifulSoup(response.text, 'html.parser')  # Parse HTML
            images = soup.find_all('img')  # Extract all <img> elements

            image_urls = []
            total_images = len(images)
            for i, img in enumerate(images):
                src = img.get('src', '')
                if src:
                    # Convert relative URLs to absolute URLs
                    if not src.startswith('http'):
                        src = requests.compat.urljoin(self.url, src)
                    image_urls.append(src)
                # Emit progress for URL extraction (50% of the total process)
                self.progress.emit(int((i + 1) / total_images * 50) if total_images else 50)

            self.result.emit(image_urls)  # Send the list of image URLs

        except requests.RequestException as e:
            self.error.emit(f"Failed to fetch website: {str(e)}")  # Handle request errors


# UI class for the Image Extractor tab
class ImageExtractorTab(QWidget):
    def __init__(self):
        super().__init__()
        self.image_urls = []  # To store extracted image URLs
        self.selected_image = None  # To store the selected image URL
        self.progress_bar = QProgressBar()  # Progress bar
        self.progress_label = QLabel("Processing: Waiting...")  # Progress status label
        self.image_labels = []  # To store image labels for selection
        self.is_dark_mode = False  # Add dark mode support
        self.init_ui()  # Initialize user interface

    def init_ui(self):
        # Create vertical layout for the interface
        layout = QVBoxLayout()

        # Add title label
        self.title_label = QLabel("🖼 Image Extractor")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #2c3e50;")
        layout.addWidget(self.title_label)

        # URL input field
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Enter website URL (e.g., https://example.com)")
        self.url_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px;")
        layout.addWidget(self.url_input)

        # Horizontal layout for buttons
        control_layout = QHBoxLayout()
        self.extract_button = QPushButton("🚀 Extract Images")
        self.extract_button.setStyleSheet(
            "background-color: #3498db; color: white; font-weight: bold; padding: 8px; border-radius: 4px;")
        self.extract_button.clicked.connect(self.extract_images)  # Connect button to image extraction
        self.extract_button.setCursor(Qt.CursorShape.PointingHandCursor)
        control_layout.addWidget(self.extract_button)

        self.refresh_button = QPushButton("⭮")
        self.refresh_button.setStyleSheet(
            "background-color: #95a5a6; color: white; font-size: 16px; padding: 5px; border-radius: 4px; max-width: 40px;")
        self.refresh_button.setToolTip("Reset Page")
        self.refresh_button.clicked.connect(self.reset_page)  # Connect button to reset
        self.refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        control_layout.addWidget(self.refresh_button)

        layout.addLayout(control_layout)

        # Progress status label
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.progress_label.setStyleSheet("color: #2c3e50;")
        layout.addWidget(self.progress_label)

        # Progress bar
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
            """)
        layout.addWidget(self.progress_bar)

        # Scrollable area for image grid
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.image_widget = QWidget()
        self.image_grid = QGridLayout()
        self.image_widget.setLayout(self.image_grid)
        self.scroll_area.setWidget(self.image_widget)
        self.update_scroll_style()  # Apply scrollbar style
        layout.addWidget(self.scroll_area)

        # Download button
        button_layout = QHBoxLayout()
        self.download_button = QPushButton("💾 Download")
        self.download_button.setStyleSheet(
            "background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;")
        self.download_button.setEnabled(False)
        self.download_button.clicked.connect(self.download_image)  # Connect button to download
        self.download_button.setCursor(Qt.CursorShape.PointingHandCursor)
        button_layout.addWidget(self.download_button)

        layout.addLayout(button_layout)
        self.setLayout(layout)

    def update_style(self, is_dark_mode):
        self.is_dark_mode = is_dark_mode
        self.update_title_style()
        self.update_progress_style()
        self.update_scroll_style()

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

    def update_scroll_style(self):
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
            }
            QScrollBar:vertical {
                border: none;
                background: #2c3e50;""" + (" color: #ffffff;" if self.is_dark_mode else " color: #2c3e50;") + """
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
            QScrollArea {
                border: none;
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
        """)

    # Extract images from the specified website
    def extract_images(self):
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Warning", "Please enter a website URL.")
            return

        self.progress_bar.setVisible(True)
        self.progress_label.setText("Processing: Fetching data...")
        self.progress_bar.setValue(0)
        self.extract_button.setEnabled(False)
        self.clear_image_grid()

        self.worker = ImageExtractorThread(url)
        self.worker.progress.connect(self.update_progress)
        self.worker.result.connect(self.display_images)
        self.worker.error.connect(self.show_error)
        self.worker.start()

    # Update progress bar
    def update_progress(self, value):
        self.progress_bar.setValue(value)
        self.progress_label.setText(f"Processing: {value}%")

    # Clear the image grid
    def clear_image_grid(self):
        for label in self.image_labels:
            self.image_grid.removeWidget(label)
            label.deleteLater()
        self.image_labels.clear()
        self.selected_image = None
        self.download_button.setEnabled(False)

    # Display extracted images in a grid
    def display_images(self, image_urls):
        self.image_urls = image_urls
        total_images = len(image_urls)

        # Clear previous images
        self.clear_image_grid()

        # Display images in a grid
        columns = 4  # Number of columns in the grid
        for i, url in enumerate(image_urls):
            try:
                # Download image and create thumbnail
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                image = QImage.fromData(response.content)
                pixmap = QPixmap.fromImage(image).scaled(150, 150, Qt.AspectRatioMode.KeepAspectRatio)

                # Create a label for the image
                image_label = QLabel()
                image_label.setPixmap(pixmap)
                image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                image_label.setStyleSheet("border: 2px solid transparent; padding: 5px;")
                image_label.setProperty("url", url)  # Store URL in the label
                image_label.mousePressEvent = lambda event, label=image_label: self.select_image(label)
                image_label.setCursor(Qt.CursorShape.PointingHandCursor)

                # Add to grid
                row = i // columns
                col = i % columns
                self.image_grid.addWidget(image_label, row, col)
                self.image_labels.append(image_label)

                # Update progress for image loading (50% to 100%)
                progress = 50 + int((i + 1) / total_images * 50) if total_images else 100
                self.progress_bar.setValue(progress)
                self.progress_label.setText(f"Processing: {progress}%")

            except requests.RequestException:
                # Skip failed images silently
                pass

        self.progress_bar.setVisible(False)
        self.progress_label.setText("Processing: Waiting...")
        self.extract_button.setEnabled(True)

    # Select an image from the grid
    def select_image(self, label):
        # Reset border of previously selected image
        for lbl in self.image_labels:
            lbl.setStyleSheet("border: 2px solid transparent; padding: 5px;")

        # Highlight selected image
        label.setStyleSheet("border: 2px solid #3498db; padding: 5px;")
        self.selected_image = label.property("url")
        self.download_button.setEnabled(True)

    # Show error message
    def show_error(self, message):
        self.clear_image_grid()
        error_label = QLabel(f"❌ Error: {message}")
        error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        error_label.setStyleSheet("color: red; font-size: 16px;")
        self.image_grid.addWidget(error_label, 0, 0)
        self.image_labels.append(error_label)
        self.progress_bar.setVisible(False)
        self.progress_label.setText("Processing: Waiting...")
        self.extract_button.setEnabled(True)

    # Reset the page
    def reset_page(self):
        self.url_input.clear()
        self.clear_image_grid()
        self.progress_bar.setVisible(False)
        self.progress_label.setText("Processing: Waiting...")
        self.image_urls = []

    # Download the selected image as PNG
    def download_image(self):
        if not self.selected_image:
            QMessageBox.warning(self, "Warning", "Please select an image to download.")
            return

        file_path, _ = QFileDialog.getSaveFileName(self, "Save Image", "image.png", "PNG Files (*.png)")
        if not file_path:
            return

        try:
            response = requests.get(self.selected_image, timeout=5)
            response.raise_for_status()
            image = QImage.fromData(response.content)
            image.save(file_path, "PNG")
            QMessageBox.information(self, "✅ Success", "Image downloaded as PNG.")
        except Exception as e:
            QMessageBox.critical(self, "❌ Error", f"Error while downloading image: {str(e)}")


def main():
    # Create a PyQt application
    app = QApplication([])

    # Create main window
    window = QWidget()
    window.setWindowTitle("Image Extractor")
    window.setGeometry(100, 100, 800, 600)  # Set window size and position

    # Create Image Extractor tab and add it to the window
    extractor_tab = ImageExtractorTab()
    layout = QVBoxLayout()
    layout.addWidget(extractor_tab)
    window.setLayout(layout)

    # Show the window
    window.show()

    # Start the application loop
    app.exec()

if __name__ == "__main__":
    main()

