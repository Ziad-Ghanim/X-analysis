import json
import asyncio
import aiohttp
from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox, QFileDialog, QInputDialog,
    QHBoxLayout, QProgressBar, QTableWidget, QTableWidgetItem, QHeaderView, QMenu, QLabel as QtLabel,QApplication
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QColor, QDesktopServices
from PyQt6.QtCore import QUrl
import time
import random
import logging
import requests
import sys
import csv
from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import socket
import re
try:
    import pandas as pd
except ImportError:
    pd = None

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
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


class TopReferrersPage(QWidget):
    progress_updated = pyqtSignal(int, str)

    def __init__(self, reports_page, dark_mode_signal=None):
        super().__init__()
        self.reports_page = reports_page
        self.report_text = None
        self.is_dark_mode = False
        self.referrers = []
        self.total_domains = 0
        self.visited_urls = set()
        if dark_mode_signal:
            self.dark_mode_signal = dark_mode_signal
            self.dark_mode_signal.connect(self.update_style)
        self.init_ui()
        self.progress_updated.connect(self.update_progress_bar)

    def init_ui(self):
        layout = QVBoxLayout()
        self.title_label = QLabel("📊 Top Referrers Analyzer")
        self.update_title_style()
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.title_label)

        form_layout = QVBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Enter website URL (e.g., https://example.com)")
        self.url_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 4px; font-size: 14px;")
        form_layout.addWidget(QLabel("Website URL:"))
        form_layout.addWidget(self.url_input)
        layout.addLayout(form_layout)

        control_layout = QHBoxLayout()
        self.analyze_button = QPushButton("🚀 Analyze Top Referrers")
        self.analyze_button.setStyleSheet("""
            background-color: #3498db; 
            color: white; 
            font-weight: bold; 
            padding: 8px; 
            border-radius: 4px;
        """)
        self.analyze_button.clicked.connect(self.analyze_referrers)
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

        self.progress_label = QtLabel("Processing: 0 domains")
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.progress_label.setStyleSheet(
            "color: #ffffff;" if self.is_dark_mode else "color: #2c3e50; font-size: 14px;")
        layout.addWidget(self.progress_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.update_progress_style()
        layout.addWidget(self.progress_bar)

        self.referrers_table = QTableWidget()
        self.referrers_table.setColumnCount(6)
        self.referrers_table.setHorizontalHeaderLabels(
            ["#", "Domain", "Backlinks", "Dofollow", "DA (Domain Authority)", "Found Date"])
        self.referrers_table.setColumnWidth(0, 30)
        self.referrers_table.setColumnWidth(1, 500)
        self.referrers_table.setColumnWidth(2, 200)
        self.referrers_table.setColumnWidth(3, 200)
        self.referrers_table.setColumnWidth(4, 200)
        self.referrers_table.setColumnWidth(5, 200)
        self.update_table_style()
        self.referrers_table.itemClicked.connect(self.open_link)
        layout.addWidget(self.referrers_table)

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
        self.save_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_button.setMenu(self.save_menu)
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

    def update_style(self, is_dark_mode: bool) -> None:
        self.is_dark_mode = is_dark_mode
        self.update_title_style()
        self.update_table_style()
        self.update_result_area_style()
        self.update_progress_style()

    def update_title_style(self) -> None:
        self.title_label.setStyleSheet(
            "font-size: 24px; font-weight: bold; color: #ffffff;" if self.is_dark_mode else "font-size: 24px; font-weight: bold; color: #2c3e50;"
        )

    def update_table_style(self) -> None:
        self.referrers_table.setStyleSheet("""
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

    def update_result_area_style(self) -> None:
        self.result_area.setStyleSheet(
            "padding: 12px; border: 2px solid #bdc3c7; font-family: Consolas; background-color: #2c3e50; color: #ffffff; font-size: 14px; border-radius: 6px;"
            if self.is_dark_mode else
            "padding: 12px; border: 2px solid #ecf0f1; font-family: Consolas; font-size: 14px; border-radius: 6px;"
        )

    def update_progress_style(self) -> None:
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

    def update_progress_bar(self, value: int, text: str) -> None:
        """Update the progress bar and label."""
        self.progress_bar.setValue(value)
        self.progress_label.setText(text)
        QApplication.processEvents()

    async def fetch_page(self, session: aiohttp.ClientSession, url: str, depth: int, max_depth: int,
                         max_pages: int) -> tuple:
        """Fetch page content asynchronously."""
        if depth > max_depth or len(self.visited_urls) >= max_pages or url in self.visited_urls:
            return None, None

        self.visited_urls.add(url)
        headers = {'User-Agent': random.choice(USER_AGENTS)}
        try:
            async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as response:
                if response.status == 200:
                    text = await response.text()
                    soup = BeautifulSoup(text, 'html.parser')
                    return soup, url
                else:
                    logger.warning(f"Skipping {url} - Status code: {response.status}")
                    return None, None
        except (aiohttp.ClientError, asyncio.TimeoutError, socket.gaierror) as e:
            logger.error(f"Error fetching {url}: {str(e)}")
            return None, None

    def parse_referrers(self, soup: BeautifulSoup, source_url: str, target_domain: str) -> Dict[str, Dict]:
        """Parse referrers from a page."""
        referrer_dict = {}
        if soup:
            for link in soup.find_all("a", href=True):
                referrer_url = urljoin(source_url, link["href"])
                referrer_domain = urlparse(referrer_url).netloc
                if not referrer_domain or referrer_domain == target_domain or any(
                        deny in referrer_url.lower() for deny in
                        ["login", "signup", "logout", "cart", "checkout", "javascript:void(0)"]
                ):
                    continue
                if referrer_domain in referrer_dict:
                    referrer_dict[referrer_domain]['backlinks'] += 1
                    if "nofollow" not in str(link.get("rel", "")):
                        referrer_dict[referrer_domain]['dofollow'] += 1
                else:
                    referrer_dict[referrer_domain] = {
                        'domain': referrer_url,
                        'backlinks': 1,
                        'dofollow': 0 if "nofollow" in str(link.get("rel", "")) else 1,
                        'da': self.estimate_domain_authority(referrer_domain),
                        'found_date': time.strftime("%Y-%m-%d")
                    }
        return referrer_dict

    @lru_cache(maxsize=500)
    def estimate_domain_authority(self, domain: str) -> int:
        """Estimate domain authority based on multiple factors."""
        try:
            url = f"https://{domain}"  # استخدام HTTPS افتراضيًا لضمان الأمان
            headers = {'User-Agent': random.choice(USER_AGENTS)}

            # قياس وقت الاستجابة لتقدير سرعة الموقع
            start_time = time.time()
            response = requests.get(url, headers=headers, timeout=5)
            response_time = time.time() - start_time

            if response.status_code != 200:
                return 10  # قيمة افتراضية منخفضة للمواقع غير المستجيبة

            # تحليل محتوى الصفحة
            soup = BeautifulSoup(response.text, 'html.parser')

            # 1. عدد الروابط الخارجية والداخلية
            links = soup.find_all('a', href=True)
            external_links = len(
                [link for link in links if urlparse(link['href']).netloc and urlparse(link['href']).netloc != domain])
            internal_links = len(links) - external_links

            # 2. حجم المحتوى (عدد الكلمات)
            text_content = soup.get_text(separator=' ')
            word_count = len(re.findall(r'\b\w+\b', text_content))

            # 3. التحقق من SSL
            is_ssl = response.url.startswith('https://')

            # 4. تقدير DA بناءً على المعايير
            da_score = 0

            # عامل الروابط
            da_score += min(external_links // 2, 30)  # الحد الأقصى 30 للروابط الخارجية
            da_score += min(internal_links // 5, 20)  # الحد الأقصى 20 للروابط الداخلية

            # عامل المحتوى
            if word_count > 1000:
                da_score += 20
            elif word_count > 500:
                da_score += 15
            elif word_count > 200:
                da_score += 10

            # عامل سرعة الاستجابة
            if response_time < 1:
                da_score += 15
            elif response_time < 3:
                da_score += 10
            else:
                da_score += 5

            # عامل SSL
            if is_ssl:
                da_score += 10

            # ضمان أن DA بين 0 و100
            return min(max(da_score, 10), 100)

        except requests.RequestException:
            return 10  # قيمة منخفضة في حالة فشل الاتصال
        except Exception as e:
            logger.error(f"Error estimating DA for {domain}: {str(e)}")
            return 10  # قيمة افتراضية في حالة حدوث خطأ غير متوقع

    async def crawl_referrers(self, url: str, max_depth: int = 2, max_pages: int = 500) -> List[Dict]:
        """Crawl referrers asynchronously."""
        self.referrers = []
        self.visited_urls = set()
        self.total_domains = 0
        target_domain = urlparse(url).netloc
        referrer_dict = {}

        async def process_url(session: aiohttp.ClientSession, current_url: str, depth: int):
            soup, fetched_url = await self.fetch_page(session, current_url, depth, max_depth, max_pages)
            if soup and fetched_url:
                new_referrers = self.parse_referrers(soup, fetched_url, target_domain)
                for domain, info in new_referrers.items():
                    if domain in referrer_dict:
                        referrer_dict[domain]['backlinks'] += info['backlinks']
                        referrer_dict[domain]['dofollow'] += info['dofollow']
                    else:
                        referrer_dict[domain] = info

                self.total_domains += 1
                progress = min(int((self.total_domains / max_pages) * 100), 90)
                self.progress_updated.emit(progress, f"Processing: {self.total_domains} domains")

                links = [urljoin(fetched_url, a.get('href')) for a in soup.find_all('a', href=True) if a.get('href')]
                tasks = []
                for link in links:
                    if link not in self.visited_urls and depth < max_depth:
                        tasks.append(process_url(session, link, depth + 1))
                if tasks:
                    await asyncio.gather(*tasks, return_exceptions=True)

        async with aiohttp.ClientSession() as session:
            try:
                await process_url(session, url, 0)
            except Exception as e:
                logger.error(f"Top-level error in crawl_referrers: {str(e)}")

        self.referrers = list(referrer_dict.values())
        self.referrers.sort(key=lambda x: x['backlinks'], reverse=True)
        self.referrers = self.referrers[:250]
        self.progress_updated.emit(100, f"Completed: {len(self.referrers)} top referrers found")
        return self.referrers

    def analyze_referrers(self) -> None:
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Warning", "Please enter a website URL.")
            return
        if not url.startswith(('http://', 'https://')):
            url = f"https://{url}"
            self.url_input.setText(url)

        parsed_url = urlparse(url)
        if parsed_url.path not in ('', '/'):
            QMessageBox.warning(self, "Invalid URL",
                                "Please enter a main domain URL (e.g., https://www.example.com/) without additional paths.")
            return

        try:
            headers = {'User-Agent': random.choice(USER_AGENTS)}
            response = requests.get(url, headers=headers, timeout=5, stream=False)
            if response.status_code != 200:
                QMessageBox.warning(self, "Invalid URL",
                                    f"The URL '{url}' returned status code {response.status_code}.")
                return
        except requests.RequestException as e:
            QMessageBox.warning(self, "Invalid URL", f"The URL '{url}' is invalid or unreachable: {str(e)}.")
            return

        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.analyze_button.setEnabled(False)
        self.referrers_table.clearContents()
        self.referrers_table.setRowCount(0)
        self.result_area.clear()
        self.total_domains = 0
        logger.info(f"Starting Top Referrers analysis for {url}")

        self.crawl_thread = QThread()
        self.crawler = ReferrersCrawler(self)
        self.crawler.moveToThread(self.crawl_thread)
        self.crawl_thread.started.connect(lambda: asyncio.run(self.crawler.crawl(url, max_depth=2, max_pages=500)))
        self.crawler.finished.connect(self.crawl_thread.quit)
        self.crawler.finished.connect(self.crawl_thread.deleteLater)
        self.crawler.progress_updated.connect(self.update_progress_bar)
        self.crawl_thread.finished.connect(self.finish_analysis)
        self.crawl_thread.start()

    def finish_analysis(self) -> None:
        total_referrers = len(self.referrers)
        self.display_results(self.referrers, total_referrers)

    def display_results(self, referrers: List[Dict], total_referrers: int) -> None:
        try:
            logger.info(f"Displaying {len(referrers)} top referrers")
            self.referrers_table.setRowCount(len(referrers))
            for row, referrer in enumerate(referrers, 1):
                items = [
                    str(row),
                    referrer['domain'],
                    str(referrer['backlinks']),
                    str(referrer['dofollow']),
                    str(referrer['da']),
                    referrer['found_date']
                ]
                for col, item in enumerate(items):
                    table_item = QTableWidgetItem(str(item) if item else "N/A")
                    if col == 1:
                        table_item.setData(Qt.ItemDataRole.UserRole, referrer['domain'])
                        table_item.setForeground(QColor("blue"))
                    self.referrers_table.setItem(row - 1, col, table_item)

            self.report_text = "\n".join([
                f"Report: Top Referrers Analysis - {self.url_input.text().strip()}\n{'=' * 60}\n" +
                "\n".join([
                              f"{i}. {r['domain']} | Backlinks: {r['backlinks']} | Dofollow: {r['dofollow']} | DA: {r['da']} | Found: {r['found_date']}"
                              for i, r in enumerate(referrers, 1)])
            ])

            high_da_count = sum(1 for r in referrers if r['da'] >= 50)
            self.result_area.setText(
                f"📊 Top Referrers Overview for {self.url_input.text().strip()}\n{'=' * 60}\n"
                f"Total Referrers Found: {total_referrers}\n"
                f"High DA Referrers (DA >= 50): {high_da_count}\n"
                f"\n💡 Recommendations:\n"
                f"- Focus on building more backlinks from high-DA domains.\n"
                f"- Monitor referrers regularly to ensure quality and relevance.\n"
            )

            self.progress_bar.setVisible(False)
            self.analyze_button.setEnabled(True)
            self.save_button.setEnabled(total_referrers > 0)
            self.send_to_reports_button.setEnabled(total_referrers > 0)
            logger.info("Results displayed successfully")
        except Exception as e:
            logger.error(f"Error displaying results: {str(e)}")
            self.show_error(f"Error displaying results: {str(e)}")

    def show_error(self, message: str) -> None:
        self.result_area.setText(f"❌ Error: {message}")
        self.progress_bar.setVisible(False)
        self.progress_bar.setValue(0)
        self.analyze_button.setEnabled(True)
        logger.error(f"Error shown: {message}")

    def save_report(self, format_type: str) -> None:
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
                data = [{"domain": r["domain"], "backlinks": r["backlinks"], "dofollow": r["dofollow"],
                         "da": r["da"], "found_date": r["found_date"]}
                        for r in self.referrers]
                with open(file_path, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=4)
            elif format_type == "csv":
                data = [{"domain": r["domain"], "backlinks": r["backlinks"], "dofollow": r["dofollow"],
                         "da": r["da"], "found_date": r["found_date"]}
                        for r in self.referrers]
                with open(file_path, "w", newline='', encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=["domain", "backlinks", "dofollow", "da", "found_date"])
                    writer.writeheader()
                    writer.writerows(data)
            elif format_type == "xlsx":
                if pd is None:
                    raise ImportError("pandas and openpyxl are required for Excel export.")
                data = [{"domain": r["domain"], "backlinks": r["backlinks"], "dofollow": r["dofollow"],
                         "da": r["da"], "found_date": r["found_date"]}
                        for r in self.referrers]
                df = pd.DataFrame(data)
                df.to_excel(file_path, index=False)

            QMessageBox.information(self, "✅ Success", f"Report saved as {format_type.upper()}.")
        except Exception as e:
            QMessageBox.critical(self, "❌ Error", f"Failed to save report as {format_type.upper()}: {str(e)}")

    def send_report_to_reports_page(self) -> None:
        if not self.report_text:
            QMessageBox.warning(self, "Warning", "No report to send.")
            return
        report_name, ok = QInputDialog.getText(self, "Report Name", "Enter a name for this report:")
        if ok and report_name.strip() and self.reports_page:
            self.reports_page.add_report(report_name.strip(), self.report_text)
            QMessageBox.information(self, "✅ Success", "Report sent to Reports Page!")

    def reset_page(self) -> None:
        self.url_input.clear()
        self.referrers_table.clearContents()
        self.referrers_table.setRowCount(0)
        self.result_area.clear()
        logger.info("URL field and results cleared successfully.")

    def open_link(self, item):
        if item.column() == 1:
            url = item.data(Qt.ItemDataRole.UserRole)
            if url and url.startswith(('http://', 'https://')):
                QDesktopServices.openUrl(QUrl(url))
            else:
                QMessageBox.warning(self, "Warning", "Invalid URL or not clickable.")


class ReferrersCrawler(QThread):
    finished = pyqtSignal()
    progress_updated = pyqtSignal(int, str)

    def __init__(self, parent):
        super().__init__()
        self.parent = parent
        self.url = None
        self.max_depth = 2
        self.max_pages = 500

    async def crawl(self, url: str, max_depth: int, max_pages: int) -> None:
        self.url = url
        self.max_depth = max_depth
        self.max_pages = max_pages
        await self.parent.crawl_referrers(url, max_depth, max_pages)
        self.finished.emit()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TopReferrersPage(None)
    window.show()
    sys.exit(app.exec())