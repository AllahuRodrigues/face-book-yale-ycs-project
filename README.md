# Yale Facebook Scraper

A web scraping Platform Solution for the Yale student directory (Yale Facebook) built for the Y/CS Recruiting Second Round task.

## Project Overview

This project scrapes student data from Yale's internal Facebook directory and provides a beautiful web interface to search and browse the results. The scraper handles authentication, pagination, data normalization, and provides error handling.

## Features

- **Scraping**: Automatically scrapes ALL 14 Yale colleges
- **Discovery**: Automatically handles any profile and college
- **Empty State Workflow**: Starts fresh each time, populates on demand
- **Authentication**: Handles Yale CAS login flow  
- **Pagination**: Automatically scrapes multiple pages per college
- **Data Processing**: Normalizes majors, handles missing fields, deduplicates entries
- **Web UI**: Beautiful Bootstrap interface with empty state and progress tracking
- **API Endpoints**: RESTful API for programmatic access
- **Error Handling**: Comprehensive logging, retry mechanisms, and exponential backoff

## Project Structure & Components

```
├── app.py                 # Main FastAPI web application
├── scrape_students.py     # scraper (all colleges)
├── scrape_10_students.py  # Limited scraper (10 students only)
├── scraper_raw.py         # Simple scraper (raw HTML only)
├── reset_data.py          # Reset students.csv to empty state
├── students.csv           # Scraped student data
├── raw_page.html          # Sample HTML for testing
├── requirements.txt       # Python dependencies
├── templates/index.html   # Web UI template
└── README.md             # This file
```

### 🔧 Component Differences

| Component | Purpose | Usage | Output |
|-----------|---------|-------|--------|
| **`scraper_raw.py`** | Simple HTML capture | `python scraper_raw.py` | Saves raw HTML to `raw_page.html` |
| **`scrape_10_students.py`** | Limited data extraction | `python scrape_10_students.py` | Scrapes exactly 10 students, saves to `students.csv` |
| **`scrape_students.py`** | Full data extraction | `python scrape_students.py` | Scrapes all colleges, parses data, saves to `students.csv` |
| **`app.py`** | Web interface | `python app.py` | Starts web server with search/filter UI |

### Complete Workflow

1. **Login & Raw HTML**: `scraper_raw.py` → `raw_page.html`
2. **Parse & Extract**: `scrape_students.py` → `students.csv` 
3. **Web Interface**: `app.py` → `http://localhost:8000`

## Detailed Component Guide

### `scraper_raw.py` - Raw HTML Capture
**Purpose**: Simple HTML capture for testing and debugging


```bash
python scraper_raw.py
```


**What it does**:
- Opens browser to Yale Facebook
- Prompts for Yale login
- Captures raw HTML from current page
- Saves to `raw_page.html`
- **Output**: Single HTML file with ~12 students

### `scrape_10_students.py` - Limited Data Extraction
**Purpose**: Quick scraping of exactly 10 students for testing

```bash
python scrape_10_students.py
```


**What it does**:
- Opens browser to Yale Facebook
- Prompts for Yale login
- Scrapes exactly 10 students from current page
- Parses student data (name, college, year, major, bio)
- Normalizes and deduplicates data
- Saves to `students.csv` (creates if doesn't exist)
- **Output**: Exactly 10 students from one college



### `scrape_students.py` - Full Data Extraction
**Purpose**: Comprehensive scraping of all Yale colleges


```bash
python scrape_students.py
```


**What it does**:
- Opens browser to Yale Facebook
- Prompts for Yale login
- Automatically switches through all 14 colleges
- Scrapes 20+ pages per college
- Parses student data (name, college, year, major, bio)
- Normalizes and deduplicates data
- Saves to `students.csv` (creates if doesn't exist)
- **Output**: 3,000+ students across all colleges

### `app.py` - Web Interface
**Purpose**: Beautiful web interface for browsing data


```bash
python app.py
```


**What it does**:
- Starts FastAPI web server
- Reads data from `students.csv`
- Provides search and filter functionality
- Shows empty state if no data
- **Output**: Web interface at http://localhost:8000

## Requirements Met

**Successfully scrapes at least 5 profiles**: Now scrapes ALL 14 Yale colleges automatically  
**Handles missing fields gracefully**: Robust parsing for any profile format  
**Manages duplicates**: Deduplication across all colleges  
**Handles diacritics**: Proper Unicode handling for international students  
**Manages pagination**: Automatically scrapes all pages for each college  
**Automatic discovery**: Handles any profile and college without configuration  
**Graceful error handling**: Comprehensive retry logic with exponential backoff  
**Fresh start workflow**: Empty state that populates on demand  
**Modern web UI**: Beautiful interface with progress tracking  
**Single command to run**: `python app.py`  

## Complete Installation & Setup

### 1. Fresh Installation

```bash
cd Yale-Facebook-Scraper

# Create virtual environment
python3 -m venv venv
source venv/bin/activate 

# Install Python dependencies
pip install -r requirements.txt

# Install Playwright browsers (REQUIRED)
playwright install
```

### 2. Reset Data (Fresh Start)
```bash
python reset_data.py
```

## Complete Workflow Options

### Option A: Full Automated Workflow (Recommended)

```bash
# 1. Start web application
python app.py || python scape_students.py

# 2. Open browser to http://localhost:8000
# 3. Click "Start Scraping All Colleges"
# 4. Login with Yale credentials when prompted
# 5. Wait 5-10 minutes for complete data collection
```

### Option  B: Command Line Only

```bash
# Direct scraping without web interface
python scrape_students.py
# → Scrapes all colleges and saves to students.csv

### Reset students.csv (Fresh Start)
python reset_data.py

## 📊 Data Schema

The `students.csv` file contains the following columns:

| Column | Description | Example |
|--------|-------------|---------|
| `name` | Student's full name | "Smith, John" |
| `college` | Yale residential college | "Pauli Murray" |
| `class_year` | Graduation year | "26" (for 2026) |
| `major` | Academic major | "Economics" |
| `bio` | Additional info/address | "123 Main St, Boston, MA" |
| `source_url` | URL where data was scraped | "https://students.yale.edu/facebook/" |
| `scraped_at` | UTC timestamp | "2025-09-17T22:11:57.063004" |

