# Facebook Profile & Reels Crawler

**A modular Python-based web crawler for collecting publicly visible Facebook profile information and Reel metadata.**

\<p align="center">   \<img src="[https://img.shields.io/badge/Python-3.9+-blue?logo=python&logoColor=white](https://img.shields.io/badge/Python-3.9+-blue?logo=python\&logoColor=white)" alt="Python">   \<img src="[https://img.shields.io/badge/Playwright-Automation-2EAD33?logo=playwright&logoColor=white](https://img.shields.io/badge/Playwright-Automation-2EAD33?logo=playwright\&logoColor=white)" alt="Playwright">   \<img src="[https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite&logoColor=white](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite\&logoColor=white)" alt="SQLite">   \<img src="[https://img.shields.io/badge/Tests-12%20Passed-success?logo=pytest](https://img.shields.io/badge/Tests-12%20Passed-success?logo=pytest)" alt="Tests"> \</p>

---

## Overview

The **Facebook Profile & Reels Crawler** is a Python application designed to automate the collection of publicly visible information from multiple Facebook profiles and their Reels sections.

Built using Playwright, the application navigates Facebook profile pages, extracts available profile information, discovers publicly rendered Reel cards, and stores the collected information in structured JSON files and an SQLite database.

The project follows a modular architecture that separates browser automation, data extraction, and storage. It also incorporates duplicate handling, checkpoint-based progress tracking, and consolidated crawl reporting.

The primary objective was to build a maintainable crawler that can process multiple profiles while handling dynamically rendered content and variations in the information available across profiles.

## Key Features

### 1. Multi-Profile Crawling

- Process multiple Facebook profile URLs through centralized configuration.
- Navigate profiles using Playwright browser automation.
- Maintain separate crawling progress for individual profiles.

### 2. Profile Information Extraction

- Extract publicly available profile names.
- Collect available bio and profile details.
- Extract follower information when available.

### 3. Reel Metadata Extraction

- Discover publicly rendered Reel cards.
- Extract Reel IDs and Reel URLs.
- Collect thumbnail URLs.
- Capture visible count text from Reel cards.
- Extract captions, timestamps, and engagement information when available.

### 4. Post Information Extraction

- Extract available post text.
- Collect timestamps and author information.
- Capture available engagement details.
- Extract associated media information when accessible.

### 5. Data Storage and Management

- Export structured records to JSON.
- Persist extracted data using SQLite and SQLAlchemy.
- Handle duplicate records using content identifiers.
- Support batch database operations.
- Maintain checkpoints for crawl progress.
- Generate consolidated crawl reports.

## System Architecture

The application follows a modular crawling and data-processing pipeline.

```mermaid
flowchart TD
    A["Profile URLs - config.py"] --> B["Browser Manager - Playwright"]
    B --> C["Profile Navigation"]
    C --> D["Profile Extractor"]
    C --> E["Posts & Reels Crawler"]
    E --> F["Post Extractor"]
    E --> G["Reel Grid Extractor"]
    D --> H["Structured Data"]
    F --> H
    G --> H
    H --> I["Duplicate Handling"]
    I --> J["JSON Exporter"]
    I --> K["SQLite Database"]
    I --> L["Checkpoint Manager"]
    J --> M["Crawl Report"]
    K --> M
```

### Crawling Workflow

1. Read the configured Facebook profile URLs from `config.py`.
2. Initialize the Playwright browser session.
3. Navigate to each Facebook profile.
4. Extract available profile information.
5. Navigate to the profile's Posts and Reels sections.
6. Discover visible content and extract available metadata.
7. Normalize the extracted information.
8. Check for duplicate records.
9. Store the records in JSON and SQLite.
10. Update crawl checkpoints and generate a crawl report.

## Technology Stack

| Technology    | Purpose                     |
| ------------- | --------------------------- |
| Python        | Core application logic      |
| Playwright    | Browser automation          |
| BeautifulSoup | HTML parsing                |
| SQLite        | Persistent data storage     |
| SQLAlchemy    | Database operations and ORM |
| JSON          | Structured data export      |
| pytest        | Automated testing           |
| python-dotenv | Environment configuration   |

## Project Structure

