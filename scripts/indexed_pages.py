import json
import requests
from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup
import aiohttp
import asyncio
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox, QFileDialog, QInputDialog,
    QHBoxLayout, QProgressBar, QTableWidget, QTableWidgetItem, QHeaderView, QMenu, QLabel as QtLabel
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
import time
import random
import logging
import sys
import csv
from typing import List, Dict
from datetime import datetime, timedelta
import re
from aiohttp import ClientSession, ClientTimeout

try:
    import pandas as pd
except ImportError:
    pd = None

try:
    from newspaper import Article
except ImportError:
    print("Installing newspaper3k... Please wait.")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "newspaper3k"])
    from newspaper import Article

logger = logging.getLogger(__name__)

# Configure logging to show more details
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
]

class IndexedPages(QWidget):
    progress_updated = pyqtSignal(int, str)

    def __init__(self, reports_page, dark_mode_signal=None):
        super().__init__()
        self.reports_page = reports_page
        self.report_text = None
        self.is_dark_mode = False
        self.indexed_pages = []
        self.visited_urls = set()
        self.total_pages_to_crawl = 0
        if dark_mode_signal:
            self.dark_mode_signal = dark_mode_signal
            self.dark_mode_signal.connect(self.update_style)
        self.init_ui()
        self.progress_updated.connect(self.update_progress_bar)

    def init_ui(self):
        layout = QVBoxLayout()

        self.title_label = QLabel("📑 Indexed Pages Analyzer")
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
        self.analyze_button = QPushButton("🚀 Analyze Indexed Pages")
        self.analyze_button.setStyleSheet("""
            background-color: #3498db; 
            color: white; 
            font-weight: bold; 
            padding: 8px; 
            border-radius: 4px;
        """)
        self.analyze_button.clicked.connect(self.analyze_pages)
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

        self.progress_label = QtLabel("Crawling: 0/0 pages")
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.progress_label.setStyleSheet("color: #ffffff;" if self.is_dark_mode else "color: #2c3e50; font-size: 14px;")
        layout.addWidget(self.progress_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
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
        layout.addWidget(self.progress_bar)

        self.pages_table = QTableWidget()
        self.pages_table.setColumnCount(7)
        self.pages_table.setHorizontalHeaderLabels(
            ["#", "Page Title", "URL", "Status", "Last Crawled", "Indexed by Google", "Indexed by Bing"])
        self.pages_table.setColumnWidth(0, 30)
        self.pages_table.setColumnWidth(1, 300)
        self.pages_table.setColumnWidth(2, 500)
        self.pages_table.setColumnWidth(3, 100)
        self.pages_table.setColumnWidth(4, 100)
        self.pages_table.setColumnWidth(5, 140)
        self.pages_table.setColumnWidth(6, 140)
        self.update_table_style()
        layout.addWidget(self.pages_table)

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
        self.pages_table.setStyleSheet("""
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
        self.progress_label.setStyleSheet("color: #ffffff;" if self.is_dark_mode else "color: #2c3e50; font-size: 14px;")

    async def crawl_website_async(self, url: str, max_depth: int = 3, max_pages: int = 1000, max_concurrent: int = 10, timeout: int = 600) -> List[Dict]:
        """Crawl website asynchronously with improved logic"""
        logger.debug(f"Starting crawl for {url} with max_depth={max_depth}, max_pages={max_pages}")
        self.indexed_pages = []
        self.visited_urls = set()
        self.total_pages_to_crawl = 0
        target_domain = urlparse(url).netloc

        # Fetch robots.txt and sitemap
        robots_data = await self.fetch_robots_txt(f"https://{target_domain}/robots.txt")
        disallowed_paths = robots_data["disallowed_paths"]
        crawl_delay = robots_data["crawl_delay"]
        sitemap_urls = await self.fetch_sitemap_urls(f"https://{target_domain}/sitemap.xml")
        logger.debug(f"Found {len(sitemap_urls)} URLs in sitemap")
        self.visited_urls.update(sitemap_urls)

        # Initialize semaphore for concurrency control
        semaphore = asyncio.Semaphore(max_concurrent)

        # List to store tasks
        tasks = []
        to_crawl = [(url, 0)]  # (url, depth)
        for sitemap_url in sitemap_urls:
            to_crawl.append((sitemap_url, 0))

        async def fetch_page(session: ClientSession, url: str, depth: int):
            """Fetch a single page with retry logic"""
            if depth > max_depth or len(self.indexed_pages) >= max_pages or url in self.visited_urls:
                logger.debug(f"Skipping {url}: depth={depth}, indexed_pages={len(self.indexed_pages)}, visited={url in self.visited_urls}")
                return []

            parsed_url = urlparse(url)
            if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
                logger.warning(f"Invalid URL skipped: {url}")
                return []

            path = parsed_url.path
            if any(re.search(re.escape(disallowed_path), path) for disallowed_path in disallowed_paths):
                logger.info(f"URL {url} is disallowed by robots.txt")
                return []

            self.visited_urls.add(url)
            self.total_pages_to_crawl += 1
            logger.debug(f"Crawling {url}, total pages to crawl: {self.total_pages_to_crawl}")

            headers = {'User-Agent': random.choice(USER_AGENTS)}
            retries = 3
            new_links = []
            for attempt in range(retries):
                try:
                    async with semaphore:
                        async with session.get(url, headers=headers, timeout=ClientTimeout(total=30)) as response:
                            if response.status == 429:
                                logger.warning(f"Rate limited at {url}, retrying after delay...")
                                await asyncio.sleep(2 ** attempt)
                                continue
                            status = response.status
                            content_type = response.headers.get('Content-Type', '').lower()
                            if status != 200:
                                logger.warning(f"Non-200 status for {url}: {status}")
                                if url in sitemap_urls:
                                    await self.parse_page(None, url, 0)
                                break
                            text = await response.text()
                            soup = BeautifulSoup(text, 'html.parser')
                            await self.parse_page(soup, url, status)
                            self.progress_updated.emit(len(self.indexed_pages),
                                                       f"Crawling: {len(self.indexed_pages)}/{self.total_pages_to_crawl} pages")
                            # Extract links
                            links = [a.get('href') for a in soup.find_all('a', href=True) if a.get('href')]
                            for link in links:
                                full_url = urljoin(url, link)
                                parsed_link = urlparse(full_url)
                                if parsed_link.netloc == target_domain and full_url not in self.visited_urls:
                                    new_links.append((full_url, depth + 1))
                            break
                except (aiohttp.ClientConnectionError, aiohttp.ClientTimeout) as e:
                    logger.warning(f"Connection/Timeout error at {url}, attempt {attempt + 1}/{retries}: {str(e)}")
                    if attempt == retries - 1:
                        logger.error(f"Failed to fetch {url} after {retries} attempts")
                        if url in sitemap_urls:
                            await self.parse_page(None, url, 0)
                        break
                    await asyncio.sleep(2 ** attempt)
                except Exception as e:
                    logger.error(f"Unexpected error fetching {url}: {str(e)}")
                    break

            await asyncio.sleep(crawl_delay)
            return new_links

        # Create session with connection pooling
        async with ClientSession(connector=aiohttp.TCPConnector(limit=max_concurrent)) as session:
            while to_crawl:
                current_batch = to_crawl[:max_concurrent]
                to_crawl = to_crawl[max_concurrent:]
                batch_tasks = [fetch_page(session, url, depth) for url, depth in current_batch]
                results = await asyncio.gather(*batch_tasks, return_exceptions=True)
                for result in results:
                    if isinstance(result, list):
                        to_crawl.extend(result)
                    elif isinstance(result, Exception):
                        logger.error(f"Task failed: {str(result)}")

                if len(self.indexed_pages) >= max_pages or not to_crawl:
                    break

        self.progress_updated.emit(100, f"Crawling: {len(self.indexed_pages)}/{self.total_pages_to_crawl} pages")
        logger.debug(f"Crawl completed, indexed pages: {len(self.indexed_pages)}")
        return self.indexed_pages

    async def fetch_robots_txt(self, robots_url: str) -> Dict:
        """Fetch and parse robots.txt"""
        disallowed_paths = set()
        crawl_delay = 0.1
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(robots_url, headers={'User-Agent': random.choice(USER_AGENTS)}, timeout=10) as response:
                    if response.status == 200:
                        robots_text = await response.text()
                        for line in robots_text.splitlines():
                            line = line.strip()
                            if line.startswith("Disallow:"):
                                path = line.split("Disallow:")[1].strip()
                                if path:
                                    disallowed_paths.add(path)
                            elif line.startswith("Crawl-delay:"):
                                try:
                                    crawl_delay = float(line.split("Crawl-delay:")[1].strip())
                                except ValueError:
                                    logger.warning(f"Invalid Crawl-delay in robots.txt: {line}")
        except Exception as e:
            logger.warning(f"Failed to fetch robots.txt for {robots_url}: {str(e)}")
        return {"disallowed_paths": disallowed_paths, "crawl_delay": crawl_delay}

    async def fetch_sitemap_urls(self, sitemap_url: str) -> set:
        """Fetch URLs from sitemap.xml"""
        sitemap_urls = set()
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(sitemap_url, headers={'User-Agent': random.choice(USER_AGENTS)}, timeout=10) as response:
                    if response.status == 200:
                        text = await response.text()
                        soup = BeautifulSoup(text, 'xml')
                        urls = soup.find_all('loc')
                        sitemap_urls.update(url.text.strip() for url in urls)
                        logger.info(f"Found {len(sitemap_urls)} URLs in sitemap: {sitemap_url}")
                    else:
                        logger.warning(f"Sitemap not found at {sitemap_url} (Status: {response.status})")
        except Exception as e:
            logger.error(f"Error fetching sitemap {sitemap_url}: {str(e)}")
        return sitemap_urls

    def update_progress_bar(self, value: int, text: str) -> None:
        self.progress_bar.setValue(value)
        self.progress_label.setText(text)
        from PyQt6.QtWidgets import QApplication
        QApplication.processEvents()

    async def get_enhanced_page_title(self, url: str, headers: dict) -> str:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, timeout=10) as response:
                    if response.status == 200:
                        text = await response.text()
                        soup = BeautifulSoup(text, 'html.parser')
                        title = soup.title.string if soup.title and soup.title.string else None
                        if title:
                            return title.strip() if title.strip() else self.extract_title_from_content(text, url)
                        headings = soup.find(['h1', 'h2'])
                        if headings and headings.get_text().strip():
                            return headings.get_text().strip()[:100]
                        meta_title = soup.find('meta', {'name': 'title'})
                        if meta_title and meta_title.get('content'):
                            return meta_title['content'].strip()[:100]
                        return self.extract_title_from_content(text, url)
                    return None
        except Exception as e:
            logger.error(f"Primary error fetching title for {url}: {str(e)}")
            try:
                response = requests.get(url, headers=headers, timeout=10)
                if response.status_code == 200:
                    text = response.text
                    soup = BeautifulSoup(text, 'html.parser')
                    title = soup.title.string if soup.title and soup.title.string else None
                    if title:
                        return title.strip() if title.strip() else self.extract_title_from_content(text, url)
                    headings = soup.find(['h1', 'h2'])
                    if headings and headings.get_text().strip():
                        return headings.get_text().strip()[:100]
                    meta_title = soup.find('meta', {'name': 'title'})
                    if meta_title and meta_title.get('content'):
                        return meta_title['content'].strip()[:100]
                    return self.extract_title_from_content(text, url)
                return None
            except Exception as e2:
                logger.error(f"Secondary error fetching title for {url}: {str(e2)}")
                return self.extract_title_from_content("", url)

    def extract_title_from_content(self, text: str, url: str) -> str:
        try:
            article = Article(url)
            article.set_html(text)
            article.parse()
            title = article.title
            if title and title.strip():
                return title.strip()[:100]
        except Exception as e:
            logger.error(f"Error extracting title with newspaper3k for {url}: {str(e)}")
        return f"Untitled Page: {urlparse(url).path[:50]}"

    async def parse_page(self, soup: BeautifulSoup, url: str, status: int) -> None:
        page_title = await self.get_enhanced_page_title(url, {'User-Agent': random.choice(USER_AGENTS)})
        indexed_by_google = await self.check_google_indexing(url)
        indexed_by_bing = await self.check_bing_indexing(url)

        # Always add the page if it's from the sitemap or successfully fetched
        if soup is not None or url in self.visited_urls:
            self.indexed_pages.append({
                "url": url,
                "title": page_title if page_title else "Unknown Title",
                "status": f"HTTP {status}" if status != 0 else "From Sitemap",
                "last_crawled": time.strftime("%Y-%m-%d"),
                "indexed_by_google": "Yes" if indexed_by_google else "No",
                "indexed_by_bing": "Yes" if indexed_by_bing else "No"
            })
            logger.debug(f"Added page: {url} - Title: {page_title}, Google: {indexed_by_google}, Bing: {indexed_by_bing}")
            self.progress_updated.emit(len(self.indexed_pages),
                                       f"Crawling: {len(self.indexed_pages)}/{self.total_pages_to_crawl} pages")

    async def check_google_indexing(self, url: str) -> bool:
        try:
            search_url = f"https://www.google.com/search?q=site:{url}"
            headers = {'User-Agent': random.choice(USER_AGENTS)}
            async with aiohttp.ClientSession() as session:
                async with session.get(search_url, headers=headers, timeout=10) as response:
                    if response.status == 200:
                        text = await response.text()
                        if "did not match any documents" not in text:
                            logger.info(f"Google indexed: {url}")
                            return True
                    else:
                        logger.warning(f"Google search failed for {url} - Status: {response.status}")
        except Exception as e:
            logger.error(f"Error checking Google indexing for {url}: {str(e)}")
        return False

    async def check_bing_indexing(self, url: str) -> bool:
        try:
            search_url = f"https://www.bing.com/search?q=site:{url}"
            headers = {'User-Agent': random.choice(USER_AGENTS)}
            async with aiohttp.ClientSession() as session:
                async with session.get(search_url, headers=headers, timeout=10) as response:
                    if response.status == 200:
                        text = await response.text()
                        if "No results found for" not in text:
                            logger.info(f"Bing indexed: {url}")
                            return True
                    else:
                        logger.warning(f"Bing search failed for {url} - Status: {response.status}")
        except Exception as e:
            logger.error(f"Error checking Bing indexing for {url}: {str(e)}")
        return False

    def filter_new_indexed_pages(self, pages: List[Dict]) -> List[Dict]:
        new_pages = []
        current_date = datetime.now()
        for page in pages:
            crawl_date = datetime.strptime(page["last_crawled"], "%Y-%m-%d")
            if (current_date - crawl_date).days <= 7:
                new_pages.append(page)
        return new_pages

    def analyze_pages(self) -> None:
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Warning", "Please enter a website URL.")
            return
        if not url.startswith(('http://', 'https://')):
            url = f"https://{url}"
            self.url_input.setText(url)

        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.analyze_button.setEnabled(False)
        self.pages_table.clearContents()
        self.pages_table.setRowCount(0)
        self.result_area.clear()
        self.total_pages_to_crawl = 0
        logger.info(f"Starting indexed pages analysis for {url}")

        self.crawl_thread = QThread()
        self.crawler = PageCrawler(self)
        self.crawler.moveToThread(self.crawl_thread)
        self.crawl_thread.started.connect(lambda: self.crawler.crawl(url, max_depth=3, max_pages=1000))
        self.crawler.finished.connect(self.crawl_thread.quit)
        self.crawler.finished.connect(self.crawl_thread.deleteLater)
        self.crawler.progress_updated.connect(self.update_progress_bar)
        self.crawl_thread.finished.connect(self.finish_analysis)
        self.crawl_thread.start()

    def finish_analysis(self) -> None:
        total_pages = len(self.indexed_pages)
        unique_pages = list({p["url"]: p for p in self.indexed_pages}.values())
        new_pages = self.filter_new_indexed_pages(unique_pages)
        new_pages_count = len(new_pages)

        stats = {
            "url": f"Total New Indexed Pages Found: {new_pages_count}",
            "title": f"Total Indexed Pages: {total_pages}",
            "status": "",
            "last_crawled": time.strftime("%Y-%m-%d"),
            "indexed_by_google": "",
            "indexed_by_bing": ""
        }

        filtered_pages = sorted(new_pages, key=lambda x: x["url"])
        filtered_pages.insert(0, stats)
        self.display_results(filtered_pages, new_pages_count)

    def display_results(self, pages: List[Dict], total_pages: int) -> None:
        try:
            logger.info(f"Displaying {len(pages)} indexed pages")
            self.pages_table.setRowCount(len(pages))
            for row, page in enumerate(pages):
                if "Total New Indexed Pages Found" in page["url"]:
                    google_indexed = sum(
                        1 for p in pages if p.get("indexed_by_google") == "Yes" and "Total New Indexed Pages Found" not in p["url"])
                    bing_indexed = sum(
                        1 for p in pages if p.get("indexed_by_bing") == "Yes" and "Total New Indexed Pages Found" not in p["url"])
                    items = [
                        "",
                        page['title'],
                        page['url'],
                        "",
                        page['last_crawled'],
                        f"Total: {google_indexed}",
                        f"Total: {bing_indexed}"
                    ]
                else:
                    items = [
                        str(row),
                        page['title'],
                        page['url'],
                        page['status'],
                        page['last_crawled'],
                        page['indexed_by_google'],
                        page['indexed_by_bing']
                    ]
                for col, item in enumerate(items):
                    self.pages_table.setItem(row, col, QTableWidgetItem(str(item) if item else "N/A"))

            self.report_text = "\n".join([
                f"Report: New Indexed Pages Analysis - {self.url_input.text().strip()}\n{'=' * 60}\n" +
                "\n".join([f"{i + 1}. {p['title']} | {p['url']} | Status: {p['status']} | "
                           f"Last Crawled: {p['last_crawled']} | Google: {p['indexed_by_google']} | Bing: {p['indexed_by_bing']}"
                           for i, p in enumerate(p for p in pages if "Total New Indexed Pages Found" not in p['url'])])
            ])

            google_indexed = sum(
                1 for p in pages if p.get("indexed_by_google") == "Yes" and "Total New Indexed Pages Found" not in p["url"])
            bing_indexed = sum(
                1 for p in pages if p.get("indexed_by_bing") == "Yes" and "Total New Indexed Pages Found" not in p["url"])
            self.result_area.setText(
                f"📑 New Indexed Pages Overview for {self.url_input.text().strip()}\n{'=' * 60}\n"
                f"{pages[0]['url']}\n{pages[0]['title']}\n"
                f"Total New Indexed Pages Found: {total_pages}\n"
                f"Unique New Indexed Pages: {len(pages) - 1}\n"
                f"Indexed by Google: {google_indexed}\n"
                f"Indexed by Bing: {bing_indexed}\n"
                f"\n💡 Recommendations:\n"
                f"- Monitor newly indexed pages for accuracy and relevance.\n"
                f"- Ensure consistent indexing of critical pages by Google and Bing.\n"
            )

            self.progress_bar.setVisible(False)
            self.analyze_button.setEnabled(True)
            self.save_button.setEnabled(True if total_pages > 0 else False)
            self.send_to_reports_button.setEnabled(True if total_pages > 0 else False)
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
                data = [{"title": p["title"], "url": p["url"], "status": p["status"], "last_crawled": p["last_crawled"],
                         "indexed_by_google": p["indexed_by_google"], "indexed_by_bing": p["indexed_by_bing"]}
                        for p in self.indexed_pages if "Total New Indexed Pages Found" not in p["url"]]
                with open(file_path, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=4)
            elif format_type == "csv":
                data = [{"title": p["title"], "url": p["url"], "status": p["status"], "last_crawled": p["last_crawled"],
                         "indexed_by_google": p["indexed_by_google"], "indexed_by_bing": p["indexed_by_bing"]}
                        for p in self.indexed_pages if "Total New Indexed Pages Found" not in p["url"]]
                with open(file_path, "w", newline='', encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=["title", "url", "status", "last_crawled", "indexed_by_google",
                                                              "indexed_by_bing"])
                    writer.writeheader()
                    writer.writerows(data)
            elif format_type == "xlsx":
                if pd is None:
                    raise ImportError(
                        "pandas and openpyxl are required for Excel export. Install them using 'pip install pandas openpyxl'.")
                data = [{"title": p["title"], "url": p["url"], "status": p["status"], "last_crawled": p["last_crawled"],
                         "indexed_by_google": p["indexed_by_google"], "indexed_by_bing": p["indexed_by_bing"]}
                        for p in self.indexed_pages if "Total New Indexed Pages Found" not in p["url"]]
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
        self.pages_table.clearContents()
        self.pages_table.setRowCount(0)
        self.result_area.clear()
        logger.info("URL field and results cleared successfully.")

class PageCrawler(QThread):
    finished = pyqtSignal()
    progress_updated = pyqtSignal(int, str)

    def __init__(self, parent):
        super().__init__()
        self.parent = parent
        self.url = None
        self.max_depth = 3
        self.max_pages = 1000

    def crawl(self, url: str, max_depth: int, max_pages: int) -> None:
        self.url = url
        self.max_depth = max_depth
        self.max_pages = max_pages
        asyncio.run(self.run_crawl())

    async def run_crawl(self) -> None:
        self.parent.indexed_pages = await self.parent.crawl_website_async(self.url, self.max_depth, self.max_pages)
        self.finished.emit()


if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication

    # إنشاء تطبيق PyQt
    app = QApplication(sys.argv)

    # إنشاء نافذة Indexed Pages Analyzer (بدون ارتباط بصفحة التقارير أو إشارة الوضع الداكن لأغراض الاختبار)
    window = IndexedPages(reports_page=None, dark_mode_signal=None)
    window.show()

    # تشغيل التطبيق
    sys.exit(app.exec())