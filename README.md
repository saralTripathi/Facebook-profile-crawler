# Facebook Profile & Reels Crawler

**A modular Python-based crawler for collecting publicly accessible Facebook profile information, post metadata, Reel metadata, and associated thumbnail images.**

<p align="left">
  ![Python](https://img.shields.io/badge/Python-3.9+-blue?logo=python)
  ![Playwright](https://img.shields.io/badge/Playwright-Browser%20Automation-2EAD33?logo=playwright)
  ![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite)
  ![Status](https://img.shields.io/badge/Project-Assignment%20Implementation-success)
</p>

---

## 1. Project Overview

The **Facebook Profile & Reels Crawler** is a Python application developed to collect publicly accessible information from multiple Facebook profiles and their Posts and Reels sections.

The application uses Playwright for browser automation and a modular extraction pipeline to navigate profile pages, identify available content, extract structured metadata, and save the results in JSON files and an SQLite database.

The system also includes:

- Profile information extraction.
- Independent Posts and Reels crawling.
- Reel thumbnail image downloading.
- Duplicate record handling.
- Checkpoint-based progress tracking.
- Scroll retry and recovery mechanisms.
- Structured JSON exports.
- Consolidated execution statistics.

The project was developed with a focus on maintainability, controlled browser automation, structured data collection, and transparent reporting of extraction limitations.

## 2. Assignment Objectives

The implementation addresses the following objectives:

| Requirement | Implementation |
|---|---|
| Multi-profile processing | Centralized profile configuration and sequential crawling |
| Profile information | Extract available profile details |
| Posts collection | Extract publicly rendered post information |
| Reels collection | Discover Reel cards and available metadata |
| Media handling | Download accessible Reel thumbnail images |
| Structured output | Separate JSON files for each profile and content section |
| Recovery | Checkpoint-based progress tracking and scroll recovery |
| Reliability | Duplicate handling, retries, and error reporting |
| Documentation | Setup instructions, architecture, execution and limitations |

## 3. Key Features

### 3.1 Multi-Profile Crawling

- Supports multiple profile URLs through `config.py`.
- Reuses one browser session while processing configured profiles.
- Maintains separate output directories for individual profiles.
- Handles profile-level errors without intentionally stopping the entire processing loop.

### 3.2 Profile Information Extraction

Extracts available publicly rendered profile information, such as:

- Profile identifier.
- Profile name.
- Bio and description, when available.
- Follower information, when accessible.
- Other supported profile attributes.

The exact fields depend on the information exposed by the profile page.

### 3.3 Posts Metadata Extraction

The Posts crawler collects available information from publicly rendered post content, including:

- Post identifiers.
- Post text and captions.
- Author information.
- Timestamps.
- Available engagement information.
- Associated media information, when accessible.

Post extraction is dependent on the content rendered during the crawl session.

### 3.4 Reels Metadata Extraction

The Reel grid extractor identifies publicly rendered Reel cards and collects available metadata, including:

- Reel identifiers.
- Reel URLs.
- Thumbnail URLs.
- Visible captions or text.
- Available engagement or count information.
- Other supported metadata fields.

**Important:** Discovering a Reel card does not mean its original video file has been extracted or downloaded.

### 3.5 Reel Thumbnail Image Downloading

The image downloader:

- Reads Reel metadata from `reels.json`.
- Identifies available thumbnail image URLs.
- Downloads accessible images.
- Organizes images by profile and Reel identifier.
- Updates JSON metadata with local paths and download status.
- Skips previously downloaded images where valid local files already exist.

### 3.6 Video Downloading

A separate video downloader is included to handle direct video URLs when they are available in the extracted metadata.

However, the current Reel grid extraction process does not consistently expose direct video URLs.

Consequently, actual Reel video downloading is not currently verified as a working end-to-end feature.

The downloader records unavailable URLs and download failures rather than reporting unsuccessful downloads as successful.

### 3.7 Checkpoint and Recovery

The crawler includes checkpoint-based progress tracking to support recovery from interrupted crawling sessions.

Implemented mechanisms include:

- Separate progress tracking for profile, Posts, and Reels sections.
- Saving crawl progress.
- Scroll retry handling.
- Best-effort feed position recovery.
- Duplicate prevention when processing previously discovered records.
- Explicit crawl status reporting.

Recovery is best-effort. It does not guarantee restoration of the exact browser scroll position or complete historical coverage.

## 4. System Architecture

The project follows a modular architecture that separates browser automation, extraction, downloading, and storage.

```mermaid
flowchart TD
    A["Profile URLs<br/>config.py"] --> B["Main Application<br/>main.py"]
    B --> C["Browser Manager<br/>Playwright"]
    C --> D["Profile Crawler"]
    C --> E["Post Crawler"]
    D --> F["Profile Extractor"]
    E --> G["Post Extractor"]
    E --> H["Reel Grid Extractor"]
    H --> I["Reel Metadata"]
    G --> J["Post Metadata"]
    F --> K["Profile Metadata"]
    I --> L["Image Downloader"]
    I --> M["Video Downloader"]
    K --> N["JSON Export"]
    J --> N
    I --> N
    L --> O["Downloaded Media"]
    M --> O
    N --> P["SQLite / Checkpoints"]
```

### Crawling Workflow

1. Load profile URLs and crawler settings from `config.py`.
2. Initialize the Playwright browser session.
3. Navigate to each configured profile.
4. Extract available profile information.
5. Crawl the Posts section independently.
6. Crawl the Reels section independently.
7. Extract and normalize available metadata.
8. Apply duplicate handling and update stored records.
9. Download accessible Reel thumbnail images.
10. Attempt video downloads when direct URLs are available.
11. Update checkpoints and execution statistics.
12. Continue processing the remaining configured profiles.

## 5. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Playwright | Browser automation |
| BeautifulSoup | HTML parsing |
| SQLite | Persistent data storage |
| SQLAlchemy | Database operations |
| JSON | Structured data export |
| pytest | Automated testing |
| certifi | SSL certificate verification |
| python-dotenv | Environment configuration |

## 6. Project Structure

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
│   ├── __init__.py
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
│
├── tests/
│
├── data/
│   └── profiles/
│       └── <profile_id>/
│           ├── profile.json
│           ├── posts.json
│           ├── reels.json
│           └── media/
│
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

*The `data/profiles/` directory is generated during execution. The exact generated files depend on the crawler configuration and available profile content.*

### Module Responsibilities

| Module | Responsibility |
|---|---|
| `crawler/` | Browser initialization, navigation, scrolling, and crawling |
| `extractors/` | Profile, post, Reel, and available video information extraction |
| `downloader/` | Reel thumbnail and direct video URL downloading |
| `models/` | Structured data models |
| `storage/` | JSON export, database persistence, and checkpoints |
| `diagnostics/` | Browser and scrolling diagnostics |
| `tests/` | Automated validation |
| `config.py` | Profile URLs and crawler configuration |
| `main.py` | Application entry point |

## 7. Installation and Setup

### Prerequisites

- Python 3.9 or later.
- pip.
- macOS, Linux, or Windows.
- Chromium installed through Playwright.
- Authorized access to the content being processed.

### Step 1: Clone the Repository

```bash
git clone https://github.com/saralTripathi/Facebook-profile-crawler.git

cd Facebook-profile-crawler
```

### Step 2: Create a Virtual Environment

```bash
python3 -m venv venv
```

Activate it.

**macOS / Linux**

```bash
source venv/bin/activate
```

**Windows**

```bash
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

Install the Playwright Chromium browser:

```bash
playwright install chromium
```

### Step 4: Configure Profile URLs

Open `config.py` and configure the profile URLs:

```python
FACEBOOK_PROFILES = [
    "PROFILE_URL_1",
    "PROFILE_URL_2",
    "PROFILE_URL_3",
]
```

Add the remaining assigned profile URLs as required.

Configure the browser and output settings in the same file.

Keep cookies, browser sessions, credentials, and other sensitive information private. Never commit them to the repository.

### Step 5: Run the Application

```bash
python main.py
```

The application processes all configured profiles sequentially and saves the extracted data under:

```text
data/profiles/
```

## 8. Output and Data Organization

The crawler maintains separate output directories for individual profiles.

### Output Directory

```text
data/
│
└── profiles/
    │
    ├── <profile_id_1>/
    │   ├── profile.json
    │   ├── posts.json
    │   ├── reels.json
    │   │
    │   └── media/
    │       ├── reels/
    │       │   └── <reel_id>/
    │       │       ├── image_001.jpg
    │       │       └── image_002.jpg
    │       │
    │       └── videos/
    │           └── <reel_id>/
    │
    ├── <profile_id_2>/
    │   ├── profile.json
    │   ├── posts.json
    │   ├── reels.json
    │   └── media/
    │
    └── ...
```

### Output File Description

| File or Directory | Description |
|---|---|
| `profile.json` | Available profile information |
| `posts.json` | Extracted post records |
| `reels.json` | Reel grid records and available metadata |
| `media/reels/` | Downloaded Reel thumbnail images |
| `media/videos/` | Location for successfully downloaded videos |
| Checkpoint files | Saved crawling progress, when generated |

### Media and Metadata Relationship

Downloaded images are organized using the corresponding Reel identifier.

The `reels.json` metadata is updated with information such as:

- `local_path`
- `download_status`
- `downloaded_bytes`
- `download_error`, when applicable

For video records, the downloader similarly records the download status when a direct video URL is available.

This allows metadata and downloaded media to remain associated with their corresponding Reel records.

## 9. Execution Results

### Latest Reported Eight-Profile Crawl

The latest reported execution processed all eight configured profiles.

| Metric | Reported Result |
|---|---:|
| Configured profiles | 8 |
| Successfully processed profiles | 8 |
| Failed profiles | 0 |
| Posts records returned | 3 |
| Reel grid records returned | 590 |
| Reel thumbnail images downloaded in this run | 286 |
| Previously available thumbnail images | 304 |
| Thumbnail download failures | 0 |
| Actual video files downloaded | 0 |

**Result interpretation:**

- The 590 Reel records represent discovered Reel grid metadata, not downloaded video files.
- The 286 images were newly downloaded during this run.
- The 304 skipped images were already available locally.
- Direct video URLs were unavailable in the current extraction results, so no actual Reel video files were downloaded.
- The reported records represent the content discovered during the crawl, not the complete historical content of each profile.

These figures are execution observations, not guarantees of complete profile coverage or production-scale performance.

### Automated Tests

Run the automated test suite using:

```bash
python -m pytest tests/ -q
```

The command reports the current test results.

Validate Python syntax using:

```bash
python -m py_compile main.py
```

Test results should be updated in this README whenever the test suite changes.

## 10. Reliability and Engineering Decisions

### Reusing a Browser Session

A single browser session is reused across configured profiles to avoid repeatedly initializing the browser.

### Independent Posts and Reels Crawling

Posts and Reels are processed separately to maintain independent extraction and checkpoint progress.

### Duplicate Handling

Record identifiers are used to identify previously discovered content and reduce duplicate entries.

### Controlled Scrolling

The crawler uses scrolling and retry mechanisms to discover dynamically rendered content.

### Checkpoint-Based Recovery

Progress is persisted so that interrupted crawling can resume on a best-effort basis.

### Separate Media Downloading

Image and video download logic is separated from metadata extraction. This keeps the extraction pipeline independent of media download success.

### Error Isolation

Profile-level and media-download errors are handled separately so that an image or video download failure does not automatically terminate the entire multi-profile workflow.

## 11. Known Limitations

The current implementation has the following limitations:

1. **Dynamic page structure:** Facebook can change its page layout, selectors, and content-loading behaviour.
2. **Partial extraction:** Some fields may be unavailable or hidden from the rendered page.
3. **Historical coverage:** Reaching a scroll limit or encountering a stalled feed does not prove that the entire historical feed has been collected.
4. **Post availability:** Some profiles may return few or no accessible Posts records.
5. **Video extraction:** The current Reel grid extractor does not consistently provide direct video URLs. Actual video downloading is therefore not verified.
6. **Thumbnail versus original media:** Downloaded Reel images are thumbnail images, not necessarily original Reel video content.
7. **Recovery precision:** Checkpoint recovery uses best-effort scroll restoration rather than exact browser-state restoration.
8. **Scale validation:** The architecture is modular and supports multiple configured profiles, but large-scale throughput and concurrency have not yet been benchmarked.

## 12. Scalability Considerations

The project uses a modular design to make future scaling easier.

Potential extensions include:

- Introducing a task queue for profile-level workloads.
- Separating browser workers from data-processing workers.
- Adding controlled concurrency with appropriate rate limits.
- Using centralized persistent storage for larger datasets.
- Improving retry policies and failure tracking.
- Adding structured logs and monitoring.
- Benchmarking performance against larger profile collections.

The current implementation processes profiles sequentially. Support for thousands of profiles and tens of thousands of records would require additional load testing, resource management, and reliability improvements.

## 13. Responsible Use

This project is intended for legitimate research and development involving publicly accessible information and authorized access.

Users should:

- Respect Facebook's terms of service and applicable privacy laws.
- Use reasonable request rates and avoid excessive requests.
- Respect authentication requirements and access restrictions.
- Avoid bypassing CAPTCHAs, platform protections, or access controls.
- Stop crawling when access is restricted or the platform indicates that activity should cease.
- Protect collected information and avoid exposing private user data.

The implementation does not claim to bypass platform protections or guarantee uninterrupted access.

## 14. Assignment Deliverables

The project submission consists of three components:

| Deliverable | Description |
|---|---|
| Source code | GitHub repository containing implementation and README |
| Crawled data | ZIP archive containing structured JSON metadata and downloaded media for all assigned profiles |
| Demo recording | Screen recording of the crawler running on one profile, with a maximum duration of five minutes |

### Crawled Data Archive

The generated output is located at:

```text
data/profiles/
```

To package the collected data:

```bash
zip -r crawled_data_all_profiles.zip data/profiles/
```

The archive should preserve the profile directory structure and include the available JSON metadata and downloaded media.

The ZIP archive can be submitted separately from the source-code repository.

## 15. Future Improvements

- Improve content discovery and pagination reliability.
- Expand post and media extraction coverage.
- Investigate supported and authorized video URL availability.
- Introduce controlled concurrency and task scheduling.
- Improve checkpoint restoration and retry strategies.
- Add integration and end-to-end tests.
- Implement execution monitoring and structured logging.
- Benchmark performance on larger datasets.

## 16. Author

**Saral Tripathi**

- GitHub: [@saralTripathi](https://github.com/saralTripathi)
- Project Repository: [Facebook Profile & Reels Crawler](https://github.com/saralTripathi/Facebook-profile-crawler)

---

**Built with Python, Playwright, SQLite, and a modular data extraction pipeline.**