```text
Facebook-profile-crawler/
│
├── config.py
├── main.py
│
├── crawler/
│   ├── __init__.py
│   ├── browser.py
│   ├── profile_crawler.py
│   ├── post_crawler.py
│   ├── scroll_manager.py
│   └── url_resolver.py
│
├── extractors/
│   ├── profile_extractor.py
│   ├── post_extractor.py
│   ├── reel_grid_extractor.py
│   └── video_extractor.py
│
├── downloader/
│   ├── image_downloader.py
│   └── video_downloader.py
│
├── models/
│   ├── profile.py
│   └── post.py
│
├── storage/
│   ├── checkpoint.py
│   ├── database.py
│   └── json_exporter.py
│
├── diagnostics/
│   ├── inspect_all_scrollables.py
│   ├── inspect_facebook_page.py
│   ├── inspect_reel_pagination.py
│   ├── inspect_saved_posts.py
│   ├── inspect_scroll_ancestors.py
│   ├── test_direct_scroll.py
│   ├── test_reel_grid_live.py
│   ├── test_scroll_interaction.py
│   └── test_window_scroll.py
│
├── tests/
│   ├── test_checkpoint.py
│   ├── test_database.py
│   ├── test_database_batch.py
│   ├── test_json_exporter.py
│   └── test_url_resolver.py
│
├── data/
│   └── sample/
│       ├── profile.json
│       ├── posts.json
│       └── reels.json
│
├── screenshots/
│   ├── crawler_execution.png
│   ├── reel_metadata.png
│   └── test_results.png
│
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

*Note: The `data/sample/` and `screenshots/` directories contain representative examples and documentation images. Add the corresponding files before publishing the repository.*

### Module Responsibilities

| Module         | Responsibility                                                                              |
| -------------- | ------------------------------------------------------------------------------------------- |
| `crawler/`     | Browser initialization, profile navigation, content crawling, scrolling, and URL resolution |
| `extractors/`  | Extract profile information, post details, Reel metadata, and available video information   |
| `downloader/`  | Image and video downloading functionality                                                   |
| `models/`      | Define structured profile and post data models                                              |
| `storage/`     | Manage JSON exports, SQLite operations, and crawl checkpoints                               |
| `diagnostics/` | Inspect browser pages, scrolling behaviour, and Reel pagination                             |
| `tests/`       | Validate URL resolution, database operations, checkpointing, and JSON exports               |
| `config.py`    | Store crawler configuration and profile URLs                                                |
| `main.py`      | Application entry point                                                                     |

## Installation and Setup

### Prerequisites

- Python 3.9 or later
- pip package manager
- Chromium browser installed through Playwright
- Access to publicly available Facebook content

### 1. Clone the Repository

```bash
git clone https://github.com/saralTripathi/Facebook-profile-crawler.git

cd Facebook-profile-crawler
```

### 2. Create a Virtual Environment

```bash
python3 -m venv venv
```

Activate the environment.

**macOS / Linux**

```bash
source venv/bin/activate
```

**Windows**

```bash
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

Install the Playwright Chromium browser:

```bash
playwright install chromium
```

### 4. Configure Profile URLs

Update the Facebook profile URLs and relevant crawler settings in `config.py`.

Keep browser session information, cookies, and credentials private. Never commit them to the GitHub repository.

### 5. Run the Crawler

```bash
python main.py
```

The application processes the configured profiles and stores the extracted information in the configured output directory.

## Output and Data Storage

The crawler stores extracted information in two formats:

- JSON files for structured exports.
- SQLite database for persistent storage.

### JSON Output Structure

Each profile has its own output directory.

```text
data/
│
├── crawl_report.json
│
└── profiles/
    └── <profile_name>/
        ├── profile.json
        ├── posts.json
        ├── reels.json
        ├── <profile_name>_checkpoint.json
        ├── <profile_name>_posts_checkpoint.json
        └── <profile_name>_reels_checkpoint.json
```

### Output File Description

| File                | Description                                         |
| ------------------- | --------------------------------------------------- |
| `profile.json`      | Extracted profile information                       |
| `posts.json`        | Extracted post records, when available              |
| `reels.json`        | Discovered Reel grid records and available metadata |
| Profile checkpoint  | Tracks profile crawling progress                    |
| Posts checkpoint    | Tracks Posts section progress                       |
| Reels checkpoint    | Tracks Reels section progress                       |
| `crawl_report.json` | Consolidated crawl execution summary                |
| `crawler.db`        | Persistent SQLite database                          |

