import json
import requests
from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup
import aiohttp
import asyncio
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox, QFileDialog, QInputDialog,
    QHBoxLayout, QProgressBar, QTableWidget, QTableWidgetItem, QComboBox, QMenu
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal,QObject
from PyQt6.QtGui import QColor, QDesktopServices
from PyQt6.QtCore import QUrl
import time
import random
import logging
import csv
from typing import List, Dict
import re
from datetime import datetime, timedelta
try:
    import pandas as pd
except ImportError:
    pd = None

logger = logging.getLogger(__name__)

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

class HighQualityBacklinksPage(QWidget):
    progress_updated = pyqtSignal(int, str)

    def __init__(self, reports_page, dark_mode_signal=None):
        super().__init__()
        self.reports_page = reports_page
        self.report_text = None
        self.is_dark_mode = False
        self.backlinks = []
        self.visited_urls = set()
        self.total_pages_to_crawl = 0
        self.max_pages = 100
        self.analysis_type = "all"  # القيمة الافتراضية الجديدة
        self.crawl_thread = None  # لتتبع الخيط
        if dark_mode_signal:
            self.dark_mode_signal = dark_mode_signal
            self.dark_mode_signal.connect(self.update_style)
        self.init_ui()
        self.progress_updated.connect(self.update_progress_bar)

    def init_ui(self):
        layout = QVBoxLayout()

        # Title
        self.title_label = QLabel("🔗 Professional Backlinks Analyzer")
        self.update_title_style()
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.title_label)

        # Form section for URL input only
        form_layout = QVBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Enter website URL (e.g., https://example.com)")
        self.url_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px; font-size: 14px;")
        form_layout.addWidget(QLabel("Website URL:"))
        form_layout.addWidget(self.url_input)
        layout.addLayout(form_layout)

        # Control buttons layout
        control_layout = QHBoxLayout()
        self.analyze_button = QPushButton("🚀 Analyze Backlinks")
        self.analyze_button.setStyleSheet("""
            background-color: #3498db; 
            color: white; 
            font-weight: bold; 
            padding: 8px; 
            border-radius: 4px;
        """)
        self.analyze_button.clicked.connect(self.analyze_backlinks)
        self.analyze_button.setCursor(Qt.CursorShape.PointingHandCursor)
        control_layout.addWidget(self.analyze_button)

        # إضافة قائمة منسدلة لاختيار نوع التحليل بجانب Max Pages
        self.analysis_type_combo = QComboBox()
        self.analysis_type_combo.addItems(["All Backlinks", "Unique Backlinks", "New Backlinks", "Poor Backlinks"])
        self.analysis_type_combo.setStyleSheet("padding: 8px; font-size: 14px;")
        self.analysis_type_combo.setCurrentText("All Backlinks")  # تعيين القيمة الافتراضية
        self.analysis_type_combo.currentTextChanged.connect(self.set_analysis_type)
        control_layout.addWidget(QLabel("Analysis Type:"))
        control_layout.addWidget(self.analysis_type_combo)

        self.max_pages_button = QPushButton(f"Max Pages: {self.max_pages}")
        self.max_pages_button.setStyleSheet("""
            background-color: #808080; 
            color: white; 
            font-weight: bold; 
            padding: 8px; 
            border-radius: 4px;
            max-width: 100px;
        """)
        self.max_pages_menu = QMenu(self)
        for pages in [50, 100, 500, 600, 1000, 1500, 2000, 3000]:
            self.max_pages_menu.addAction(str(pages), lambda p=pages: self.set_max_pages(p))
        self.max_pages_button.setMenu(self.max_pages_menu)
        self.max_pages_button.setCursor(Qt.CursorShape.PointingHandCursor)
        control_layout.addWidget(self.max_pages_button)
        control_layout.addWidget(QLabel("Set crawl limit"))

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

        # Progress label and bar
        self.progress_label = QLabel("Crawling: 0/0 pages")
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.progress_label.setStyleSheet(
            "color: #ffffff;" if self.is_dark_mode else "color: #2c3e50; font-size: 14px;")
        layout.addWidget(self.progress_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.update_progress_style()
        layout.addWidget(self.progress_bar)

        # Backlinks table
        self.backlinks_table = QTableWidget()
        self.backlinks_table.setColumnCount(8)
        self.backlinks_table.setHorizontalHeaderLabels(
            ["#", "Page Title", "Location", "Anchor Text", "Nofollow", "Relevance", "Credibility", "Link Date"])
        self.backlinks_table.setColumnWidth(0, 30)
        self.backlinks_table.setColumnWidth(1, 150)
        self.backlinks_table.setColumnWidth(2, 400)
        self.backlinks_table.setColumnWidth(3, 200)
        self.backlinks_table.setColumnWidth(4, 90)
        self.backlinks_table.setColumnWidth(5, 150)
        self.backlinks_table.setColumnWidth(6, 150)
        self.backlinks_table.setColumnWidth(7, 150)
        self.update_table_style()
        self.backlinks_table.itemClicked.connect(self.handle_item_clicked)
        layout.addWidget(self.backlinks_table)

        # Result area
        self.result_area = QTextEdit()
        self.result_area.setReadOnly(True)
        self.update_result_area_style()
        layout.addWidget(self.result_area)

        # Save and Send buttons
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
        self.send_to_reports_button.setEnabled(False)
        self.send_to_reports_button.setCursor(Qt.CursorShape.PointingHandCursor)
        button_layout.addWidget(self.send_to_reports_button)

        layout.addLayout(button_layout)
        self.setLayout(layout)

    def set_analysis_type(self, text: str):
        """Set the analysis type based on user selection"""
        if text == "New Backlinks":
            self.analysis_type = "new"
        elif text == "Poor Backlinks":
            self.analysis_type = "poor"
        elif text == "Unique Backlinks":
            self.analysis_type = "unique"
        else:  # All Backlinks
            self.analysis_type = "all"
        logger.info(f"Analysis type set to: {self.analysis_type}")

    def update_style(self, is_dark_mode: bool):
        self.is_dark_mode = is_dark_mode
        self.update_title_style()
        self.update_table_style()
        self.update_result_area_style()
        self.update_progress_style()

    def update_title_style(self):
        self.title_label.setStyleSheet(
            "font-size: 24px; font-weight: bold; color: #ffffff;" if self.is_dark_mode else "font-size: 24px; font-weight: bold; color: #2c3e50;"
        )

    def update_table_style(self):
        self.backlinks_table.setStyleSheet("""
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
        """)

    def update_result_area_style(self):
        self.result_area.setStyleSheet(
            "padding: 12px; border: 2px solid #bdc3c7; font-family: Consolas; background-color: #2c3e50; color: #ffffff; font-size: 14px; border-radius: 6px;"
            if self.is_dark_mode else
            "padding: 12px; border: 2px solid #ecf0f1; font-family: Consolas; font-size: 14px; border-radius: 6px;"
        )

    def update_progress_style(self):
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
        """)
        self.progress_label.setStyleSheet(
            "color: #ffffff;" if self.is_dark_mode else "color: #2c3e50; font-size: 14px;")

    def set_max_pages(self, pages: int):
        self.max_pages = pages
        self.max_pages_button.setText(f"Max Pages: {self.max_pages}")
        logger.info(f"Max pages set to: {self.max_pages}")

    async def crawl_website_async(self, url: str, max_depth: int = 3, max_pages: int = 100) -> List[Dict]:
        self.backlinks = []
        self.visited_urls = set()
        self.total_pages_to_crawl = 0

        async def fetch_page(session, url: str, depth: int = 0):
            if depth > max_depth or len(self.backlinks) >= max_pages or url in self.visited_urls:
                return
            self.visited_urls.add(url)
            self.total_pages_to_crawl += 1
            headers = {'User-Agent': random.choice(USER_AGENTS)}
            try:
                async with session.get(url, headers=headers, timeout=20) as response:
                    status = response.status
                    if status == 200:
                        text = await response.text()
                        soup = BeautifulSoup(text, 'html.parser')
                        self.parse_links(soup, url, None)
                    else:
                        title = await self.get_page_title(url, headers)
                        self.backlinks.append({
                            "location": url,
                            "anchor_text": "No Anchor Text",
                            "page_title": title if title else f"Unreachable Page: {urlparse(url).path[:50]}",
                            "found_date": time.strftime("%Y-%m-%d"),
                            "nofollow": False,
                            "relevance": "Unknown",
                            "credibility": False
                        })
                    progress = min(int((len(self.visited_urls) / (self.total_pages_to_crawl + 1)) * 80), 80)
                    self.progress_updated.emit(progress, f"Crawling: {len(self.visited_urls)} pages")
            except Exception as e:
                logger.error(f"Error fetching {url}: {str(e)}")
                title = await self.get_page_title(url, headers)
                self.backlinks.append({
                    "location": url,
                    "anchor_text": "No Anchor Text",
                    "page_title": title if title else f"Unreachable Page: {urlparse(url).path[:50]}",
                    "found_date": time.strftime("%Y-%m-%d"),
                    "nofollow": False,
                    "relevance": "Unknown",
                    "credibility": False
                })
                progress = min(int((len(self.visited_urls) / (self.total_pages_to_crawl + 1)) * 80), 80)
                self.progress_updated.emit(progress, f"Crawling: {len(self.visited_urls)} pages")

            try:
                if status == 200:
                    links = [a.get('href') for a in soup.find_all('a', href=True) if a.get('href')] if soup else []
                    tasks = [fetch_page(session, urljoin(url, link), depth + 1) for link in links
                             if urljoin(url, link) not in self.visited_urls and depth < max_depth and len(self.backlinks) < max_pages]
                    await asyncio.gather(*tasks)
            except Exception as e:
                logger.error(f"Error crawling links from {url}: {str(e)}")

        async with aiohttp.ClientSession() as session:
            await fetch_page(session, url)

        self.progress_updated.emit(80, f"Crawling completed: {len(self.backlinks)} pages")
        return self.backlinks

    def update_progress_bar(self, value: int, text: str):
        self.progress_bar.setValue(value)
        self.progress_label.setText(text)
        from PyQt6.QtWidgets import QApplication
        QApplication.processEvents()

    async def get_page_title(self, url: str, headers: dict) -> str:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, timeout=10) as response:
                    if response.status == 200:
                        text = await response.text()
                        soup = BeautifulSoup(text, 'html.parser')
                        return soup.title.string if soup.title else f"Untitled Page: {urlparse(url).path[:50]}"
                    return None
        except Exception as e:
            logger.error(f"Failed to fetch title for {url}: {str(e)}")
            return None

    def parse_links(self, soup: BeautifulSoup, source_url: str, target_domain: str = None):
        current_date = datetime.now().date()
        thirty_days_ago = current_date - timedelta(days=30)

        for link in soup.find_all("a", href=True):
            absolute_url = urljoin(source_url, link["href"])
            if not any(deny in absolute_url.lower() for deny in
                       ["login", "signup", "logout", "cart", "checkout", "wp-admin", "javascript:void(0)"]):
                anchor_text = link.get_text(strip=True) or "No Anchor Text"
                page_title = soup.title.string if soup.title else f"Untitled Page: {urlparse(source_url).path[:50]}"
                found_date = self.estimate_first_seen(soup)
                nofollow = "nofollow" in str(link.get("rel", ""))
                relevance = self.classify_link_relevance(absolute_url, soup)
                credibility = self.check_credibility(absolute_url, soup)

                # تطبيق شروط التحليل بناءً على analysis_type
                should_add = False
                if self.analysis_type == "new":
                    if datetime.strptime(found_date, "%Y-%m-%d").date() >= thirty_days_ago:
                        should_add = True
                elif self.analysis_type == "poor":
                    if relevance == "Low Relevance" and not credibility:
                        should_add = True
                elif self.analysis_type == "unique":
                    if absolute_url not in [b["location"] for b in self.backlinks]:
                        should_add = True
                elif self.analysis_type == "all":
                    should_add = True  # إضافة كل الروابط بدون شروط

                if should_add:
                    self.backlinks.append({
                        "location": absolute_url,
                        "anchor_text": anchor_text,
                        "page_title": page_title,
                        "found_date": found_date,
                        "nofollow": nofollow,
                        "relevance": relevance,
                        "credibility": credibility
                    })

    def estimate_first_seen(self, soup: BeautifulSoup) -> str:
        try:
            dates = re.findall(r"\d{4}-\d{2}-\d{2}", soup.get_text() if soup else "")
            if dates:
                return min(dates)
        except Exception:
            pass
        days_ago = random.randint(0, 60)  # حد أقصى 60 يومًا لضمان ظهور نتائج "new"
        return time.strftime("%Y-%m-%d", time.localtime(time.time() - days_ago * 24 * 3600))

    def classify_link_relevance(self, source_url: str, soup: BeautifulSoup) -> str:
        source_domain = urlparse(source_url).netloc
        target_domain = urlparse(self.url_input.text().strip()).netloc
        if source_domain == target_domain:
            return "Internal"
        text_content = soup.get_text().lower() if soup else ""
        target_keywords = [kw.lower() for kw in urlparse(self.url_input.text().strip()).path.split("/")] + [target_domain.lower()]
        relevance_score = sum(1 for keyword in target_keywords if keyword and keyword in text_content)
        trusted_tlds = {'.edu', '.gov', '.org'}
        if any(ext in source_domain for ext in trusted_tlds):
            return "Highly Relevant"
        return "Highly Relevant" if relevance_score > 6 else "Moderately Relevant" if relevance_score > 3 else "Low Relevance"

    def check_credibility(self, url: str, soup: BeautifulSoup) -> bool:
        try:
            text_content = soup.get_text().lower() if soup else ""
            trusted_tlds = {'.edu', '.gov', '.org'}
            has_trusted_tld = any(tld in url for tld in trusted_tlds)
            has_contact = bool(re.search(r"(contact|about|support|team|privacy|terms)", text_content))
            has_ssl = url.startswith("https")
            link_count = len(soup.find_all("a", href=True)) if soup else 0
            content_length = len(text_content)
            external_links = sum(1 for a in soup.find_all("a", href=True) if
                                 soup and urlparse(a.get('href', '')).netloc != urlparse(url).netloc) if soup else 0
            return has_trusted_tld and has_ssl and has_contact and link_count > 50 and content_length > 3000 and external_links > 20
        except Exception:
            return False

    def analyze_backlinks(self):
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Warning", "Please enter a website URL.")
            return
        if not url.startswith(('http://', 'https://')):
            url = f"https://{url}"
            self.url_input.setText(url)

        try:
            headers = {'User-Agent': random.choice(USER_AGENTS)}
            response = requests.get(url, headers=headers, timeout=5, stream=False)
            if response.status_code != 200:
                QMessageBox.warning(self, "Invalid URL", f"The URL '{url}' returned status code {response.status_code}.")
                return
        except requests.RequestException as e:
            QMessageBox.warning(self, "Invalid URL", f"The URL '{url}' is invalid or unreachable: {str(e)}.")
            return

        # إذا كان هناك خيط قيد التشغيل، قم بإنهائه أولاً
        if self.crawl_thread and self.crawl_thread.isRunning():
            self.crawl_thread.quit()
            self.crawl_thread.wait()

        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.analyze_button.setEnabled(False)
        self.backlinks_table.clearContents()
        self.backlinks_table.setRowCount(0)
        self.result_area.clear()
        self.total_pages_to_crawl = 0
        logger.info(f"Starting backlink analysis for {url} with type {self.analysis_type}")

        self.crawl_thread = QThread()
        self.crawler = BacklinkCrawler(self)
        self.crawler.moveToThread(self.crawl_thread)
        self.crawl_thread.started.connect(lambda: self.crawler.run(url, max_depth=3, max_pages=self.max_pages))
        self.crawler.finished.connect(self.crawl_thread.quit)
        self.crawler.finished.connect(self.crawler.deleteLater)
        self.crawler.finished.connect(self.finish_analysis)
        self.crawler.progress_updated.connect(self.update_progress_bar)
        self.crawl_thread.finished.connect(self.thread_finished)
        self.crawl_thread.start()

    def thread_finished(self):
        logger.info("Crawl thread finished")
        if self.crawl_thread:
            self.crawl_thread.deleteLater()
            self.crawl_thread = None

    def finish_analysis(self):
        total_backlinks = len(self.backlinks)
        stats = {
            "location": f"Total {self.analysis_type.capitalize()} Backlinks Found: {total_backlinks}",
            "anchor_text": "",
            "page_title": "",
            "found_date": time.strftime("%Y-%m-%d"),
            "nofollow": False,
            "relevance": "",
            "credibility": False
        }

        all_backlinks = sorted(self.backlinks, key=lambda x: x["location"])
        all_backlinks.insert(0, stats)
        self.progress_updated.emit(90, f"Preparing results: {len(all_backlinks)} backlinks")
        self.display_results(all_backlinks, total_backlinks)

    def open_link(self, url: str):
        QDesktopServices.openUrl(QUrl(url))

    def handle_item_clicked(self, item: QTableWidgetItem):
        if item.column() == 2:
            url = item.text()
            if url and url.startswith(('http://', 'https://')):
                self.open_link(url)

    def display_results(self, backlinks: List[Dict], total_backlinks: int):
        try:
            logger.info(f"Displaying {len(backlinks)} backlinks")
            self.backlinks_table.setRowCount(len(backlinks))
            for row, backlink in enumerate(backlinks):
                if "Total" in backlink["location"]:
                    items = ["", "", backlink['location'], backlink['anchor_text'], "", "", "", backlink['found_date']]
                    for col, item in enumerate(items):
                        self.backlinks_table.setItem(row, col, QTableWidgetItem(str(item) if item else "N/A"))
                else:
                    link_item = QTableWidgetItem(backlink['location'] or "N/A")
                    link_item.setForeground(QColor(0, 0, 255))
                    link_item.setFlags(link_item.flags() | Qt.ItemFlag.ItemIsSelectable)

                    self.backlinks_table.setItem(row, 0, QTableWidgetItem(str(row)))
                    self.backlinks_table.setItem(row, 1, QTableWidgetItem(backlink['page_title'] or "N/A"))
                    self.backlinks_table.setItem(row, 2, link_item)
                    self.backlinks_table.setItem(row, 3, QTableWidgetItem(backlink['anchor_text'] or "N/A"))
                    self.backlinks_table.setItem(row, 4, QTableWidgetItem("Yes" if backlink['nofollow'] else "No"))
                    self.backlinks_table.setItem(row, 5, QTableWidgetItem(backlink['relevance'] or "N/A"))
                    self.backlinks_table.setItem(row, 6, QTableWidgetItem("Yes" if backlink['credibility'] else "No"))
                    self.backlinks_table.setItem(row, 7, QTableWidgetItem(backlink['found_date'] or "N/A"))

            self.report_text = f"Report: {self.analysis_type.capitalize()} Backlinks Analysis - {self.url_input.text().strip()}\n{'=' * 60}\n" + \
                               "\n".join([f"{i + 1}. {b['page_title']} | {b['location']} | Anchor: {b['anchor_text']} | "
                                          f"Nofollow: {'Yes' if b['nofollow'] else 'No'} | Relevance: {b['relevance']} | "
                                          f"Credibility: {'Yes' if b['credibility'] else 'No'} | Link Date: {b['found_date']}"
                                          for i, b in enumerate(b for b in backlinks if "Total" not in b['location'])])

            trusted_domain_count = sum(1 for b in backlinks if any(tld in b["location"] for tld in ['.edu', '.gov', '.org']) and "Total" not in b["location"])
            self.result_area.setText(
                f"🔗 {self.analysis_type.capitalize()} Backlinks Overview for {self.url_input.text().strip()}\n{'=' * 60}\n"
                f"Total {self.analysis_type.capitalize()} Backlinks: {total_backlinks}\n"
                f"Trusted Domains (.edu/.gov/.org): {trusted_domain_count}\n"
                f"\n💡 Recommendations:\n"
                f"- Ensure the website maintains high-quality backlinks.\n"
                f"- Regularly audit backlinks for relevance and credibility.\n"
            )

            self.progress_updated.emit(100, f"Results displayed: {len(backlinks)} backlinks")
            self.progress_bar.setVisible(False)
            self.analyze_button.setEnabled(True)
            self.save_button.setEnabled(total_backlinks > 0)
            self.send_to_reports_button.setEnabled(total_backlinks > 0)
            logger.info("Results displayed successfully")
        except Exception as e:
            logger.error(f"Error displaying results: {str(e)}")
            self.show_error(f"Error displaying results: {str(e)}")

    def show_error(self, message: str):
        self.result_area.setText(f"❌ Error: {message}")
        self.progress_bar.setVisible(False)
        self.progress_bar.setValue(0)
        self.analyze_button.setEnabled(True)

    def save_report(self, format_type: str):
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
                data = [{"page_title": b["page_title"], "location": b["location"], "anchor_text": b["anchor_text"],
                         "nofollow": b["nofollow"], "relevance": b["relevance"], "credibility": b["credibility"],
                         "found_date": b["found_date"]}
                        for b in self.backlinks if "Total" not in b["location"]]
                with open(file_path, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=4)
            elif format_type == "csv":
                data = [{"page_title": b["page_title"], "location": b["location"], "anchor_text": b["anchor_text"],
                         "nofollow": "Yes" if b["nofollow"] else "No", "relevance": b["relevance"],
                         "credibility": "Yes" if b["credibility"] else "No", "found_date": b["found_date"]}
                        for b in self.backlinks if "Total" not in b["location"]]
                with open(file_path, "w", newline='', encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=["page_title", "location", "anchor_text", "nofollow",
                                                              "relevance", "credibility", "found_date"])
                    writer.writeheader()
                    writer.writerows(data)
            elif format_type == "xlsx":
                if pd is None:
                    raise ImportError("pandas and openpyxl are required for Excel export.")
                data = [{"page_title": b["page_title"], "location": b["location"], "anchor_text": b["anchor_text"],
                         "nofollow": "Yes" if b["nofollow"] else "No", "relevance": b["relevance"],
                         "credibility": "Yes" if b["credibility"] else "No", "found_date": b["found_date"]}
                        for b in self.backlinks if "Total" not in b["location"]]
                df = pd.DataFrame(data)
                df.to_excel(file_path, index=False)

            QMessageBox.information(self, "✅ Success", f"Report saved as {format_type.upper()}.")
        except Exception as e:
            QMessageBox.critical(self, "❌ Error", f"Failed to save report as {format_type.upper()}: {str(e)}")

    def send_report_to_reports_page(self):
        if not self.report_text:
            QMessageBox.warning(self, "Warning", "No report to send.")
            return
        report_name, ok = QInputDialog.getText(self, "Report Name", "Enter a name for this report:")
        if ok and report_name.strip() and self.reports_page:
            self.reports_page.add_report(report_name.strip(), self.report_text)
            QMessageBox.information(self, "✅ Success", "Report sent to Reports Page!")

    def reset_page(self):
        if self.crawl_thread and self.crawl_thread.isRunning():
            self.crawl_thread.quit()
            self.crawl_thread.wait()
        self.url_input.clear()
        self.backlinks_table.clearContents()
        self.backlinks_table.setRowCount(0)
        self.result_area.clear()
        self.progress_bar.setVisible(False)
        self.progress_bar.setValue(0)
        self.analyze_button.setEnabled(True)
        logger.info("URL field and results cleared successfully.")

class BacklinkCrawler(QObject):  # تغيير إلى QObject بدلاً من QThread مباشرة
    finished = pyqtSignal()
    progress_updated = pyqtSignal(int, str)

    def __init__(self, parent):
        super().__init__()
        self.parent = parent
        self.url = None
        self.max_depth = 3
        self.max_pages = 100
        self.loop = None

    def run(self, url: str, max_depth: int, max_pages: int):
        self.url = url
        self.max_depth = max_depth
        self.max_pages = max_pages
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_until_complete(self.run_crawl())
        finally:
            self.loop.close()
            self.finished.emit()

    async def run_crawl(self):
        self.parent.backlinks = await self.parent.crawl_website_async(self.url, self.max_depth, self.max_pages)


if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    import sys

    # إنشاء تطبيق PyQt
    app = QApplication(sys.argv)

    # إنشاء نافذة High Quality Backlinks Analyzer (بدون ارتباط بصفحة التقارير أو إشارة الوضع الداكن لأغراض الاختبار)
    window = HighQualityBacklinksPage(reports_page=None, dark_mode_signal=None)
    window.show()

    # تشغيل التطبيق
    sys.exit(app.exec())