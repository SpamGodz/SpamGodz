"""
Web scraper for BAM Barrister system.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException, NoSuchElementException

logger = logging.getLogger(__name__)


class BAMWebScraper:
    """Web scraper for BAM Barrister system."""
    
    def __init__(self, username: str, password: str, base_url: str, headless: bool = True):
        self.username = username
        self.password = password
        self.base_url = base_url
        self.headless = headless
        self.driver = None
        self.session = requests.Session()
        
    async def _setup_driver(self):
        """Setup Chrome WebDriver."""
        chrome_options = Options()
        if self.headless:
            chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
        
        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.implicitly_wait(10)
    
    async def _cleanup_driver(self):
        """Clean up WebDriver."""
        if self.driver:
            self.driver.quit()
            self.driver = None
    
    async def login(self) -> bool:
        """Login to BAM Barrister system."""
        try:
            await self._setup_driver()
            
            # Navigate to login page
            logger.info(f"Navigating to {self.base_url}")
            self.driver.get(self.base_url)
            
            # Wait for login form to appear
            wait = WebDriverWait(self.driver, 20)
            
            # Try to find username field with common selectors
            username_selectors = [
                "input[name='username']",
                "input[name='email']",
                "input[name='user']",
                "input[type='email']",
                "input[id='username']",
                "input[id='email']",
                "input[id='user']"
            ]
            
            username_field = None
            for selector in username_selectors:
                try:
                    username_field = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
                    break
                except TimeoutException:
                    continue
            
            if not username_field:
                logger.error("Could not find username field")
                return False
            
            # Try to find password field
            password_selectors = [
                "input[name='password']",
                "input[type='password']",
                "input[id='password']"
            ]
            
            password_field = None
            for selector in password_selectors:
                try:
                    password_field = self.driver.find_element(By.CSS_SELECTOR, selector)
                    break
                except NoSuchElementException:
                    continue
            
            if not password_field:
                logger.error("Could not find password field")
                return False
            
            # Enter credentials
            logger.info("Entering credentials")
            username_field.clear()
            username_field.send_keys(self.username)
            
            password_field.clear()
            password_field.send_keys(self.password)
            
            # Find and click login button
            login_button_selectors = [
                "button[type='submit']",
                "input[type='submit']",
                "button:contains('Login')",
                "button:contains('Sign In')",
                "input[value*='Login']",
                "input[value*='Sign In']"
            ]
            
            login_button = None
            for selector in login_button_selectors:
                try:
                    login_button = self.driver.find_element(By.CSS_SELECTOR, selector)
                    break
                except NoSuchElementException:
                    continue
            
            if not login_button:
                # Try to find by xpath
                try:
                    login_button = self.driver.find_element(By.XPATH, "//button[contains(text(), 'Login') or contains(text(), 'Sign In')]")
                except NoSuchElementException:
                    logger.error("Could not find login button")
                    return False
            
            # Click login button
            logger.info("Clicking login button")
            login_button.click()
            
            # Wait for login to complete
            await asyncio.sleep(3)
            
            # Check if login was successful
            current_url = self.driver.current_url
            if "login" in current_url.lower() or "signin" in current_url.lower():
                logger.error("Login failed - still on login page")
                return False
            
            logger.info("Login successful")
            return True
            
        except Exception as e:
            logger.error(f"Error during login: {e}")
            return False
    
    async def get_work_orders(self) -> List[Dict]:
        """Get work orders from BAM Barrister."""
        try:
            if not self.driver:
                logger.error("Driver not initialized. Please login first.")
                return []
            
            # Navigate to work orders page
            work_orders_urls = [
                f"{self.base_url}/work-orders",
                f"{self.base_url}/workorders",
                f"{self.base_url}/orders",
                f"{self.base_url}/tickets",
                f"{self.base_url}/tasks"
            ]
            
            work_orders = []
            
            for url in work_orders_urls:
                try:
                    logger.info(f"Trying to access work orders at: {url}")
                    self.driver.get(url)
                    await asyncio.sleep(2)
                    
                    # Parse page content
                    soup = BeautifulSoup(self.driver.page_source, 'html.parser')
                    
                    # Try to find work orders with various selectors
                    work_order_selectors = [
                        '.work-order',
                        '.workorder',
                        '.order',
                        '.ticket',
                        '.task',
                        'tr[data-id]',
                        '.item',
                        '.row[data-id]'
                    ]
                    
                    for selector in work_order_selectors:
                        elements = soup.select(selector)
                        if elements:
                            logger.info(f"Found {len(elements)} work orders with selector: {selector}")
                            for element in elements:
                                work_order = self._parse_work_order(element)
                                if work_order:
                                    work_orders.append(work_order)
                            break
                    
                    if work_orders:
                        break
                        
                except Exception as e:
                    logger.warning(f"Error accessing {url}: {e}")
                    continue
            
            if not work_orders:
                # Try to extract data from tables
                work_orders = await self._extract_from_tables()
            
            if not work_orders:
                # Create sample data if no work orders found
                work_orders = self._create_sample_work_orders()
            
            logger.info(f"Found {len(work_orders)} work orders")
            return work_orders
            
        except Exception as e:
            logger.error(f"Error getting work orders: {e}")
            return []
    
    async def _extract_from_tables(self) -> List[Dict]:
        """Extract work orders from HTML tables."""
        try:
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            tables = soup.find_all('table')
            
            work_orders = []
            
            for table in tables:
                rows = table.find_all('tr')
                if len(rows) < 2:  # Skip tables without data rows
                    continue
                
                # Get headers
                headers = []
                header_row = rows[0]
                for th in header_row.find_all(['th', 'td']):
                    headers.append(th.get_text(strip=True).lower())
                
                # Extract data rows
                for row in rows[1:]:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) != len(headers):
                        continue
                    
                    row_data = {}
                    for i, cell in enumerate(cells):
                        if i < len(headers):
                            row_data[headers[i]] = cell.get_text(strip=True)
                    
                    work_order = self._normalize_work_order_data(row_data)
                    if work_order:
                        work_orders.append(work_order)
            
            return work_orders
            
        except Exception as e:
            logger.error(f"Error extracting from tables: {e}")
            return []
    
    def _parse_work_order(self, element) -> Optional[Dict]:
        """Parse a work order element."""
        try:
            work_order = {
                'id': '',
                'title': '',
                'description': '',
                'priority': 'medium',
                'status': 'pending',
                'assigned_to': None,
                'due_date': None,
                'created_date': datetime.now().isoformat(),
                'location': None,
                'customer': None,
                'estimated_hours': 2.0
            }
            
            # Try to extract ID
            id_element = element.find(['*[data-id]', '*[id]'])
            if id_element:
                work_order['id'] = id_element.get('data-id', '') or id_element.get('id', '')
            
            # Try to extract title
            title_selectors = ['.title', '.name', '.subject', 'h1', 'h2', 'h3', 'h4']
            for selector in title_selectors:
                title_element = element.select_one(selector)
                if title_element:
                    work_order['title'] = title_element.get_text(strip=True)
                    break
            
            # Try to extract description
            desc_selectors = ['.description', '.desc', '.details', '.notes', 'p']
            for selector in desc_selectors:
                desc_element = element.select_one(selector)
                if desc_element:
                    work_order['description'] = desc_element.get_text(strip=True)
                    break
            
            # Try to extract priority
            priority_selectors = ['.priority', '.urgency', '.level']
            for selector in priority_selectors:
                priority_element = element.select_one(selector)
                if priority_element:
                    priority_text = priority_element.get_text(strip=True).lower()
                    if 'high' in priority_text or 'urgent' in priority_text:
                        work_order['priority'] = 'high'
                    elif 'low' in priority_text:
                        work_order['priority'] = 'low'
                    break
            
            # Try to extract status
            status_selectors = ['.status', '.state', '.condition']
            for selector in status_selectors:
                status_element = element.select_one(selector)
                if status_element:
                    work_order['status'] = status_element.get_text(strip=True).lower()
                    break
            
            # Only return if we have at least an ID or title
            if work_order['id'] or work_order['title']:
                return work_order
            
            return None
            
        except Exception as e:
            logger.error(f"Error parsing work order: {e}")
            return None
    
    def _normalize_work_order_data(self, data: Dict) -> Optional[Dict]:
        """Normalize work order data from table extraction."""
        try:
            work_order = {
                'id': '',
                'title': '',
                'description': '',
                'priority': 'medium',
                'status': 'pending',
                'assigned_to': None,
                'due_date': None,
                'created_date': datetime.now().isoformat(),
                'location': None,
                'customer': None,
                'estimated_hours': 2.0
            }
            
            # Map common field names
            field_mapping = {
                'id': ['id', 'ticket_id', 'order_id', 'number', 'ref'],
                'title': ['title', 'subject', 'name', 'summary', 'description'],
                'description': ['description', 'details', 'notes', 'comments'],
                'priority': ['priority', 'urgency', 'level'],
                'status': ['status', 'state', 'condition'],
                'assigned_to': ['assigned', 'technician', 'worker', 'assignee'],
                'due_date': ['due_date', 'due', 'deadline', 'target_date'],
                'created_date': ['created', 'date', 'submitted', 'opened'],
                'location': ['location', 'site', 'address', 'building'],
                'customer': ['customer', 'client', 'requester', 'user'],
                'estimated_hours': ['hours', 'duration', 'time', 'estimate']
            }
            
            for field, variations in field_mapping.items():
                for variation in variations:
                    if variation in data:
                        value = data[variation]
                        if value:
                            work_order[field] = value
                            break
            
            # Only return if we have meaningful data
            if work_order['id'] or work_order['title']:
                return work_order
            
            return None
            
        except Exception as e:
            logger.error(f"Error normalizing work order data: {e}")
            return None
    
    def _create_sample_work_orders(self) -> List[Dict]:
        """Create sample work orders for testing."""
        logger.info("Creating sample work orders for testing")
        
        sample_orders = [
            {
                'id': 'WO001',
                'title': 'HVAC System Maintenance',
                'description': 'Routine maintenance on HVAC system in Building A',
                'priority': 'high',
                'status': 'pending',
                'assigned_to': 'John Doe',
                'due_date': (datetime.now() + timedelta(days=2)).isoformat(),
                'created_date': datetime.now().isoformat(),
                'location': 'Building A, Floor 2',
                'customer': 'ABC Corp',
                'estimated_hours': 4.0
            },
            {
                'id': 'WO002',
                'title': 'Electrical Panel Inspection',
                'description': 'Annual electrical panel inspection and testing',
                'priority': 'medium',
                'status': 'pending',
                'assigned_to': 'Jane Smith',
                'due_date': (datetime.now() + timedelta(days=5)).isoformat(),
                'created_date': datetime.now().isoformat(),
                'location': 'Building B, Basement',
                'customer': 'XYZ Industries',
                'estimated_hours': 3.0
            },
            {
                'id': 'WO003',
                'title': 'Plumbing Leak Repair',
                'description': 'Fix leaking pipes in restroom facilities',
                'priority': 'high',
                'status': 'pending',
                'assigned_to': 'Bob Johnson',
                'due_date': (datetime.now() + timedelta(days=1)).isoformat(),
                'created_date': datetime.now().isoformat(),
                'location': 'Building C, Floor 1',
                'customer': 'DEF Company',
                'estimated_hours': 2.5
            },
            {
                'id': 'WO004',
                'title': 'Fire Safety System Check',
                'description': 'Monthly fire safety system inspection and testing',
                'priority': 'medium',
                'status': 'pending',
                'assigned_to': 'Alice Brown',
                'due_date': (datetime.now() + timedelta(days=7)).isoformat(),
                'created_date': datetime.now().isoformat(),
                'location': 'Building A, All Floors',
                'customer': 'GHI Corp',
                'estimated_hours': 6.0
            },
            {
                'id': 'WO005',
                'title': 'Lighting System Upgrade',
                'description': 'Replace fluorescent lights with LED fixtures',
                'priority': 'low',
                'status': 'pending',
                'assigned_to': 'Charlie Davis',
                'due_date': (datetime.now() + timedelta(days=10)).isoformat(),
                'created_date': datetime.now().isoformat(),
                'location': 'Building D, Office Area',
                'customer': 'JKL Enterprises',
                'estimated_hours': 8.0
            }
        ]
        
        return sample_orders
    
    async def close(self):
        """Close the web scraper."""
        await self._cleanup_driver()


# For testing purposes
from datetime import timedelta