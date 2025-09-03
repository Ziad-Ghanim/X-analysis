# Explanatory comment: Importing PyQt6 widgets for GUI components, reportlab for PDF generation, and other libraries for file handling and data processing
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QTextEdit, QFileDialog, QListWidget, QMessageBox, QHBoxLayout
)
from PyQt6.QtCore import Qt
from reportlab.pdfgen import canvas  # Explanatory comment: Replacing FPDF with reportlab for PDF creation
import csv
import json
import pandas as pd
import os

# Explanatory comment: Class for managing and displaying reports in a PyQt6 interface
class ReportsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.reports = {}  # Explanatory comment: Dictionary to store reports
        self.reports_file = "reports_data.json"  # Explanatory comment: File to save reports persistently
        self.load_reports()  # Explanatory comment: Load reports on startup
        self.init_ui()

    def init_ui(self):
        # Explanatory comment: Sets up the user interface layout
        layout = QVBoxLayout()

        # Explanatory comment: Page title
        self.label = QLabel("📊 Reports Dashboard")
        self.label.setStyleSheet("font-size: 24px; font-weight: bold; color: #2c3e50; padding: 10px;")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.label)

        # Explanatory comment: Instruction label for user guidance
        self.instruction_label = QLabel("Select one or more reports to view or manage:")
        self.instruction_label.setStyleSheet("font-size: 16px; color: #555; padding: 5px;")
        layout.addWidget(self.instruction_label)

        # Explanatory comment: List widget for displaying reports with multi-selection capability
        self.report_list = QListWidget()
        self.report_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        self.report_list.itemSelectionChanged.connect(self.display_selected_reports)
        self.report_list.setStyleSheet("""
            QListWidget {
                border: 1px solid #bdc3c7;
                border-radius: 4px;
                padding: 5px;
                font-size: 14px;
            }
            QListWidget::item:selected {
                background-color: #3498db;
                color: white;
            }
        """)
        layout.addWidget(self.report_list)

        # Explanatory comment: Text area for displaying selected report content
        self.report_output = QTextEdit()
        self.report_output.setReadOnly(True)
        self.report_output.setStyleSheet("""
            QTextEdit {
                border: 1px solid #ecf0f1;
                border-radius: 4px;
                padding: 10px;
                font-family: Consolas;
                font-size: 14px;
            }
        """)
        layout.addWidget(self.report_output)

        # Explanatory comment: Layout for control buttons
        button_layout = QHBoxLayout()

        self.save_pdf_button = QPushButton("💾 Save as PDF")
        self.save_pdf_button.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c; 
                color: white; 
                font-size: 14px; 
                font-weight: bold; 
                padding: 8px; 
                border-radius: 4px;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        self.save_pdf_button.clicked.connect(lambda: self.save_report("pdf"))
        self.save_pdf_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_pdf_button.setEnabled(False)
        button_layout.addWidget(self.save_pdf_button)

        self.save_txt_button = QPushButton("💾 Save as TXT")
        self.save_txt_button.setStyleSheet("""
            QPushButton {
                background-color: #2ecc71; 
                color: white; 
                font-size: 14px; 
                font-weight: bold; 
                padding: 8px; 
                border-radius: 4px;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        self.save_txt_button.clicked.connect(lambda: self.save_report("txt"))
        self.save_txt_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_txt_button.setEnabled(False)
        button_layout.addWidget(self.save_txt_button)

        self.save_csv_button = QPushButton("💾 Save as CSV")
        self.save_csv_button.setStyleSheet("""
            QPushButton {
                background-color: #3498db; 
                color: white; 
                font-size: 14px; 
                font-weight: bold; 
                padding: 8px; 
                border-radius: 4px;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        self.save_csv_button.clicked.connect(lambda: self.save_report("csv"))
        self.save_csv_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_csv_button.setEnabled(False)
        button_layout.addWidget(self.save_csv_button)

        self.save_excel_button = QPushButton("💾 Save as Excel")
        self.save_excel_button.setStyleSheet("""
            QPushButton {
                background-color: #8e44ad; 
                color: white; 
                font-size: 14px; 
                font-weight: bold; 
                padding: 8px; 
                border-radius: 4px;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        self.save_excel_button.clicked.connect(lambda: self.save_report("excel"))
        self.save_excel_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_excel_button.setEnabled(False)
        button_layout.addWidget(self.save_excel_button)

        self.save_json_button = QPushButton("💾 Save as JSON")
        self.save_json_button.setStyleSheet("""
            QPushButton {
                background-color: #f39c12; 
                color: white; 
                font-size: 14px; 
                font-weight: bold; 
                padding: 8px; 
                border-radius: 4px;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        self.save_json_button.clicked.connect(lambda: self.save_report("json"))
        self.save_json_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_json_button.setEnabled(False)
        button_layout.addWidget(self.save_json_button)

        self.delete_button = QPushButton("🗑️ Delete Selected")
        self.delete_button.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c; 
                color: white; 
                font-size: 14px; 
                font-weight: bold; 
                padding: 8px; 
                border-radius: 4px;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        self.delete_button.clicked.connect(self.delete_selected_reports)
        self.delete_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.delete_button.setEnabled(False)
        button_layout.addWidget(self.delete_button)

        layout.addLayout(button_layout)
        self.setLayout(layout)

        # Explanatory comment: Updates the report list after initializing the UI
        self.update_report_list()

    def load_reports(self):
        """Explanatory comment: Loads reports from a JSON file on startup"""
        if os.path.exists(self.reports_file):
            try:
                with open(self.reports_file, "r", encoding="utf-8") as file:
                    self.reports = json.load(file)
            except Exception as e:
                QMessageBox.warning(self, "⚠️ Warning", f"Error loading reports: {str(e)}")
                self.reports = {}

    def save_reports(self):
        """Explanatory comment: Saves reports to a JSON file on close"""
        try:
            with open(self.reports_file, "w", encoding="utf-8") as file:
                json.dump(self.reports, file, indent=4)
        except Exception as e:
            QMessageBox.warning(self, "⚠️ Warning", f"Error saving reports: {str(e)}")

    def add_report(self, report_name, report_content):
        """Explanatory comment: Adds a new report to the reports dictionary"""
        self.reports[report_name] = report_content
        self.update_report_list()
        self.save_reports()  # Explanatory comment: Saves reports after adding

    def update_report_list(self):
        """Explanatory comment: Updates the report list in ascending order with numbering"""
        self.report_list.clear()
        sorted_reports = sorted(self.reports.keys())  # Explanatory comment: Sorts alphabetically
        for idx, report_name in enumerate(sorted_reports, 1):
            self.report_list.addItem(f"{idx}. {report_name}")

    def display_selected_reports(self):
        """Explanatory comment: Displays content of selected reports in the text area"""
        selected_items = self.report_list.selectedItems()
        if not selected_items:
            self.report_output.clear()
            self.enable_buttons(False)
            return

        report_text = ""
        for item in selected_items:
            # Explanatory comment: Extracts report name without the number prefix
            report_name = item.text().split(". ", 1)[1]
            report_text += f"Report: {report_name}\n{'=' * 50}\n{self.reports[report_name]}\n\n"

        self.report_output.setText(report_text.strip())
        self.enable_buttons(True)

    def delete_selected_reports(self):
        """Explanatory comment: Deletes selected reports from the list"""
        selected_items = self.report_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "⚠️ Warning", "Please select at least one report to delete.")
            return

        # Explanatory comment: Confirms deletion with the user
        reply = QMessageBox.question(self, "🗑️ Confirm Deletion",
                                     f"Are you sure you want to delete {len(selected_items)} report(s)?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            for item in selected_items:
                report_name = item.text().split(". ", 1)[1]
                del self.reports[report_name]
            self.update_report_list()
            self.report_output.clear()
            self.enable_buttons(False)
            self.save_reports()  # Explanatory comment: Saves reports after deletion
            QMessageBox.information(self, "✅ Success", "Selected reports deleted successfully.")

    def save_report(self, format_type):
        """Explanatory comment: Saves selected reports in the specified format"""
        selected_items = self.report_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "⚠️ Warning", "Please select at least one report to save.")
            return

        # Explanatory comment: Dictionary of file types for the save dialog
        file_types = {
            "txt": "Text Files (*.txt)",
            "pdf": "PDF Files (*.pdf)",
            "csv": "CSV Files (*.csv)",
            "excel": "Excel Files (*.xlsx)",
            "json": "JSON Files (*.json)"
        }

        file_path, _ = QFileDialog.getSaveFileName(self, "📂 Save Report", "",
                                                   file_types.get(format_type, "Text Files (*.txt)"))
        if not file_path:
            return

        try:
            if len(selected_items) == 1:
                # Explanatory comment: Saves a single report
                report_name = selected_items[0].text().split(". ", 1)[1]
                report_content = self.reports[report_name]
                self._save_single_report(report_content, file_path, format_type, report_name)
            else:
                # Explanatory comment: Saves multiple reports
                combined_content = []
                for item in selected_items:
                    report_name = item.text().split(". ", 1)[1]
                    combined_content.append({"name": report_name, "content": self.reports[report_name]})
                self._save_multiple_reports(combined_content, file_path, format_type)

            QMessageBox.information(self, "✅ Success", f"Report(s) saved successfully as {format_type.upper()}.")
        except Exception as e:
            QMessageBox.critical(self, "❌ Error", f"Error while saving report: {str(e)}")

    def _save_single_report(self, content, file_path, format_type, report_name):
        """Explanatory comment: Saves a single report in the specified format"""
        if format_type == "txt":
            with open(file_path, "w", encoding="utf-8") as file:
                file.write(content)
        elif format_type == "pdf":
            try:
                # Explanatory comment: Uses ReportLab to create a PDF
                c = canvas.Canvas(file_path, pagesize=(595, 842))  # Explanatory comment: A4 page size
                c.setFont("Helvetica", 12)  # Explanatory comment: Default font supporting UTF-8
                y = 800  # Explanatory comment: Starting vertical position
                lines = content.split('\n')
                for line in lines:
                    if line.strip():  # Explanatory comment: Skips empty lines
                        c.drawString(50, y, line)  # Explanatory comment: Draws text
                        y -= 15  # Explanatory comment: Moves down
                        if y < 50:  # Explanatory comment: Adds new page if bottom is reached
                            c.showPage()
                            y = 800
                c.save()
            except Exception as e:
                QMessageBox.critical(self, "❌ PDF Error", f"Failed to save PDF: {str(e)}")
        elif format_type == "csv":
            with open(file_path, "w", newline='', encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["Report Name", report_name])
                for line in content.split('\n'):
                    writer.writerow([line])
        elif format_type == "excel":
            data = []
            for line in content.split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    data.append({"Field": key.strip(), "Value": value.strip()})
                else:
                    data.append({"Field": line.strip(), "Value": ""})

            if data:
                df = pd.DataFrame(data, columns=["Field", "Value"])
                df.to_excel(file_path, index=False)
            else:
                with open(file_path, "w", encoding="utf-8") as file:
                    file.write("No valid data to save.")
        elif format_type == "json":
            with open(file_path, "w", encoding="utf-8") as file:
                json.dump({"report_name": report_name, "content": content.split('\n')}, file, indent=4)

    def _save_multiple_reports(self, reports, file_path, format_type):
        """Explanatory comment: Saves multiple reports in the specified format"""
        if format_type == "txt":
            with open(file_path, "w", encoding="utf-8") as file:
                for report in reports:
                    file.write(f"Report: {report['name']}\n{'=' * 50}\n{report['content']}\n\n")
        elif format_type == "pdf":
            try:
                # Explanatory comment: Uses ReportLab to create a PDF
                c = canvas.Canvas(file_path, pagesize=(595, 842))  # Explanatory comment: A4 page size
                c.setFont("Helvetica", 12)  # Explanatory comment: Default font supporting UTF-8
                y = 800  # Explanatory comment: Starting vertical position
                for report in reports:
                    if y < 50:  # Explanatory comment: Adds new page if bottom is reached
                        c.showPage()
                        y = 800
                    c.drawString(50, y, f"Report: {report['name']}")
                    y -= 15
                    c.drawString(50, y, "=" * 50)
                    y -= 15
                    lines = report['content'].split('\n')
                    for line in lines:
                        if line.strip():  # Explanatory comment: Skips empty lines
                            y -= 15
                            if y < 50:  # Explanatory comment: Adds new page if bottom is reached
                                c.showPage()
                                y = 800
                            c.drawString(50, y, line)
                    y -= 15  # Explanatory comment: Space between reports
                c.save()
            except Exception as e:
                QMessageBox.critical(self, "❌ PDF Error", f"Failed to save PDF: {str(e)}")
        elif format_type == "csv":
            with open(file_path, "w", newline='', encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["Report Name", "Content"])
                for report in reports:
                    writer.writerow([report['name'], report['content'].replace('\n', ' | ')])
        elif format_type == "excel":
            data = []
            for report in reports:
                data.append({"Report Name": report['name'], "Content": "", "Field": "", "Value": ""})
                for line in report['content'].split('\n'):
                    if ':' in line:
                        key, value = line.split(':', 1)
                        data.append({
                            "Report Name": "",
                            "Content": "",
                            "Field": key.strip(),
                            "Value": value.strip()
                        })
                    else:
                        data.append({
                            "Report Name": "",
                            "Content": "",
                            "Field": line.strip(),
                            "Value": ""
                        })

            if data:
                df = pd.DataFrame(data, columns=["Report Name", "Content", "Field", "Value"])
                df.to_excel(file_path, index=False)
            else:
                with open(file_path, "w", encoding="utf-8") as file:
                    file.write("No valid data to save.")
        elif format_type == "json":
            with open(file_path, "w", encoding="utf-8") as file:
                json.dump(reports, file, indent=4)

    def enable_buttons(self, enabled):
        """Explanatory comment: Enables or disables control buttons"""
        self.save_txt_button.setEnabled(enabled)
        self.save_pdf_button.setEnabled(enabled)
        self.save_csv_button.setEnabled(enabled)
        self.save_excel_button.setEnabled(enabled)
        self.save_json_button.setEnabled(enabled)
        self.delete_button.setEnabled(enabled)

    def closeEvent(self, event):
        """Explanatory comment: Called when the page is closed"""
        self.save_reports()  # Explanatory comment: Saves reports before closing
        event.accept()