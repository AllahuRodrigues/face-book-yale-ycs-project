#!/usr/bin/env python3
"""
Reset students.csv to empty state for fresh scraping
"""

import csv
import os

def reset_students_csv():
    """Reset students.csv to empty state with headers only"""
    try:
        with open('students.csv', 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['name', 'college', 'class_year', 'major', 'bio', 'source_url', 'scraped_at'])
        
        print("✅ students.csv reset to empty state")
        print("📊 Ready for fresh data collection")
        print("\nNext steps:")
        print("1. Run: python scrape_students.py")
        print("2. Or run: python app.py (then click 'Start Scraping')")
        
    except Exception as e:
        print(f"❌ Error resetting students.csv: {e}")

if __name__ == "__main__":
    reset_students_csv()
