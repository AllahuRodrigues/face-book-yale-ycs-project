# Yale Facebook Scraper

A comprehensive web scraping solution for the Yale student directory (Yale Facebook) built for the Y/CS Recruiting Second Round task.

## 🎯 Project Overview

This project scrapes student data from Yale's internal Facebook directory and provides a beautiful web interface to search and browse the results. The scraper handles authentication, pagination, data normalization, and provides robust error handling.

## ✨ Features

- **Comprehensive Scraping**: Automatically scrapes ALL 14 Yale colleges
- **Smart Discovery**: Automatically handles any profile and college
- **Empty State Workflow**: Starts fresh each time, populates on demand
- **Authentication**: Handles Yale CAS login flow  
- **Pagination**: Automatically scrapes multiple pages per college
- **Data Processing**: Normalizes majors, handles missing fields, deduplicates entries
- **Modern Web UI**: Beautiful Bootstrap interface with empty state and progress tracking
- **API Endpoints**: RESTful API for programmatic access
- **Error Handling**: Comprehensive logging, retry mechanisms, and exponential backoff

## 📁 Project Structure & Components

```
├── app.py                 # Main FastAPI web application
├── scrape_students.py     # Comprehensive scraper (all colleges)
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

### 🔄 Complete Workflow

1. **Login & Raw HTML**: `scraper_raw.py` → `raw_page.html`
2. **Parse & Extract**: `scrape_students.py` → `students.csv` 
3. **Web Interface**: `app.py` → `http://localhost:8000`

## 🔧 Detailed Component Guide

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

## 📋 Requirements Met

✅ **Successfully scrapes at least 5 profiles**: Now scrapes ALL 14 Yale colleges automatically  
✅ **Handles missing fields gracefully**: Robust parsing for any profile format  
✅ **Manages duplicates**: Deduplication across all colleges  
✅ **Handles diacritics**: Proper Unicode handling for international students  
✅ **Manages pagination**: Automatically scrapes all pages for each college  
✅ **Automatic discovery**: Handles any profile and college without configuration  
✅ **Graceful error handling**: Comprehensive retry logic with exponential backoff  
✅ **Fresh start workflow**: Empty state that populates on demand  
✅ **Modern web UI**: Beautiful interface with progress tracking  
✅ **Single command to run**: `python app.py`  

## 🚀 Complete Installation & Setup

### 1. Fresh Installation

```bash
# Clone/download the project
cd Yale-Facebook-Scraper

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install Python dependencies
pip install -r requirements.txt

# Install Playwright browsers (REQUIRED)
playwright install
```

### 2. Reset Data (Fresh Start)

```bash
# Reset students.csv to empty state
echo "name,college,class_year,major,bio,source_url,scraped_at" > students.csv

# Or use the reset command
python -c "
import csv
with open('students.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['name', 'college', 'class_year', 'major', 'bio', 'source_url', 'scraped_at'])
print('✅ students.csv reset to empty state')
"
```

## 🔄 Complete Workflow Options

### Option A: Full Automated Workflow (Recommended)

```bash
# 1. Start web application
python app.py

# 2. Open browser to http://localhost:8000
# 3. Click "Start Scraping All Colleges"
# 4. Login with Yale credentials when prompted
# 5. Wait 5-10 minutes for complete data collection
```

### Option B: Step-by-Step Manual Workflow

```bash
# Step 1: Capture raw HTML (login required)
python scraper_raw.py
# → Creates raw_page.html with sample data

# Step 2: Extract and parse data
python scrape_students.py
# → Creates students.csv with all college data

# Step 3: Start web interface
python app.py
# → Opens http://localhost:8000 with data
```

### Option C: Command Line Only

```bash
# Direct scraping without web interface
python scrape_students.py
# → Scrapes all colleges and saves to students.csv
```

## 🎯 Usage Instructions