### Sample Reel Metadata

The following example illustrates the type of metadata collected for a Reel:

```json
{
  "post_id": "1168813099459069",
  "author": "Example Profile",
  "permalink": "https://www.facebook.com/reel/1168813099459069/",
  "post_type": "reel",
  "post_text": "Example Reel caption",
  "thumbnail_url": null,
  "engagement": {
    "reactions": 302,
    "comments": null,
    "shares": null
  },
  "extraction_status": "grid_metadata_only"
}
```

*This is an illustrative example. Actual fields and values depend on the information exposed by Facebook and the extractor.*

### SQLite Database

The application also stores extracted records in an SQLite database using SQLAlchemy.

The storage layer supports structured database operations, batch processing, and duplicate handling.

## Execution Results

The crawler was tested against eight Facebook profiles provided for the assignment.

### Latest Reported Execution

| Metric                          | Result |
| ------------------------------- | -----: |
| Total profiles processed        |      8 |
| Successfully processed profiles |      8 |
| Failed profiles                 |      0 |
| Reel grid records collected     |    418 |
| Extracted post records          |      1 |
| Automated tests passed          |  12/12 |

### Automated Test Results

The automated test suite was executed using:

```bash
python -m pytest tests/ -q
```

Output:

```text
............                                                             [100%]

12 passed in 0.41s
```

### Python Syntax Validation

The following command was also executed:

```bash
python -m py_compile main.py crawler/post_crawler.py
```

The command completed successfully without reporting syntax errors.

**Results clarification:** The 418 Reel records represent metadata discovered from publicly rendered Reel cards during the reported execution. They do not represent 418 downloaded video files or complete historical Reel coverage for the profiles.

## Engineering Considerations

During development, I worked on addressing several practical challenges associated with browser-based crawling.

### Dynamic Content Handling

Facebook pages load content dynamically. Playwright is used to interact with rendered browser content and navigate profile sections.

### Modular Architecture

Browser management, crawling, extraction, and storage are separated into individual modules to improve maintainability.

### Duplicate Prevention

Reel identifiers are used to identify records and help prevent duplicate entries.

### Batch Database Operations

Extracted records can be persisted through database batch operations instead of relying exclusively on individual inserts.

### Checkpoint Management

Separate checkpoints help maintain progress across profiles and crawling sections.

### Variable Data Availability

Not every profile or Reel exposes the same information. The crawler extracts available fields without assuming that every record contains complete metadata.

## Limitations

- Extraction is limited to information publicly rendered and accessible to the active browser session.
- Facebook may change its page structure, selectors, and content-loading behaviour.
- Some Reel cards expose only partial metadata.
- Direct video URLs and downloadable video files are not guaranteed.
- Scrolling through visible content does not guarantee complete historical profile coverage.
- The current execution results should not be interpreted as proof of production-scale performance.
- Large-scale workloads require additional performance, reliability, and concurrency testing.

## Future Improvements

There are several areas where the application can be extended:

- Improve Reel pagination and content discovery.
- Introduce controlled concurrency for processing multiple profiles.
- Strengthen retry and recovery mechanisms.
- Add structured logging and monitoring.
- Expand integration and end-to-end test coverage.
- Benchmark performance against larger datasets.
- Improve extraction consistency across different profile layouts.
- Further optimize storage and processing for larger workloads.

The current implementation provides a modular foundation for profile and Reel metadata collection, with further engineering required for production-scale crawling.

## Responsible Use

This project is intended for legitimate research and development involving publicly accessible information.

Users should respect Facebook's terms of service, applicable privacy laws, access restrictions, and reasonable request limits.

The crawler should not be used to bypass authentication, access controls, or platform protections.

## Author

**Saral Tripathi**

- GitHub: [@saralTripathi](https://github.com/saralTripathi)
- Repository: [Facebook Profile & Reels Crawler](https://github.com/saralTripathi/Facebook-profile-crawler)

---

\<p align="center">   \<b>Built with Python, Playwright, and SQLite.\</b> \</p>
