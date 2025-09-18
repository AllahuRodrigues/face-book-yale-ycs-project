# scraper.py
import csv
import re
import logging
import asyncio
import os
from datetime import datetime
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright
from typing import List, Dict, Optional
import time

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

OUTPUT_CSV = "students.csv"

class YaleFacebookScraper:
    def __init__(self):
        self.base_url = "https://students.yale.edu/facebook/"
        self.students = []
        self.seen_students = set()  # For deduplication
        self.yale_colleges = [
            "Benjamin Franklin College",
            "Berkeley College", 
            "Branford College",
            "Davenport College",
            "Ezra Stiles College",
            "Grace Hopper College",
            "Jonathan Edwards College",
            "Morse College",
            "Pauli Murray College",
            "Pierson College",
            "Saybrook College",
            "Silliman College",
            "Timothy Dwight College",
            "Trumbull College",
            "Yale College"
        ]
        
    def normalize_major(self, major_text: str) -> str:
        """Normalize major names for consistency"""
        if not major_text:
            return ""
        
        # Common normalizations
        normalizations = {
            "econ": "Economics",
            "cs": "Computer Science",
            "math": "Mathematics",
            "bio": "Biology",
            "chem": "Chemistry",
            "phys": "Physics",
            "hist": "History",
            "eng": "English",
            "poli sci": "Political Science",
            "psych": "Psychology"
        }
        
        major_lower = major_text.lower().strip()
        for abbrev, full_name in normalizations.items():
            if abbrev in major_lower:
                return full_name
        
        return major_text.strip()
    
    def parse_student_info(self, info_text: str) -> Dict[str, str]:
        """Parse student info text to extract bio and major"""
        if not info_text:
            return {"bio": "", "major": ""}
        
        lines = [line.strip() for line in info_text.split('\n') if line.strip()]
        
        if not lines:
            return {"bio": "", "major": ""}
        
        # Look for common major patterns
        major = ""
        bio_lines = []
        
        for line in lines:
            # Common major patterns
            if any(keyword in line for keyword in [
                "Economics", "Computer Science", "Mathematics", "Biology", 
                "Chemistry", "Physics", "History", "English", "Political Science",
                "Psychology", "Film and Media Studies", "Global Affairs",
                "Undeclared"
            ]):
                # Skip if it looks like an address line with the major
                if not re.search(r'\d{5}', line) and not re.search(r'^\d+\s', line):
                    major = self.normalize_major(line)
                else:
                    bio_lines.append(line)
            else:
                bio_lines.append(line)
        
        # If no major found, check the last line again
        if not major and lines:
            potential_major = lines[-1]
            # Check if the last line looks like a major (not an address or date)
            if (not re.search(r'\d{1,2}\/\d{1,2}', potential_major) and  # Not a date
                not re.search(r'\d{5}', potential_major) and  # Not a zip code
                not re.search(r'^\d+\s', potential_major) and  # Not starting with address number
                len(potential_major.split()) <= 4):  # Major names are usually short
                major = self.normalize_major(potential_major)
                bio_lines = lines[:-1] if len(lines) > 1 else []
        
        bio = " ".join(bio_lines)
        
        return {"bio": bio, "major": major}
    
    def extract_college_from_page(self, soup: BeautifulSoup) -> str:
        """Extract college name from the page (from dropdown selection)"""
        college_select = soup.find("select", {"id": "college_select"})
        if college_select:
            selected_option = college_select.find("option", {"selected": True})
            if selected_option:
                return selected_option.get_text(strip=True)
        return ""
    
    def parse_students_from_html(self, html: str, source_url: str = "") -> List[Dict]:
        """Parse students from HTML content"""
        soup = BeautifulSoup(html, "html.parser")
        students = []
        college = self.extract_college_from_page(soup)
        
        logger.info(f"Parsing students from college: {college}")
        
        for div in soup.select("div.student_container"):
            try:
                name_elem = div.select_one("div.student_name h5")
                year_elem = div.select_one("div.student_year")
                info_elem = div.select_one("div.student_info")
                
                if not name_elem:
                    continue
                
                name = name_elem.get_text(strip=True)
                if not name or name in self.seen_students:
                    continue
                
                self.seen_students.add(name)
                
                class_year = ""
                if year_elem:
                    year_text = year_elem.get_text(strip=True)
                    # Remove quote marks and extract year
                    class_year = re.sub(r"['\"]", "", year_text)
                
                info_data = {"bio": "", "major": ""}
                if info_elem:
                    info_text = info_elem.get_text(" ", strip=True)
                    info_data = self.parse_student_info(info_text)
                
                student = {
                    "name": name,
                    "college": college,
                    "class_year": class_year,
                    "major": info_data["major"],
                    "bio": info_data["bio"],
                    "source_url": source_url or self.base_url,
                    "scraped_at": datetime.utcnow().isoformat(),
                }

                students.append(student)
                logger.debug(f"Parsed student: {name} ({class_year}) - {info_data['major']}")
                
            except Exception as e:
                logger.warning(f"Error parsing student div: {e}")
                continue
        
        return students

    async def scrape_with_pagination(self, max_pages: int = 5) -> List[Dict]:
        """Scrape Yale Facebook with pagination support"""
        retry_count = 0
        max_retries = 3
        
        while retry_count <= max_retries:
            try:
                async with async_playwright() as p:
                    browser = await p.chromium.launch(headless=False)
                    context = await browser.new_context()
                    page = await context.new_page()
                    
                    try:
                        logger.info("Navigating to Yale Facebook...")
                        await page.goto(self.base_url, wait_until="domcontentloaded", timeout=60000)
                        
                        # Wait for login redirect
                        logger.info("Waiting for login...")
                        await page.wait_for_url("**/facebook/**", timeout=120000)
                        
                        # Start scraping pages
                        current_page = 0
                        all_students = []
                        consecutive_failures = 0
                        
                        while current_page < max_pages:
                            try:
                                logger.info(f"Scraping page {current_page + 1}...")
                                
                                # Wait for page to load with retry
                                await page.wait_for_selector("div.student_container", timeout=30000)
                                
                                # Get HTML content
                                html = await page.content()
                                
                                # Parse students from current page
                                page_students = self.parse_students_from_html(
                                    html, 
                                    f"{self.base_url}?currentIndex={current_page * 12}"
                                )
                                
                                if not page_students:
                                    consecutive_failures += 1
                                    if consecutive_failures >= 2:
                                        logger.info("No students found on consecutive pages, stopping")
                                        break
                                else:
                                    consecutive_failures = 0
                                    all_students.extend(page_students)
                                    logger.info(f"Found {len(page_students)} students on page {current_page + 1}")
                                
                                # Try to navigate to next page
                                next_link = page.locator("div.next a").first
                                if await next_link.count() > 0:
                                    await next_link.click()
                                    await page.wait_for_load_state("domcontentloaded")
                                    await asyncio.sleep(2)  # Be respectful
                                    current_page += 1
                                else:
                                    logger.info("No next page found, stopping pagination")
                                    break
                                    
                            except Exception as page_error:
                                logger.warning(f"Error on page {current_page + 1}: {page_error}")
                                current_page += 1
                                if current_page < max_pages:
                                    logger.info("Trying next page...")
                                    await asyncio.sleep(5)  # Longer delay after error
                                continue
                        
                        logger.info(f"Total students scraped: {len(all_students)}")
                        return all_students
                        
                    except Exception as e:
                        logger.error(f"Error during scraping: {e}")
                        raise
                    finally:
                        await browser.close()
                        
            except Exception as e:
                retry_count += 1
                if retry_count <= max_retries:
                    wait_time = 2 ** retry_count  # Exponential backoff
                    logger.warning(f"Scraping attempt {retry_count} failed: {e}")
                    logger.info(f"Retrying in {wait_time} seconds... ({retry_count}/{max_retries})")
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"All scraping attempts failed after {max_retries} retries")
                    raise
    
    def ensure_csv_exists(self):
        """Ensure students.csv exists with headers if it doesn't exist"""
        if not os.path.exists(OUTPUT_CSV):
            logger.info("students.csv not found, creating with headers...")
            with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["name", "college", "class_year", "major", "bio", "source_url", "scraped_at"])
            logger.info("✅ Created students.csv with headers")
        else:
            logger.info("students.csv already exists, will overwrite it")

    def save_to_csv(self, students: List[Dict], filename: str = OUTPUT_CSV):
        """Save students data to CSV"""
        if not students:
            logger.warning("No students to save")
            return
        
        fieldnames = ["name", "college", "class_year", "major", "bio", "source_url", "scraped_at"]
        
        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for student in students:
                writer.writerow(student)
        
        logger.info(f"✅ Saved {len(students)} students to {filename}")
    
    async def change_college(self, page, college_name: str):
        """Change to a specific college on the page"""
        try:
            # Wait for the college dropdown to be available
            await page.wait_for_selector("#college_select", timeout=10000)
            
            # Select the college from dropdown
            await page.select_option("#college_select", college_name)
            
            # Wait for page to load after college change
            await page.wait_for_load_state("domcontentloaded")
            await asyncio.sleep(3)  # Additional wait for content to load
            
            logger.info(f"Successfully switched to {college_name}")
            return True
            
        except Exception as e:
            logger.warning(f"Failed to switch to {college_name}: {e}")
            return False

    async def scrape_all_colleges(self, max_pages_per_college: int = 20):
        """Scrape all Yale colleges automatically"""
        retry_count = 0
        max_retries = 3
        all_students = []
        
        while retry_count <= max_retries:
            try:
                async with async_playwright() as p:
                    browser = await p.chromium.launch(headless=False)
                    context = await browser.new_context()
                    page = await context.new_page()
                    
                    try:
                        logger.info("Navigating to Yale Facebook...")
                        await page.goto(self.base_url, wait_until="domcontentloaded", timeout=60000)
                        
                        # Wait for login redirect
                        logger.info("Waiting for login...")
                        await page.wait_for_url("**/facebook/**", timeout=120000)
                        
                        # Now scrape each college
                        for college in self.yale_colleges:
                            logger.info(f"Starting scrape for {college}...")
                            
                            # Change to this college
                            if not await self.change_college(page, college):
                                logger.warning(f"Skipping {college} due to selection failure")
                                continue
                            
                            # Scrape this college with pagination
                            college_students = await self.scrape_college_pages(
                                page, college, max_pages_per_college
                            )
                            
                            all_students.extend(college_students)
                            logger.info(f"Collected {len(college_students)} students from {college}")
                            
                            # Brief pause between colleges
                            await asyncio.sleep(2)
                        
                        logger.info(f"Total students scraped from all colleges: {len(all_students)}")
                        return all_students
                        
                    except Exception as e:
                        logger.error(f"Error during multi-college scraping: {e}")
                        raise
                    finally:
                        await browser.close()
                        
            except Exception as e:
                retry_count += 1
                if retry_count <= max_retries:
                    wait_time = 2 ** retry_count
                    logger.warning(f"Multi-college scraping attempt {retry_count} failed: {e}")
                    logger.info(f"Retrying in {wait_time} seconds... ({retry_count}/{max_retries})")
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"All multi-college scraping attempts failed after {max_retries} retries")
                    raise

    async def scrape_college_pages(self, page, college_name: str, max_pages: int):
        """Scrape multiple pages for a specific college"""
        college_students = []
        current_page = 0
        consecutive_failures = 0
        
        while current_page < max_pages:
            try:
                logger.info(f"Scraping {college_name} page {current_page + 1}...")
                
                # Wait for page to load
                await page.wait_for_selector("div.student_container", timeout=30000)
                
                # Get HTML content
                html = await page.content()
                
                # Parse students from current page
                page_students = self.parse_students_from_html(
                    html, 
                    f"{self.base_url}?college={college_name}&currentIndex={current_page * 12}"
                )
                
                if not page_students:
                    consecutive_failures += 1
                    if consecutive_failures >= 2:
                        logger.info(f"No students found on consecutive pages for {college_name}, moving to next college")
                        break
                else:
                    consecutive_failures = 0
                    college_students.extend(page_students)
                    logger.info(f"Found {len(page_students)} students on {college_name} page {current_page + 1}")
                
                # Try to navigate to next page
                next_link = page.locator("div.next a").first
                if await next_link.count() > 0:
                    await next_link.click()
                    await page.wait_for_load_state("domcontentloaded")
                    await asyncio.sleep(2)  # Be respectful
                    current_page += 1
                else:
                    logger.info(f"No next page found for {college_name}, moving to next college")
                    break
                    
            except Exception as page_error:
                logger.warning(f"Error on {college_name} page {current_page + 1}: {page_error}")
                current_page += 1
                if current_page < max_pages:
                    logger.info("Trying next page...")
                    await asyncio.sleep(5)
                continue
        
        return college_students

    async def run_full_scrape(self, max_pages: int = 20, all_colleges: bool = True):
        """Run the complete scraping process"""
        try:
            # Ensure CSV file exists
            self.ensure_csv_exists()
            
            if all_colleges:
                logger.info("Starting comprehensive Yale Facebook scraping for all colleges...")
                students = await self.scrape_all_colleges(max_pages)
            else:
                logger.info("Starting Yale Facebook scraping for current college...")
                students = await self.scrape_with_pagination(max_pages)
            
            self.save_to_csv(students)
            return students
        except Exception as e:
            logger.error(f"Scraping failed: {e}")
            raise

def parse_existing_html():
    """Parse students from existing raw_page.html for testing"""
    try:
        with open("raw_page.html", encoding="utf-8") as f:
            html = f.read()

        scraper = YaleFacebookScraper()
        students = scraper.parse_students_from_html(html, "https://students.yale.edu/facebook/")
        scraper.save_to_csv(students)
        
        print(f"✅ Parsed {len(students)} students from raw_page.html")
        return students
    except FileNotFoundError:
        print("❌ raw_page.html not found")
        return []

async def main():
    """Main function for CLI usage"""
    scraper = YaleFacebookScraper()
    
    print("Starting comprehensive Yale Facebook scraping...")
    students = await scraper.run_full_scrape(max_pages=20, all_colleges=True)
    
    print(f"Scraping completed. Found {len(students)} students.")

if __name__ == "__main__":
    asyncio.run(main())
