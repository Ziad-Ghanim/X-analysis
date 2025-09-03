import requests
from bs4 import BeautifulSoup
from collections import Counter
from PyQt6.QtWidgets import (
    QFileDialog, QMessageBox, QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QInputDialog,
    QTableWidget, QTableWidgetItem, QHeaderView, QHBoxLayout, QProgressBar, QMenu, QTextEdit
)
from PyQt6.QtCore import Qt
import json
import csv
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import re

try:
    import pandas as pd
except ImportError:
    pd = None

# Google Gemini API setup
GEMINI_API_KEY = "Enter Gemini API Here"  #Enter Gemini API Here
GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"

def extract_keywords_with_gemini(url):
    """Extract keywords using Google Gemini API and return the original text for frequency calculation"""
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')
        full_text = soup.get_text(separator=' ').lower()
        text_for_api = (soup.title.string if soup.title else "") + " " + full_text[:1000]
        words = re.findall(r'\b\w+\b', full_text)
        total_unique_words = len(set(words))

        prompt = f"Analyze the following text and extract the top 100 keywords with their importance scores (between 0 and 1). " \
                 f"Return the results in the exact format 'keyword:score', with each keyword and score on a new line. " \
                 f"For example:\nkeyword1:0.85\nkeyword2:0.72\n" \
                 f"Do not include any additional text, explanations, or formatting. Only return the list of keywords and scores.\n\nText:\n{text_for_api}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.0,
                "topK": 10,
                "topP": 0.1,
                "maxOutputTokens": 512
            }
        }

        headers = {"Content-Type": "application/json"}
        api_response = requests.post(f"{GEMINI_ENDPOINT}?key={GEMINI_API_KEY}", json=payload, headers=headers, timeout=15)
        api_response.raise_for_status()

        result = api_response.json()
        content = result["candidates"][0]["content"]["parts"][0]["text"].strip()

        keywords = {}
        for line in content.split('\n'):
            if ':' in line:
                word, score = line.split(':', 1)
                score = score.strip()
                try:
                    if score:
                        word = word.strip().lower()
                        keywords[word] = float(score)
                except ValueError:
                    pass

        if not keywords:
            return "لم يتم استخراج أي كلمات مفتاحية من الرابط.", None, total_unique_words

        return list(keywords.items())[:100], full_text, total_unique_words
    except requests.exceptions.RequestException as e:
        return f"خطأ أثناء جلب الرابط أو الاتصال بالـ API: {str(e)}", None, 0
    except Exception as e:
        return f"خطأ غير متوقع: {str(e)}", None, 0