### Web Interface (Recommended)
1. **Start**: `python app.py`
2. **Open**: http://localhost:8000
3. **Scrape**: Click "Start Scraping All Colleges"
4. **Login**: Use your Yale NetID and password
5. **Wait**: 5-10 minutes for complete data collection
6. **Search**: Use the search and filter interface

### Command Line Scraping
```bash
# Quick single-college scrape
python scrape_students.py

# This will:
# - Open browser for Yale login
# - Scrape all 14 colleges automatically
# - Save 3,000+ students to students.csv
# - Handle pagination and errors automatically
```

## 🔄 Data Management

### Reset students.csv (Fresh Start)
```bash
# Method 1: Use reset script (easiest)
python reset_data.py

# Method 2: Simple reset
echo "name,college,class_year,major,bio,source_url,scraped_at" > students.csv

# Method 3: Python reset
python -c "
import csv
with open('students.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['name', 'college', 'class_year', 'major', 'bio', 'source_url', 'scraped_at'])
print('✅ students.csv reset to empty state')
"

# Method 4: Delete and recreate
rm students.csv
python app.py  # Will create empty CSV automatically
```

### Check Current Data
```bash
# Count students
wc -l students.csv

# View first few students
head -5 students.csv

# Search for specific student
grep "Smith" students.csv
```

## 🛠️ Troubleshooting

### Common Issues

**1. ModuleNotFoundError: No module named 'fastapi'**
```bash
# Solution: Activate virtual environment
source venv/bin/activate
pip install -r requirements.txt
```

**2. Playwright browser not found**
```bash
# Solution: Install Playwright browsers
playwright install
```

**3. Login issues**
- Make sure you have valid Yale NetID and password
- Check if you're connected to Yale network or VPN
- Try logging in manually first at https://students.yale.edu/facebook/

**4. Empty students.csv**
```bash
# Reset and try again
echo "name,college,class_year,major,bio,source_url,scraped_at" > students.csv
python scrape_students.py
```

**5. Web interface not loading**
```bash
# Check if port 8000 is available
lsof -i :8000
# Kill process if needed
pkill -f "python app.py"
```

## 📁 Project Structure

```
├── app.py                 # Main FastAPI web application
├── scrape_students.py     # Core scraping logic (renamed from scraper.py)
├── scraper_raw.py         # Original raw HTML capture script
├── students.csv           # Scraped student data
├── raw_page.html          # Sample HTML data
├── requirements.txt       # Python dependencies
├── templates/             # HTML templates (auto-generated)
├── static/               # Static assets (auto-generated)
├── venv/                 # Virtual environment
└── README.md             # This file
```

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

## 🔧 Configuration

### Environment Variables

Create a `.env` file for sensitive configuration:

```bash
# Optional: Yale NetID credentials (not recommended for security)
YALE_NETID=your_netid
YALE_PASSWORD=your_password

# Scraping settings
MAX_PAGES=10
SCRAPE_DELAY=2
```

### Scraper Settings

Modify these variables in `scrape_students.py`:

```python
# Maximum pages to scrape
max_pages = 10

# Delay between requests (seconds)
delay = 2

# Retry attempts
max_retries = 3
```

## 🖥️ Web Interface

The web application provides:

- **Search**: Search students by name
- **Filters**: Filter by college, class year, or major
- **Statistics**: View total counts and distributions
- **Responsive Design**: Works on desktop and mobile
- **Real-time Updates**: Trigger new scrapes from the UI

### API Endpoints

- `GET /` - Main web interface
- `GET /api/students` - Get student data as JSON
- `GET /api/stats` - Get statistics and filter options
- `POST /scrape` - Trigger background scraping

## 🧪 Testing

Test the scraper with existing data:

```bash
# Test parsing from existing HTML
python scrape_students.py

# Test web interface
python app.py
# Visit: http://localhost:8000
```

## 🔒 Security Considerations

