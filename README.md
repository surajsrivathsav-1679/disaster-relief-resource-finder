# Disaster Relief Resource Finder

A centralized, high-contrast **Python + Flask + SQLAlchemy + SQLite** web application built for rapid discovery and crowdsourced tracking of emergency relief resources (Food, Water, Shelter, Medical Aid).

**Academic Project:** 22CSE58 — Mini Project - II (2025–26), Dept. of CSE, New Horizon College of Engineering (NHCE)  
**Team:** K.V. Suraj Srivathsav (`1NH23CS107`), Tamil Muzzaffar Q (`1NH24CS425`)  
**Reviewer:** Ms. A. Yasaswi, Sr. Asst. Professor

## Features

- **Centralized Resource Hub (`/`)** — Quick search bar, color-coded category buttons (Food, Water, Shelter, Medical), live availability summary, and emergency helplines.
- **Search & Filter (`/search`)** — Case-insensitive keyword search across name, location, and description, combined with category and status filters plus a fallback "No Results" view.
- **Crowdsourced Contributions (`/add`)** — Validated submission form to publish new relief resources directly to SQLite.
- **Real-Time Status Transparency** — Inline one-click status updates (`Available`, `Low Stock`, `Out of Stock`) and community verification confirmations (`Verify`).
- **Full CRUD Management** — Edit (`/resource/<id>/edit`) and remove (`/resource/<id>/delete`) listings, plus a read-only JSON endpoint (`/api/resources`).
- **Offline-Ready High-Contrast UI** — Mobile-responsive, zero-CDN CSS stylesheet and inline SVG icons designed for low-connectivity, high-stress emergency environments.

## Project Structure

```text
Disaster Relief Resource Finder/
├── app.py                  # Flask controller, routes, validation, seed data
├── models.py               # SQLAlchemy ORM schema (Resource model)
├── requirements.txt        # Python dependencies
├── static/
│   ├── css/style.css       # High-contrast responsive stylesheet
│   └── js/app.js           # Progressive enhancements
├── templates/
│   ├── base.html           # Shared layout, helpline bar, nav, footer
│   ├── index.html          # Landing page & category quick access
│   ├── results.html        # Dynamic search & filter results
│   ├── add.html            # Add new resource form
│   ├── edit.html           # Edit resource form
│   ├── error.html          # 404 / 500 error page
│   └── _resource_card.html # Reusable color-coded resource card
└── tests/
    └── test_app.py         # Unit, integration, and end-to-end tests
```

## Quick Start

```bash
# 1. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate      # On Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the application
python app.py
```

Open **http://127.0.0.1:5000** in your browser. On first launch, `disaster_relief.db` is created automatically and populated with sample Bengaluru/NHCE relief listings.

## Running Tests

```bash
venv/bin/python -m unittest discover -s tests -v
```