class KeywordExtractor(QWidget):
    def __init__(self, reports_page=None, dark_mode_signal=None):
        super().__init__()
        self.reports_page = reports_page
        self.is_dark_mode = False
        self.keywords = None
        self.progress_bar = QProgressBar()
        self.progress_label = QLabel("Processing: 0/0 URLs")
        if dark_mode_signal:
            self.dark_mode_signal = dark_mode_signal
            self.dark_mode_signal.connect(self.update_style)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        self.title_label = QLabel("🔍 Advanced Keyword Extractor")
        self.update_title_style()
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.title_label)

        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Enter target website URLs separated by commas")
        self.url_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px;")
        layout.addWidget(self.url_input)

        self.competitor_input = QLineEdit()
        self.competitor_input.setPlaceholderText("Enter competitor website URLs separated by commas (optional)")
        self.competitor_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px;")
        layout.addWidget(self.competitor_input)

        button_control_layout = QHBoxLayout()
        self.extract_button = QPushButton("Extract Keywords")
        self.extract_button.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 8px; border-radius: 4px;")
        self.extract_button.clicked.connect(self.run_keyword_extractor)
        self.extract_button.setCursor(Qt.CursorShape.PointingHandCursor)
        button_control_layout.addWidget(self.extract_button)

        self.refresh_button = QPushButton("⭮")
        self.refresh_button.setStyleSheet("background-color: #95a5a6; color: white; font-size: 16px; padding: 5px; border-radius: 4px; max-width: 40px;")
        self.refresh_button.setToolTip("Refresh Page")
        self.refresh_button.clicked.connect(self.reset_page)
        self.refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        button_control_layout.addWidget(self.refresh_button)

        layout.addLayout(button_control_layout)

        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.progress_label)

        self.progress_bar.setVisible(False)
        self.update_progress_style()
        layout.addWidget(self.progress_bar)

        self.keyword_count_label = QLabel("Total Unique Words in Site: 0 | Total Unique Keywords: 0 ")
        self.keyword_count_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.update_keyword_count_style()
        layout.addWidget(self.keyword_count_label)

        self.keyword_table = QTableWidget()
        self.keyword_table.setColumnCount(4)
        self.keyword_table.setHorizontalHeaderLabels(["Keyword", "Frequency", "Importance", "Competitor Freq"])
        self.keyword_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.update_table_style()
        layout.addWidget(self.keyword_table)

        self.report_area = QTextEdit()
        self.report_area.setReadOnly(True)
        self.update_report_style()
        layout.addWidget(self.report_area)

        button_layout = QHBoxLayout()
        self.save_button = QPushButton("💾 Save As")
        self.save_button.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;")
        self.save_button.setEnabled(False)
        self.save_menu = QMenu(self)
        self.save_menu.addAction("Save as TXT", lambda: self.save_keywords("txt"))
        self.save_menu.addAction("Save as PDF", lambda: self.save_keywords("pdf"))
        self.save_menu.addAction("Save as JSON", lambda: self.save_keywords("json"))
        self.save_menu.addAction("Save as CSV", lambda: self.save_keywords("csv"))
        self.save_menu.addAction("Save as Excel", lambda: self.save_keywords("xlsx"))
        self.save_button.setMenu(self.save_menu)
        self.save_button.setCursor(Qt.CursorShape.PointingHandCursor)
        button_layout.addWidget(self.save_button)

        self.send_to_reports_button = QPushButton("📤 Send to Reports")
        self.send_to_reports_button.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 6px; border-radius: 8px;")
        self.send_to_reports_button.clicked.connect(self.send_to_reports)
        self.send_to_reports_button.setEnabled(False)
        self.send_to_reports_button.setCursor(Qt.CursorShape.PointingHandCursor)
        button_layout.addWidget(self.send_to_reports_button)

        layout.addLayout(button_layout)
        self.setLayout(layout)

    def update_style(self, is_dark_mode):
        self.is_dark_mode = is_dark_mode
        self.update_title_style()
        self.update_table_style()
        self.update_progress_style()
        self.update_report_style()
        self.update_keyword_count_style()

    def update_title_style(self):
        self.title_label.setStyleSheet(
            "font-size: 20px; font-weight: bold; color: #ffffff;" if self.is_dark_mode else
            "font-size: 20px; font-weight: bold; color: #2c3e50;"
        )

    def update_table_style(self):
        self.keyword_table.setStyleSheet(
            """
            QTableWidget {
                border: 1px solid #bdc3c7; 
                background-color: #2c3e50; 
                color: #ffffff; 
                alternate-background-color: #34495e;
            }
            QHeaderView::section {
                background-color: #3498db; 
                color: white; 
                padding: 5px; 
                border: 1px solid #bdc3c7;
            }
            QTableWidget::item {
                padding: 5px;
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
            """ if self.is_dark_mode else
            """
            QTableWidget {
                border: 1px solid #ecf0f1; 
                background-color: #ffffff; 
                color: #2c3e50; 
                alternate-background-color: #f0f0f0;
            }
            QHeaderView::section {
                background-color: #3498db; 
                color: white; 
                padding: 5px; 
                border: 1px solid #ecf0f1;
            }
            QTableWidget::item {
                padding: 5px;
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

    def update_progress_style(self):
        self.progress_bar.setStyleSheet(
            "QProgressBar {border: 2px solid #bdc3c7; border-radius: 5px; background-color: #2c3e50; height: 20px; text-align: center;}"
            "QProgressBar::chunk {background-color: #e74c3c; border-radius: 3px; width: 10px; margin: 0.5px;}" if self.is_dark_mode else
            "QProgressBar {border: 2px solid #bdc3c7; border-radius: 5px; background-color: #f0f0f0; height: 20px; text-align: center;}"
            "QProgressBar::chunk {background-color: #2ecc71; border-radius: 3px; width: 10px; margin: 0.5px;}"
        )
        self.progress_label.setStyleSheet("color: #ffffff;" if self.is_dark_mode else "color: #2c3e50;")

    def update_report_style(self):
        self.report_area.setStyleSheet(
            """
            QTextEdit {
                padding: 10px;
                border: 1px solid #bdc3c7;
                font-family: Consolas;
                font-size: 16px;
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
            """ if self.is_dark_mode else
            """
            QTextEdit {
                padding: 10px;
                border: 1px solid #ecf0f1;
                font-family: Consolas;
                font-size: 16px;
                background-color: #ffffff;
                color: #2c3e50;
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

    def update_keyword_count_style(self):
        self.keyword_count_label.setStyleSheet(
            "font-size: 14px; color: #ffffff;" if self.is_dark_mode else
            "font-size: 14px; color: #2c3e50;"
        )

    def reset_page(self):
        self.url_input.clear()
        self.competitor_input.clear()
        self.keyword_table.setRowCount(0)
        self.report_area.clear()
        self.keyword_count_label.setText("Total Unique Words in Site: 0 | Total Unique Keywords: 0 ")
        self.save_button.setEnabled(False)
        self.send_to_reports_button.setEnabled(False)
        self.progress_bar.setVisible(False)
        self.progress_bar.setValue(0)
        if hasattr(self, 'keywords'):
            del self.keywords

    def compare_with_competitors(self, target_keywords, competitor_urls):
        competitor_keywords = Counter()

        def fetch_competitor_keywords(url):
            result, _, _ = extract_keywords_with_gemini(url)
            if not isinstance(result, str):
                return [kw[0].lower() for kw in result]
            return []

        with ThreadPoolExecutor(max_workers=3) as executor:
            future_to_url = {executor.submit(fetch_competitor_keywords, url): url for url in competitor_urls}
            for future in as_completed(future_to_url):
                try:
                    keywords = future.result()
                    competitor_keywords.update(keywords)
                except Exception as e:
                    print(f"Error processing competitor URL {future_to_url[future]}: {str(e)}")

        comparison = {kw[0]: {'frequency': sum(1 for k in target_keywords if k[0].lower() == kw[0].lower()),
                              'importance': kw[1],
                              'competitor_freq': competitor_keywords.get(kw[0].lower(), 0)}
                      for kw in target_keywords}
        return comparison

    def run_keyword_extractor(self):
        target_urls = [url.strip() for url in self.url_input.text().strip().split(',') if url.strip()]
        competitor_urls = [url.strip() for url in self.competitor_input.text().strip().split(',') if url.strip()]

        if not target_urls:
            QMessageBox.warning(self, "⚠️ Warning", "Please enter at least one target website URL.")
            return

        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.extract_button.setEnabled(False)
        self.report_area.clear()

        all_keywords = Counter()
        total_unique_words = 0
        report_text = "📈 Keyword Analysis Report\n" + "=" * 50 + "\n"
        processed_urls = 0

        def process_url(url):
            result, full_text, unique_words = extract_keywords_with_gemini(url)
            time.sleep(0.5)
            return url, result, full_text, unique_words

        try:
            with ThreadPoolExecutor(max_workers=5) as executor:
                future_to_url = {executor.submit(process_url, url): url for url in target_urls}
                for future in as_completed(future_to_url):
                    url = future_to_url[future]
                    try:
                        url, result, full_text, unique_words = future.result()
                        if isinstance(result, str):
                            QMessageBox.critical(self, "❌ Error", f"Error processing {url}: {result}")
                            continue

                        if not result:
                            report_text += f"\n🔹 No keywords extracted for {url}\n"
                            processed_urls += 1
                            total_unique_words += unique_words
                            progress = int((processed_urls / len(target_urls)) * 100)
                            self.progress_bar.setValue(progress)
                            self.progress_label.setText(f"Processing: {processed_urls}/{len(target_urls)} URLs")
                            continue

                        keyword_counts = Counter()
                        for word, score in result:
                            word_lower = word.lower()
                            pattern = r'\b' + re.escape(word_lower) + r'\b'
                            frequency = len(re.findall(pattern, full_text))
                            keyword_counts[word_lower] = frequency

                        all_keywords.update(keyword_counts)

                        report_text += f"\n🔹 Keywords for {url}:\n"
                        for word, score in result:
                            freq = keyword_counts[word.lower()]
                            report_text += f"{word}: Importance={score:.4f}, Frequency={freq}\n"

                        processed_urls += 1
                        total_unique_words += unique_words
                        progress = int((processed_urls / len(target_urls)) * 100)
                        self.progress_bar.setValue(progress)
                        self.progress_label.setText(f"Processing: {processed_urls}/{len(target_urls)} URLs")

                    except Exception as e:
                        print(f"Error processing URL {url}: {str(e)}")

            report_text += f"\n🔢 Total Number of Unique Keywords Extracted: {len(all_keywords)}\n"

            # مقارنة مع المنافسين إذا تم إدخال روابط
            comparison = {}
            if competitor_urls:
                comparison = self.compare_with_competitors(result, competitor_urls)
                report_text += "\n🔍 Comparison with Competitors:\n"
                report_text += "Keyword".ljust(20) + "Target Freq".ljust(15) + "Competitor Freq".ljust(15) + "Importance\n"
                report_text += "=" * 65 + "\n"
                for word, data in comparison.items():
                    report_text += f"{word[:18]:<20}{data['frequency']:<15}{data['competitor_freq']:<15}{data['importance']:.4f}\n"
            else:
                report_text += "\n🔍 No competitor URLs provided for comparison.\n"

            self.keyword_count_label.setText(
                f"Total Unique Words in Site: {total_unique_words} | Total Unique Keywords: {len(all_keywords)} ")

            display_keywords = list(all_keywords.items())[:100]
            self.keyword_table.setRowCount(len(display_keywords))
            if display_keywords:
                for row, (word, freq) in enumerate(display_keywords):
                    importance = next((kw[1] for kw in result if kw[0].lower() == word), 0)
                    competitor_freq = comparison[word]['competitor_freq'] if competitor_urls and word in comparison else 0
                    self.keyword_table.setItem(row, 0, QTableWidgetItem(word))
                    self.keyword_table.setItem(row, 1, QTableWidgetItem(str(freq)))
                    self.keyword_table.setItem(row, 2, QTableWidgetItem(str(importance)))
                    self.keyword_table.setItem(row, 3, QTableWidgetItem(str(competitor_freq)))
            else:
                QMessageBox.warning(self, "⚠️ Warning", "No keywords were extracted from the provided URLs.")

            self.report_area.setText(report_text)
            self.save_button.setEnabled(bool(all_keywords))
            self.send_to_reports_button.setEnabled(bool(all_keywords))
            self.progress_bar.setVisible(False)
            self.extract_button.setEnabled(True)
            self.keywords = all_keywords

            if self.reports_page and all_keywords:
                self.reports_page.add_report("Keyword Analysis", report_text)

        except Exception as e:
            QMessageBox.critical(self, "❌ Fatal Error", f"An unexpected error occurred: {str(e)}")
            self.progress_bar.setVisible(False)
            self.extract_button.setEnabled(True)

    def save_keywords(self, format_type):
        if not hasattr(self, 'keywords') or not self.keywords:
            QMessageBox.warning(self, "⚠️ Warning", "No keyword data to save. Please extract keywords first.")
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
                    file.write(self.report_area.toPlainText())
            elif format_type == "pdf":
                from reportlab.pdfgen import canvas
                from reportlab.lib.pagesizes import letter
                c = canvas.Canvas(file_path, pagesize=letter)
                c.setFont("Helvetica", 12)
                y = 750
                for line in self.report_area.toPlainText().split('\n'):
                    if line.strip():
                        c.drawString(50, y, line)
                        y -= 15
                        if y < 50:
                            c.showPage()
                            y = 750
                c.save()
            elif format_type == "json":
                data = [{"keyword": word, "frequency": count} for word, count in self.keywords.items()]
                with open(file_path, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=4)
            elif format_type == "csv":
                data = [{"keyword": word, "frequency": count} for word, count in self.keywords.items()]
                with open(file_path, "w", newline='', encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=["keyword", "frequency"])
                    writer.writeheader()
                    writer.writerows(data)
            elif format_type == "xlsx":
                if pd is None:
                    raise ImportError("pandas and openpyxl required. Install via 'pip install pandas openpyxl'.")
                data = [{"keyword": word, "frequency": count} for word, count in self.keywords.items()]
                df = pd.DataFrame(data)
                df.to_excel(file_path, index=False)

            QMessageBox.information(self, "✅ Success", f"Keywords saved successfully at:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "❌ Error", f"Error saving report as {format_type.upper()}: {str(e)}")

    def send_to_reports(self):
        if not hasattr(self, 'keywords') or not self.keywords:
            QMessageBox.warning(self, "⚠️ Warning", "No keyword data to send. Please extract keywords first.")
            return

        report_name, ok = QInputDialog.getText(self, "📄 Report Name", "Enter a name for this report:")
        if ok and report_name.strip():
            report_content = self.report_area.toPlainText()
            if self.reports_page:
                self.reports_page.add_report(report_name.strip(), report_content)
            QMessageBox.information(self, "✅ Success", "Report sent to Reports Page!")


if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    import sys

    # إنشاء تطبيق PyQt
    app = QApplication(sys.argv)

    # إنشاء نافذة Keyword Extractor (بدون ارتباط بصفحة التقارير أو إشارة الوضع الداكن لأغراض الاختبار)
    window = KeywordExtractor(reports_page=None, dark_mode_signal=None)
    window.show()

    # تشغيل التطبيق
    sys.exit(app.exec())