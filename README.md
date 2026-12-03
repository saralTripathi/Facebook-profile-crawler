# Facebook Profile & Reels Crawler

**A modular Python-based web crawler for collecting publicly accessible Facebook profile information, post metadata, Reel metadata, and associated media.**

![Python](https://img.shields.io/badge/Python-3.9+-blue?logo=python)
![Playwright](https://img.shields.io/badge/Playwright-Browser%20Automation-2EAD33?logo=playwright)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite)
![Status](https://img.shields.io/badge/Status-Assignment%20Completed-success)

---

## 1. Project Overview

The **Facebook Profile & Reels Crawler** is a modular Python application designed to collect structured information from multiple Facebook profiles.

The crawler uses Playwright for browser automation to navigate profile pages, inspect dynamically rendered content, extract available metadata, and organize the collected information into structured JSON files.

It supports separate extraction workflows for profile information, Posts, and Reels, along with media downloading, duplicate handling, checkpoint-based progress tracking, and execution reporting.

The primary engineering objective is to build a maintainable and reusable data collection pipeline that can process multiple profiles while handling dynamic page content and intermittent extraction failures.

The final assignment execution successfully processed eight configured profiles and collected profile-related records, Reel metadata, thumbnail images, and accessible Reel video files.

## 2. Assignment Objectives

The implementation addresses the following requirements:

| Requirement | Implementation |
|---|---|
| Multi-profile crawling | Sequential processing of configured profile URLs |
| Profile information | Extraction of available profile details |
| Posts collection | Extraction of publicly rendered post metadata |
| Reels collection | Reel discovery and metadata extraction |
| Media downloading | Downloading accessible Reel thumbnails and direct video files |
| Data organization | Separate JSON files and media directories for each profile |
| Duplicate handling | Identifier-based record deduplication |
| Recovery | Checkpoint-based progress tracking |
| Reliability | Scrolling retries, recovery mechanisms, and error handling |
| Reporting | Crawl statistics and download status information |

## 3. Key Features

### 3.1 Multi-Profile Crawling

- Supports multiple profile URLs through centralized configuration.
- Processes configured profiles sequentially.
- Reuses a browser session across profile operations.
- Maintains independent output directories for individual profiles.
- Isolates profile-level errors to allow subsequent profiles to be processed.

### 3.2 Profile Information Extraction

Extracts available profile information, including:

- Profile identifier and name.
- Bio and description.
- About-section information, when accessible.
- Follower and friend counts, when available.
- Profile and cover photo information.
- Other supported publicly rendered attributes.

The actual fields depend on the information exposed by the profile page.

### 3.3 Posts Metadata Extraction

The Posts crawler collects available information from rendered post content:

- Post identifiers and URLs.
- Post text and captions.
- Author information.
- Timestamps.
- Available reaction, comment, and share counts.
- Associated image and video references, when accessible.

Posts are stored separately from Reel records.

### 3.4 Reels Metadata Extraction

The Reel grid extractor discovers Reel cards and collects available metadata:

- Reel identifiers.
- Reel URLs.
- Thumbnail URLs.
- Captions or visible text.
- Available engagement information.
- Other supported metadata fields.

Individual Reel pages can also be inspected for video-related information.

**Important:** Discovering a Reel card and successfully extracting its thumbnail does not necessarily mean its original video file is available for download.

### 3.5 Video URL Extraction and Downloading

The video extraction component inspects rendered video elements and video-related network responses.

Its workflow includes:

1. Registering a browser response listener before Reel navigation.
2. Inspecting video elements and their available source URLs.
3. Identifying direct video URLs and streaming manifest responses.
4. Filtering and deduplicating identical direct URLs.
5. Selecting a direct video candidate for downloading when available.
6. Recording extraction and download status.

The downloader processes accessible direct video URLs and organizes downloaded files by Reel identifier.

The implementation distinguishes between:

- Newly downloaded video files.
- Previously available video files.
- Reels without an accessible direct video URL.
- Failed video download attempts.

Video downloading depends on direct URL availability. Streaming manifests, protected streams, expired URLs, or inaccessible content may not be downloadable through this implementation.

### 3.6 Reel Thumbnail Image Downloading

The image downloader:

- Reads Reel metadata from `reels.json`.
- Identifies available thumbnail URLs.
- Downloads accessible thumbnail images.
- Organizes images by profile and Reel identifier.
- Updates JSON records with local paths and download status.
- Skips previously downloaded valid files.

### 3.7 Duplicate Handling

The crawler uses content identifiers to reduce duplicate profile, post, and Reel records.

Video extraction also removes repeated identical URLs. Different URLs may represent different renditions of the same Reel, so the downloader uses a selected candidate rather than treating every captured network request as a separate Reel.

### 3.8 Checkpoint and Recovery

The crawler includes mechanisms for handling interrupted or stalled crawling sessions:

- Separate progress tracking for Posts and Reels.
- Checkpoint-based progress persistence.
- Scroll retry handling.
- Best-effort feed position recovery.
- Duplicate prevention during resumed processing.
- Crawl status and error reporting.

Recovery is best-effort and does not guarantee restoration of the exact browser state.

## 4. System Architecture

The project follows a modular architecture that separates browser automation, data extraction, media downloading, and storage.

```mermaid
flowchart TD
    A["Configured Profile URLs"] --> B["Main Application"]
    B --> C["Browser Manager - Playwright"]

    C --> D["Profile Crawler"]
    C --> E["Post Crawler"]

    D --> F["Profile Extractor"]
    E --> G["Post Extractor"]
    E --> H["Reel Grid Extractor"]

    H --> I["Reel Metadata"]
    I --> J["Individual Reel Inspection"]
    J --> K["Video Extractor"]

    K --> L["Direct Video Candidates"]
    L --> M["Video Downloader"]

    I --> N["Image Downloader"]

    F --> O["JSON Export"]
    G --> O
    I --> O
    K --> O

    M --> P["Downloaded Videos"]
    N --> Q["Downloaded Images"]

    O --> R["SQLite / Checkpoints"]
```

### Crawling Workflow

1. Load profile URLs and crawler settings from configuration.
2. Initialize the Playwright browser session.
3. Navigate to each configured profile.
4. Extract available profile information.
5. Crawl the Posts section independently.
6. Crawl the Reels section independently.
7. Inspect individual Reels for available video information.
8. Normalize metadata and handle duplicate records.
9. Download accessible Reel thumbnails.
10. Download direct video candidates when available.
11. Save metadata, download status, and checkpoints.
12. Continue processing the remaining configured profiles.

## 5. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Playwright | Browser automation and page interaction |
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
├── tests/
│
├── data/
│   └── profiles/
│       └── <profile_id>/
│           ├── profile.json
│           ├── posts.json
│           ├── reels.json
│           └── media/
│               ├── reels/
│               └── videos/
│
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

*The data directory is generated during execution. The exact generated files depend on the crawler configuration and available profile content.*

### Module Responsibilities

| Module | Responsibility |
|---|---|
| `crawler/` | Browser initialization, navigation, scrolling, and crawling |
| `extractors/` | Profile, post, Reel, and video information extraction |
| `downloader/` | Thumbnail image and direct video downloading |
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
- Playwright Chromium browser.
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

Activate the environment.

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
    # Add the remaining assigned profile URLs
]
```

Configure the browser and output settings in the same file.

Keep credentials, cookies, authentication state, and browser session data private. Never commit sensitive information to the repository.

### Step 5: Run the Crawler

```bash
python main.py
```

The application processes the configured profiles and saves the available results under:

```text
data/profiles/
```

## 8. Output and Data Organization

Each profile receives its own output directory.

```text
data/
└── profiles/
    ├── <profile_id_1>/
    │   ├── profile.json
    │   ├── posts.json
    │   ├── reels.json
    │   └── media/
    │       ├── reels/
    │       │   └── <reel_id>/
    │       │       └── thumbnail.jpg
    │       └── videos/
    │           └── <reel_id>/
    │               └── video.mp4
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

| File / Directory | Description |
|---|---|
| `profile.json` | Available profile information |
| `posts.json` | Extracted post records |
| `reels.json` | Reel metadata and video extraction information |
| `media/reels/` | Downloaded Reel thumbnails |
| `media/videos/` | Successfully downloaded video files |
| Checkpoint files | Saved crawling progress, when generated |

### Metadata and Media Relationship

Media files are organized using profile and Reel identifiers.

The JSON metadata may include:

- `local_path`
- `local_video_path`
- `download_status`
- `downloaded_bytes`
- `download_error`
- `selected_video_url`
- `direct_video_candidates`
- `video_extraction_status`

The exact fields depend on the extraction and download result.

This structure keeps collected metadata associated with its corresponding local media files.

## 9. Execution and Validation

### Run the Full Crawler

```bash
python main.py
```

### Run Automated Tests

```bash
python -m pytest tests/ -q
```

### Validate Python Syntax

```bash
python -m py_compile main.py
```

### Inspect Generated Data

Count profile directories:

```bash
find data/profiles -mindepth 1 -maxdepth 1 -type d | wc -l
```

List generated JSON files:

```bash
find data/profiles -type f -name "*.json"
```

Count downloaded video files:

```bash
find data/profiles -type f \
  \( -iname "*.mp4" -o -iname "*.webm" -o -iname "*.mov" \) | wc -l
```

Check dataset size:

```bash
du -sh data/profiles
```

### Final Execution Summary

The following results were obtained from the final reported crawl execution across all eight configured Facebook profiles.

#### Profile Processing

| Metric | Result |
|---|---:|
| Total profiles | 8 |
| Successfully processed profiles | 8 |
| Failed profiles | 0 |
| Profile processing success rate | 100% |

#### Discovered Records

| Metric | Result |
|---|---:|
| Posts records returned | 3 |
| Reel grid records returned | 591 |

#### Reel Thumbnail Image Downloads

| Metric | Result |
|---|---:|
| Images downloaded during this run | 80 |
| Images failed | 0 |
| Images already available | 511 |
| Total Reel image records processed | 591 |

#### Reel Video Downloads

| Metric | Result |
|---|---:|
| Videos downloaded during this run | 568 |
| Videos failed | 0 |
| Videos already available | 15 |
| Reels without direct video URL | 8 |
| Total Reel records accounted for | 591 |

#### Result Interpretation

- All eight configured profiles were processed successfully, with zero profile-level failures.
- The crawler returned 591 Reel grid records and 3 Posts records.
- The image downloader downloaded 80 thumbnail images. Another 511 images were already available locally.
- The video downloader successfully downloaded 568 videos during the reported execution.
- Another 15 video files were already available locally and were skipped.
- Eight Reels did not expose an accessible direct video URL.
- No video download failures were reported.

The video status categories account for all 591 discovered Reel records:

**568 downloaded + 15 already available + 8 without direct video URL = 591.**

Similarly, the thumbnail image categories account for all 591 Reel records:

**80 downloaded + 511 already available = 591.**

These figures represent records returned by the visible-range crawler and the download status reported by the application. They do not guarantee complete historical coverage of each Facebook profile.

Newly downloaded and previously available files are reported separately to avoid double-counting.

### Automated Testing

Run the automated test suite:

```bash
python -m pytest tests/ -q
```

The command reports the current test results. The final passing test count should be recorded here after the final test execution.

## 10. Key Engineering Decisions

### 10.1 Reusing a Browser Session

A browser session is reused across configured profiles to reduce repeated initialization overhead.

### 10.2 Independent Posts and Reels Crawling

Posts and Reels use separate crawling workflows so that extraction progress and errors can be tracked independently.

### 10.3 Separating Extraction from Downloading

Metadata extraction and media downloading are implemented as separate components. This makes it possible to preserve extracted records even when a media download fails.

### 10.4 Identifier-Based Deduplication

Profile, post, and Reel identifiers help prevent duplicate records when dynamically rendered content is encountered repeatedly.

### 10.5 Video URL Deduplication and Selection

A single Reel can generate multiple network requests, including repeated requests and different video renditions.

The extractor records unique candidates and the downloader processes a selected direct video URL rather than treating every captured network request as a separate Reel.

This approach reduces unnecessary duplicate downloads and keeps downloaded media organized by Reel identifier.

### 10.6 Checkpoint-Based Recovery

Progress checkpoints help reduce repeated work after interruptions. Recovery is best-effort because dynamic feed positions can change between sessions.

### 10.7 Error Isolation

Profile extraction, post extraction, Reel extraction, and media downloading are handled separately to reduce the impact of individual failures on the overall workflow.

### 10.8 Download Status Tracking

The downloader distinguishes between newly downloaded files, previously available files, missing direct URLs, and failed downloads.

This provides a clearer picture of actual media availability and prevents previously downloaded files from being counted as new downloads.

## Known Limitations and Incomplete Extraction

The crawler successfully processed all 8 assigned Facebook profiles and extracted 591 Reel metadata records along with their corresponding thumbnails.

However, some information could not be completely extracted because of the limitations of Facebook's dynamic content delivery and publicly accessible network responses.

### 1. Posts Coverage
- Only 3 post records were returned across the 8 profiles during the execution.
- The crawler's visible-range extraction does not guarantee complete historical post coverage.
- Older or dynamically loaded posts may not have been accessible during the crawl.

### 2. Video Downloads
- The downloaded archive contains 935 MP4 files.
- Inspection indicates that some files are fragmented MP4 responses or stream segments rather than independently playable videos.
- Multiple video-related network responses may correspond to the same Reel.
- Therefore, the number of MP4 files should not be interpreted as the number of unique, complete Reel videos.
- Some Reels did not expose an accessible direct video URL.

### 3. Platform and Access Limitations
- Facebook dynamically loads content and may restrict access to certain profile information or media.
- Video URLs may be temporary, signed, or delivered through segmented streaming.
- Extraction results depend on the content visible and accessible during execution.

### 4. Future Improvements
- Implement proper fragmented-stream reconstruction.
- Improve identification and deduplication of video renditions.
- Expand post-feed recovery and historical coverage.
- Add automated video integrity and playback validation.

**Transparency note:** The submitted dataset represents the content successfully collected during the execution, not a guarantee of complete historical profile data or fully playable video coverage.
The final execution demonstrates successful processing of the assigned eight profiles. It should not be interpreted as proof of production-scale performance across tens of thousands of profiles or videos.

## 12. Scalability Considerations

The modular architecture provides a foundation for future scaling.

Potential improvements include:

- Introducing a task queue for profile-level workloads.
- Separating browser workers from data-processing workers.
- Implementing controlled concurrency and appropriate rate limits.
- Moving to centralized persistent storage for larger datasets.
- Improving retry strategies and failure tracking.
- Adding structured logging and monitoring.
- Benchmarking performance against larger profile collections.

The current implementation processes profiles sequentially. Processing tens of thousands of videos or profiles reliably would require additional load testing, resource management, and architectural improvements.

## 13. Responsible Use

This project is intended for legitimate research and development involving publicly accessible information and authorized access.

Users should:

- Respect Facebook's terms of service and applicable privacy laws.
- Use reasonable request rates.
- Respect authentication requirements and access restrictions.
- Avoid bypassing CAPTCHAs, platform protections, or access controls.
- Stop crawling when access is restricted or the platform indicates that activity should cease.
- Protect collected information and avoid exposing private user data.

Public visibility does not automatically grant permission to redistribute collected content. Any sharing of collected media or personal information should be authorized and handled responsibly.

## 14. Assignment Deliverables

The project submission consists of three components:

| Deliverable | Description |
|---|---|
| Source code | GitHub repository containing the implementation and documentation |
| Crawled data | Structured JSON metadata and authorized downloaded media for the eight assigned profiles |
| Demo recording | End-to-end demonstration of the crawler running on one profile, maximum five minutes |

### Crawled Data Archive

The generated data is stored under:

```text
data/profiles/
```

To package the output locally:

```bash
zip -r crawled_data_all_profiles.zip data/profiles/
```

The archive preserves the profile directory structure and contains the available JSON metadata and downloaded media.

Share the archive separately through the submission channel approved by the assignment team. Do not publicly publish scraped personal information or media without appropriate authorization.

## 15. Future Improvements

- Improve content discovery and pagination reliability.
- Expand post and media extraction coverage.
- Improve direct video URL selection and quality validation.
- Add stronger URL and media deduplication.
- Introduce controlled concurrency and task scheduling.
- Improve checkpoint restoration and retry strategies.
- Add integration and end-to-end tests.
- Implement execution monitoring and structured logging.
- Benchmark performance on larger datasets.

## 16. Author

**Saral Tripathi**

- GitHub: [@saralTripathi](https://github.com/saralTripathi)
- Repository: [Facebook Profile & Reels Crawler](https://github.com/saralTripathi/Facebook-profile-crawler)

---

**Built with Python, Playwright, SQLite, and a modular data extraction pipeline.**
