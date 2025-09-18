#!/usr/bin/env python3
"""
Yale Facebook Scraper - Limited to 10 students
Scrapes exactly 10 students from Yale Facebook and saves to students.csv
"""

import asyncio
import csv
import logging
import os
import re
from datetime import datetime
from typing import Dict, List

from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

OUTPUT_CSV = "students.csv"

class YaleFacebookScraper10:
    def __init__(self):
        self.base_url = "https://students.yale.edu/facebook/"
        self.students = []
        self.seen_students = set()  # For deduplication
        self.target_count = 10  # Limit to 10 students
        
    def ensure_csv_exists(self):
        """Ensure students.csv exists with headers if it doesn't exist"""
        if not os.path.exists(OUTPUT_CSV):
            logger.info("students.csv not found, creating with headers...")
            with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["name", "college", "class_year", "major", "bio", "source_url", "scraped_at"])
            logger.info("✅ Created students.csv with headers")
        else:
            logger.info("students.csv already exists, will append to it")
    
    def normalize_major(self, major_text: str) -> str:
        """Normalize major names for consistency"""
        if not major_text:
            return ""

        major_text = major_text.strip()
        
        # Common major normalizations
        major_mappings = {
            "econ": "Economics",
            "cs": "Computer Science",
            "math": "Mathematics",
            "bio": "Biology",
            "chem": "Chemistry",
            "physics": "Physics",
            "hist": "History",
            "eng": "English",
            "pol sci": "Political Science",
            "psych": "Psychology",
            "film": "Film and Media Studies",
            "global affairs": "Global Affairs",
            "undeclared": "Undeclared"
        }
        
        # Check for exact matches first
        for key, value in major_mappings.items():
            if major_text.lower() == key.lower():
                return value
        
        # Check for partial matches
        for key, value in major_mappings.items():
            if key.lower() in major_text.lower():
                return value
        
        return major_text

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

    def extract_college_from_page(self, soup) -> str:
        """Extract the selected college from the page"""
        college_select = soup.find("select", {"id": "college_select"})
        if college_select:
            selected_option = college_select.find("option", {"selected": True})
            if selected_option:
                return selected_option.get_text(strip=True)
        return ""

    def parse_students_from_html(self, html: str, source_url: str = "") -> List[Dict]:
        """Parse students from HTML content - limited to 10 students"""
        soup = BeautifulSoup(html, "html.parser")
        students = []
        college = self.extract_college_from_page(soup)
        
        logger.info(f"Parsing students from college: {college}")
        
        for div in soup.select("div.student_container"):
            # Stop if we already have 10 students
            if len(students) >= self.target_count:
                logger.info(f"Reached target of {self.target_count} students, stopping")
                break
                
            try:
                name_elem = div.select_one("div.student_name h5")
                year_elem = div.select_one("div.student_year")
                info_elem = div.select_one("div.student_info")

                if not name_elem:
                    continue

                name = name_elem.get_text(strip=True)
                
                # Skip if we've already seen this student
                if name in self.seen_students:
                    continue
                
                self.seen_students.add(name)

                class_year = year_elem.get_text(strip=True) if year_elem else ""
                info_text = info_elem.get_text(strip=True) if info_elem else ""

                # Parse bio and major from info text
                info_data = self.parse_student_info(info_text)

                student = {
                    "name": name,
                    "college": college,
                    "class_year": class_year,
                    "major": info_data["major"],
                    "bio": info_data["bio"],
                    "source_url": source_url,
                    "scraped_at": datetime.utcnow().isoformat(),
                }

                students.append(student)
                logger.info(f"Parsed student {len(students)}/{self.target_count}: {name} ({class_year}) - {info_data['major']}")
                
            except Exception as e:
                logger.warning(f"Error parsing student div: {e}")
                continue
        
        return students

    async def scrape_10_students(self) -> List[Dict]:
        """Scrape exactly 10 students from Yale Facebook"""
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

                        # Wait for page to load
                        logger.info("Waiting for student data to load...")
                        await page.wait_for_selector("div.student_container", timeout=30000)

                        # Get HTML content
                        html = await page.content()

                        # Parse students from current page
                        students = self.parse_students_from_html(html, self.base_url)

                        logger.info(f"Successfully scraped {len(students)} students")
                        return students

                    except Exception as e:
                        logger.error(f"Error during scraping: {e}")
                        raise
                    finally:
                        await browser.close()

            except Exception as e:
                retry_count += 1
                if retry_count <= max_retries:
                    wait_time = 2 ** retry_count
                    logger.warning(f"Scraping attempt {retry_count} failed: {e}")
                    logger.info(f"Retrying in {wait_time} seconds... ({retry_count}/{max_retries})")
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"All scraping attempts failed after {max_retries} retries")
                    raise

    def save_to_csv(self, students: List[Dict], filename: str = OUTPUT_CSV):
        """Save students to CSV file - append if file exists"""
        if not students:
            logger.warning("No students to save")
            return

        # Check if file exists to determine if we need headers
        file_exists = os.path.exists(filename)
        
        with open(filename, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Write headers only if file is new
            if not file_exists:
                writer.writerow(["name", "college", "class_year", "major", "bio", "source_url", "scraped_at"])
                logger.info("Created new CSV file with headers")
            
            # Write student data
            for student in students:
                writer.writerow([
                    student["name"],
                    student["college"],
                    student["class_year"],
                    student["major"],
                    student["bio"],
                    student["source_url"],
                    student["scraped_at"]
                ])
        
        logger.info(f"✅ Saved {len(students)} students to {filename}")

    async def run_scrape_10(self):
        """Run the complete scraping process for 10 students"""
        try:
            # Ensure CSV file exists
            self.ensure_csv_exists()
            
            logger.info("Starting Yale Facebook scraping for 10 students...")
            students = await self.scrape_10_students()
            self.save_to_csv(students)
            return students
        except Exception as e:
            logger.error(f"Scraping failed: {e}")
            raise

async def main():
    """Main function for CLI usage"""
    scraper = YaleFacebookScraper10()
    
    print("Starting Yale Facebook scraping for 10 students...")
    students = await scraper.run_scrape_10()
    
    print(f"Scraping completed. Found {len(students)} students.")
    print(f"Data saved to {OUTPUT_CSV}")

if __name__ == "__main__":
    asyncio.run(main())