- **Never commit credentials** to version control
- The scraper opens a **visible browser** for manual login (safer than automated login)
- **Rate limiting**: Built-in delays between requests
- **Respect robots.txt**: This is for educational/recruiting purposes only

## 🐛 Troubleshooting

### Common Issues

1. **Import errors**: Ensure virtual environment is activated
2. **Browser not found**: Run `playwright install`
3. **Login timeout**: Increase timeout in scraper settings
4. **Empty CSV**: Check that HTML contains student data

### Debug Mode

Enable verbose logging:

```python
logging.basicConfig(level=logging.DEBUG)
```

### Manual HTML Capture

If automated scraping fails, you can manually capture HTML:

```bash
python scraper_raw.py  # Opens browser for manual login
python scrape_students.py  # Parses the saved HTML
```

## 📈 Performance

Current performance metrics:
- **Parsing speed**: ~12 students/second from HTML
- **Memory usage**: <50MB for typical datasets
- **Network**: ~2 seconds delay between page requests
- **Browser overhead**: ~100MB RAM for Playwright

## 🔄 Next Steps

Future improvements for production use:

1. **Database Integration**: Replace CSV with PostgreSQL/MySQL
2. **Scheduled Scraping**: Cron jobs for automatic updates
3. **Docker Deployment**: Containerize for easy deployment
4. **Monitoring**: Add health checks and alerting
5. **Authentication**: Add user login for the web interface
6. **Caching**: Redis for improved performance
7. **Data Validation**: More robust data cleaning and validation

## 📝 Development Log

**Time spent**: ~4 hours

**Key challenges solved**:
- Python 3.13 compatibility issues with older packages
- HTML parsing and data extraction from complex nested structures
- College name extraction from page context
- Major vs. address disambiguation in student info
- Responsive web UI with Bootstrap

**Architecture decisions**:
- FastAPI for modern async web framework
- Playwright for reliable browser automation
- CSV for simple data storage (easy to inspect/modify)
- Jinja2 templates for server-side rendering
- Bootstrap for professional UI without custom CSS complexity

## 🤝 Contributing

This project was built as part of the Y/CS recruiting process. The code demonstrates:

- **Clean Architecture**: Separation of concerns between scraping and web layers
- **Error Handling**: Comprehensive logging and graceful degradation
- **User Experience**: Professional web interface with search/filter capabilities
- **Code Quality**: Type hints, documentation, and consistent style
- **Scalability**: Designed for easy extension and deployment

## 📋 Quick Reference

### Essential Commands
```bash
# Fresh installation
source .venv/bin/activate -> inside the folder...

python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt && playwright install

# Reset data for fresh start
python reset_data.py

# Full workflow (recommended)
python app.py
# Then visit http://localhost:8000 and click "Start Scraping All Colleges"

# Command line scraping
python scrape_students.py

# Quick 10-student scraping (testing)
python scrape_10_students.py

# Raw HTML capture (testing)
python scraper_raw.py
```

### File Purposes
- **`scraper_raw.py`** → `raw_page.html` (raw HTML capture)
- **`scrape_10_students.py`** → `students.csv` (10 students only)
- **`scrape_students.py`** → `students.csv` (full data extraction)
- **`app.py`** → `http://localhost:8000` (web interface)
- **`reset_data.py`** → Empty `students.csv` (fresh start)

### Expected Results
- **Raw HTML**: ~12 students from one page
- **10-Student Scraping**: Exactly 10 students from one college
- **Full Scraping**: 3,000+ students from all 14 colleges
- **Web Interface**: Searchable, filterable student directory

## 📄 License

This project is for educational and recruiting purposes. Respect Yale's terms of service and use responsibly.

---

**Built with ❤️ for Y/CS Recruiting**


# Quick 10-student scraping (perfect for testing)
python scrape_10_students.py

# Full scraping (all colleges)
python scrape_students.py

# Raw HTML capture
python scraper_raw.py