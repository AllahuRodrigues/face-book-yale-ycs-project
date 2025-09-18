#!/usr/bin/env python3
"""
Yale Facebook Scraper Web Application

This is the main entry point that provides both scraping capabilities
and a web UI to view the scraped student data.

Usage:
    python app.py
"""

import asyncio
import os
import csv
import logging
from pathlib import Path
from typing import List, Dict, Optional

from fastapi import FastAPI, Request, Query, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import uvicorn

from scrape_students import YaleFacebookScraper

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# FastAPI app setup
app = FastAPI(
    title="Yale Facebook Scraper",
    description="Scrape and view Yale student directory data",
    version="1.0.0"
)

# Templates setup
templates_dir = Path("templates")
templates_dir.mkdir(exist_ok=True)
templates = Jinja2Templates(directory=str(templates_dir))

# Static files setup
static_dir = Path("static")
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

CSV_FILE = "students.csv"

class StudentDatabase:
    """Simple CSV-based student database"""
    
    def __init__(self, csv_file: str = CSV_FILE):
        self.csv_file = csv_file
    
    def load_students(self) -> List[Dict]:
        """Load all students from CSV"""
        if not os.path.exists(self.csv_file):
            return []
        
        students = []
        try:
            with open(self.csv_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    students.append(row)
        except Exception as e:
            logger.error(f"Error loading students: {e}")
            return []
        
        return students
    
    def search_students(self, 
                       query: str = "", 
                       college: str = "", 
                       class_year: str = "", 
                       major: str = "") -> List[Dict]:
        """Search students with filters"""
        students = self.load_students()
        
        if not students:
            return []
        
        # Apply filters
        filtered = []
        for student in students:
            # Text search in name
            if query and query.lower() not in student.get('name', '').lower():
                continue
            
            # College filter
            if college and college != student.get('college', ''):
                continue
            
            # Class year filter
            if class_year and class_year != student.get('class_year', ''):
                continue
            
            # Major filter (partial match)
            if major and major.lower() not in student.get('major', '').lower():
                continue
            
            filtered.append(student)
        
        return filtered
    
    def get_filter_options(self) -> Dict:
        """Get unique values for filter dropdowns"""
        students = self.load_students()
        
        colleges = sorted(set(s.get('college', '') for s in students if s.get('college')))
        class_years = sorted(set(s.get('class_year', '') for s in students if s.get('class_year')))
        majors = sorted(set(s.get('major', '') for s in students if s.get('major')))
        
        return {
            'colleges': colleges,
            'class_years': class_years,
            'majors': majors
        }

# Initialize database
db = StudentDatabase()

@app.get("/", response_class=HTMLResponse)
async def home(
    request: Request,
    search: str = Query("", description="Search student names"),
    college: str = Query("", description="Filter by college"),
    class_year: str = Query("", description="Filter by class year"),
    major: str = Query("", description="Filter by major")
):
    """Main page displaying student data with search and filters"""
    
    # Load students with filters
    students = db.search_students(
        query=search,
        college=college,
        class_year=class_year,
        major=major
    )
    
    # Get filter options
    filter_options = db.get_filter_options()
    
    return templates.TemplateResponse("index.html", {
        "request": request,
        "students": students,
        "total_count": len(db.load_students()),
        "filtered_count": len(students),
        "search": search,
        "selected_college": college,
        "selected_class_year": class_year,
        "selected_major": major,
        "filter_options": filter_options
    })

@app.post("/scrape")
async def trigger_scrape(
    background_tasks: BackgroundTasks,
    all_colleges: bool = True,
    max_pages: int = 20
):
    """Trigger a new scraping session"""
    
    async def run_scraper():
        try:
            # Clear existing data for fresh start
            with open(CSV_FILE, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["name", "college", "class_year", "major", "bio", "source_url", "scraped_at"])
            
            scraper = YaleFacebookScraper()
            students = await scraper.run_full_scrape(max_pages=max_pages, all_colleges=all_colleges)
            logger.info(f"Background scraping completed successfully with {len(students)} students")
        except Exception as e:
            logger.error(f"Background scraping failed: {e}")
    
    background_tasks.add_task(run_scraper)
    
    scope = "all colleges" if all_colleges else "current college"
    return {
        "status": "success",
        "message": f"Comprehensive scraping started for {scope}. This will take several minutes. Check logs for progress."
    }

@app.post("/scrape/single")
async def trigger_single_college_scrape(background_tasks: BackgroundTasks):
    """Trigger scraping for just the current college (faster)"""
    
    async def run_scraper():
        try:
            scraper = YaleFacebookScraper()
            students = await scraper.run_full_scrape(max_pages=10, all_colleges=False)
            logger.info(f"Single college scraping completed with {len(students)} students")
        except Exception as e:
            logger.error(f"Single college scraping failed: {e}")
    
    background_tasks.add_task(run_scraper)
    
    return {
        "status": "success",
        "message": "Single college scraping started. Check logs for progress."
    }

@app.get("/api/students")
async def api_students(
    search: str = Query("", description="Search student names"),
    college: str = Query("", description="Filter by college"),
    class_year: str = Query("", description="Filter by class year"),
    major: str = Query("", description="Filter by major")
):
    """API endpoint to get student data as JSON"""
    
    students = db.search_students(
        query=search,
        college=college,
        class_year=class_year,
        major=major
    )
    
    return {
        "students": students,
        "total": len(students)
    }

@app.get("/api/stats")
async def api_stats():
    """API endpoint for statistics"""
    students = db.load_students()
    filter_options = db.get_filter_options()
    
    return {
        "total_students": len(students),
        "colleges": len(filter_options['colleges']),
        "class_years": len(filter_options['class_years']),
        "majors": len(filter_options['majors']),
        "filter_options": filter_options
    }

def create_html_template():
    """Create the HTML template if it doesn't exist"""
    template_path = templates_dir / "index.html"
    
    if template_path.exists():
        return
    
    html_content = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Yale Facebook Directory</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.7.2/font/bootstrap-icons.css" rel="stylesheet">
    <style>
        .search-card {
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            border: none;
        }
        .student-card {
            transition: transform 0.2s;
            border: none;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        .student-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        }
        .yale-blue {
            background-color: #00356b;
            color: white;
        }
        .stats-badge {
            background-color: #f8f9fa;
            border: 1px solid #dee2e6;
        }
        .major-tag {
            background-color: #e3f2fd;
            color: #1976d2;
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 0.8em;
        }
        .year-badge {
            background-color: #f3e5f5;
            color: #7b1fa2;
        }
    </style>
</head>
<body class="bg-light">
    <nav class="navbar navbar-expand-lg yale-blue">
        <div class="container">
            <a class="navbar-brand" href="/">
                <i class="bi bi-mortarboard"></i>
                Yale Facebook Directory
            </a>
            <div class="navbar-nav ms-auto">
                <span class="navbar-text">
                    <i class="bi bi-people"></i>
                    {{ total_count }} Total Students
                </span>
            </div>
        </div>
    </nav>

    <div class="container mt-4">
        <!-- Search and Filters -->
        <div class="card search-card mb-4">
            <div class="card-body">
                <form method="get" action="/">
                    <div class="row g-3">
                        <div class="col-md-3">
                            <label for="search" class="form-label">Search Names</label>
                            <input type="text" class="form-control" id="search" name="search" 
                                   value="{{ search }}" placeholder="Enter student name...">
                        </div>
                        <div class="col-md-3">
                            <label for="college" class="form-label">College</label>
                            <select class="form-select" id="college" name="college">
                                <option value="">All Colleges</option>
                                {% for college_option in filter_options.colleges %}
                                <option value="{{ college_option }}" 
                                    {% if college_option == selected_college %}selected{% endif %}>
                                    {{ college_option }}
                                </option>
                                {% endfor %}
                            </select>
                        </div>
                        <div class="col-md-2">
                            <label for="class_year" class="form-label">Class Year</label>
                            <select class="form-select" id="class_year" name="class_year">
                                <option value="">All Years</option>
                                {% for year in filter_options.class_years %}
                                <option value="{{ year }}" 
                                    {% if year == selected_class_year %}selected{% endif %}>
                                    '{{ year }}
                                </option>
                                {% endfor %}
                            </select>
                        </div>
                        <div class="col-md-2">
                            <label for="major" class="form-label">Major</label>
                            <input type="text" class="form-control" id="major" name="major" 
                                   value="{{ selected_major }}" placeholder="Filter by major...">
                        </div>
                        <div class="col-md-2">
                            <label class="form-label">&nbsp;</label>
                            <div class="d-grid">
                                <button type="submit" class="btn yale-blue">
                                    <i class="bi bi-search"></i> Search
                                </button>
                            </div>
                        </div>
                    </div>
                </form>
            </div>
        </div>

        <!-- Results Summary -->
        <div class="row mb-4">
            <div class="col-md-8">
                <h4>
                    <i class="bi bi-people-fill"></i>
                    Student Directory
                    {% if filtered_count != total_count %}
                        <span class="badge bg-secondary">{{ filtered_count }} of {{ total_count }}</span>
                    {% endif %}
                </h4>
            </div>
            <div class="col-md-4 text-end">
                {% if total_count == 0 %}
                <div class="btn-group" role="group">
                    <button class="btn btn-primary" onclick="triggerFullScrape()">
                        <i class="bi bi-download"></i>
                        Start Scraping All Colleges
                    </button>
                    <button class="btn btn-outline-primary" onclick="triggerSingleScrape()">
                        <i class="bi bi-arrow-clockwise"></i>
                        Quick Scrape (One College)
                    </button>
                </div>
                {% else %}
                <div class="btn-group" role="group">
                    <button class="btn btn-outline-primary" onclick="triggerFullScrape()">
                        <i class="bi bi-arrow-clockwise"></i>
                        Refresh All Data
                    </button>
                    <button class="btn btn-outline-secondary" onclick="triggerSingleScrape()">
                        <i class="bi bi-plus-circle"></i>
                        Add More Data
                    </button>
                </div>
                {% endif %}
            </div>
        </div>

        <!-- Students Grid -->
        {% if students %}
        <div class="row">
            {% for student in students %}
            <div class="col-lg-4 col-md-6 mb-4">
                <div class="card student-card h-100">
                    <div class="card-body">
                        <div class="d-flex justify-content-between align-items-start mb-2">
                            <h5 class="card-title mb-1">{{ student.name }}</h5>
                            {% if student.class_year %}
                            <span class="badge year-badge">'{{ student.class_year }}</span>
                            {% endif %}
                        </div>
                        
                        {% if student.college %}
                        <p class="text-muted mb-2">
                            <i class="bi bi-building"></i>
                            {{ student.college }}
                        </p>
                        {% endif %}
                        
                        {% if student.major %}
                        <div class="mb-2">
                            <span class="major-tag">{{ student.major }}</span>
                        </div>
                        {% endif %}
                        
                        {% if student.bio %}
                        <p class="card-text small text-muted">
                            {{ student.bio[:100] }}{% if student.bio|length > 100 %}...{% endif %}
                        </p>
                        {% endif %}
                        
                        <div class="mt-auto">
                            <small class="text-muted">
                                <i class="bi bi-clock"></i>
                                Scraped: {{ student.scraped_at[:10] }}
                            </small>
                        </div>
                    </div>
                </div>
            </div>
            {% endfor %}
        </div>
        {% else %}
        <div class="text-center py-5">
            {% if total_count == 0 %}
            <i class="bi bi-database display-1 text-muted"></i>
            <h3 class="mt-3">Welcome to Yale Facebook Scraper</h3>
            <p class="text-muted mb-4">Ready to collect student data from all Yale colleges</p>
            <div class="row justify-content-center">
                <div class="col-md-6">
                    <div class="card p-4">
                        <h5>Getting Started</h5>
                        <p class="text-muted small">Choose how you want to collect student data:</p>
                        <div class="d-grid gap-2">
                            <button class="btn btn-primary btn-lg" onclick="triggerFullScrape()">
                                <i class="bi bi-download me-2"></i>
                                Scrape All Colleges
                                <small class="d-block">Comprehensive collection (~5-10 minutes)</small>
                            </button>
                            <button class="btn btn-outline-primary" onclick="triggerSingleScrape()">
                                <i class="bi bi-lightning me-2"></i>
                                Quick Start (One College)
                                <small class="d-block">Faster collection (~1-2 minutes)</small>
                            </button>
                        </div>
                    </div>
                </div>
            </div>
            {% else %}
            <i class="bi bi-search display-1 text-muted"></i>
            <h3 class="mt-3">No students found</h3>
            <p class="text-muted">Try adjusting your search criteria.</p>
            {% endif %}
        </div>
        {% endif %}
    </div>

    <footer class="mt-5 py-4 yale-blue">
        <div class="container text-center">
            <p class="mb-0">Yale Facebook Directory Scraper | Built for Y/CS Recruiting</p>
        </div>
    </footer>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        let scrapingStatus = null;
        
        async function triggerFullScrape() {
            if (scrapingStatus === 'running') {
                alert('Scraping is already in progress. Please wait...');
                return;
            }
            
            const buttons = document.querySelectorAll('button[onclick*="Scrape"]');
            const originalStates = Array.from(buttons).map(btn => ({
                element: btn,
                text: btn.innerHTML,
                disabled: btn.disabled
            }));
            
            // Disable all scraping buttons and show loading state
            buttons.forEach(btn => {
                btn.innerHTML = '<i class="bi bi-arrow-clockwise spin"></i> Scraping All Colleges...';
                btn.disabled = true;
            });
            
            scrapingStatus = 'running';
            
            try {
                const response = await fetch('/scrape', { 
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ all_colleges: true, max_pages: 20 })
                });
                const result = await response.json();
                
                if (result.status === 'success') {
                    showScrapingProgress('Comprehensive scraping started! This will collect data from all 14 Yale colleges. Please wait 5-10 minutes...');
                    startProgressTracking(300000); // 5 minutes estimated
                } else {
                    alert('Error starting scrape: ' + result.message);
                    restoreButtons(originalStates);
                }
            } catch (error) {
                alert('Error: ' + error.message);
                restoreButtons(originalStates);
            }
        }
        
        async function triggerSingleScrape() {
            if (scrapingStatus === 'running') {
                alert('Scraping is already in progress. Please wait...');
                return;
            }
            
            const buttons = document.querySelectorAll('button[onclick*="Scrape"]');
            const originalStates = Array.from(buttons).map(btn => ({
                element: btn,
                text: btn.innerHTML,
                disabled: btn.disabled
            }));
            
            buttons.forEach(btn => {
                btn.innerHTML = '<i class="bi bi-arrow-clockwise spin"></i> Quick Scraping...';
                btn.disabled = true;
            });
            
            scrapingStatus = 'running';
            
            try {
                const response = await fetch('/scrape/single', { method: 'POST' });
                const result = await response.json();
                
                if (result.status === 'success') {
                    showScrapingProgress('Quick scraping started! Collecting data from current college...');
                    startProgressTracking(120000); // 2 minutes estimated
                } else {
                    alert('Error starting scrape: ' + result.message);
                    restoreButtons(originalStates);
                }
            } catch (error) {
                alert('Error: ' + error.message);
                restoreButtons(originalStates);
            }
        }
        
        function showScrapingProgress(message) {
            // Create progress modal or banner
            const progressDiv = document.createElement('div');
            progressDiv.id = 'scraping-progress';
            progressDiv.className = 'alert alert-info alert-dismissible position-fixed';
            progressDiv.style.cssText = 'top: 20px; right: 20px; z-index: 1050; min-width: 300px;';
            progressDiv.innerHTML = `
                <div class="d-flex align-items-center">
                    <div class="spinner-border spinner-border-sm me-2" role="status"></div>
                    <div>
                        <strong>Scraping in Progress</strong><br>
                        <small>${message}</small>
                    </div>
                </div>
            `;
            document.body.appendChild(progressDiv);
        }
        
        function startProgressTracking(estimatedTime) {
            let elapsed = 0;
            const interval = setInterval(async () => {
                elapsed += 5000; // Check every 5 seconds
                
                try {
                    const response = await fetch('/api/stats');
                    const stats = await response.json();
                    
                    if (stats.total_students > 0) {
                        clearInterval(interval);
                        scrapingStatus = 'completed';
                        
                        // Remove progress indicator
                        const progressDiv = document.getElementById('scraping-progress');
                        if (progressDiv) progressDiv.remove();
                        
                        // Show success message and reload
                        alert(`Scraping completed! Found ${stats.total_students} students. Page will reload now.`);
                        window.location.reload();
                        return;
                    }
                } catch (error) {
                    console.log('Checking progress...', error);
                }
                
                // If we've exceeded estimated time, just reload to check
                if (elapsed > estimatedTime) {
                    clearInterval(interval);
                    window.location.reload();
                }
            }, 5000);
        }
        
        function restoreButtons(originalStates) {
            scrapingStatus = null;
            originalStates.forEach(state => {
                state.element.innerHTML = state.text;
                state.element.disabled = state.disabled;
            });
        }
        
        // Add spinning animation for refresh button
        const style = document.createElement('style');
        style.textContent = `
            .spin {
                animation: spin 1s linear infinite;
            }
            @keyframes spin {
                from { transform: rotate(0deg); }
                to { transform: rotate(360deg); }
            }
        `;
        document.head.appendChild(style);
    </script>
</body>
</html>'''
    
    with open(template_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    logger.info(f"Created HTML template at {template_path}")

async def main():
    """Main function to run the application"""
    
    # Create template if needed
    create_html_template()
    
    # Ensure CSV exists with headers only (empty state)
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["name", "college", "class_year", "major", "bio", "source_url", "scraped_at"])
        logger.info("Created empty students.csv for fresh start")
    
    # Start the web server
    config = uvicorn.Config(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
    
    server = uvicorn.Server(config)
    logger.info("Starting Yale Facebook Scraper web application...")
    logger.info("Open your browser to: http://localhost:8000")
    logger.info("Click 'Start Scraping' to collect student data from all Yale colleges")
    
    await server.serve()

if __name__ == "__main__":
    asyncio.run(main())
