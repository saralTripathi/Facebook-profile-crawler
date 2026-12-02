# Facebook Profile & Reels Crawler

A Python project to collect publicly visible information from Facebook profiles and their Reels pages.

I built this project to automate the process of visiting multiple Facebook profiles, finding their publicly displayed Reels, extracting the available information, and saving the results in a structured format.

The main focus was to make the crawler modular and maintain extracted data properly, even when processing multiple profiles.

## What does it collect?

For each Reel that is visible on a profile's Reels page, the crawler attempts to collect:

- Reel ID
- Reel URL
- Post type
- Thumbnail URL
- Visible count text from the Reel grid
- Caption or post text, when available
- Timestamp, when available
- Engagement information, when available

It also extracts basic profile information such as the profile name, bio, and follower count.

Not every field is available for every Reel. For example, Facebook does not always expose a direct video URL, so the crawler does not generate one when it is unavailable.

## How I approached the problem

I divided the project into separate modules so that browser handling, extraction, and storage could be managed independently.

The workflow is:

1. Read the profile URLs from `config.py`.
2. Open the profile using Playwright.
3. Extract the available profile information.
4. Open the Reels section and identify the visible Reel cards.
5. Extract Reel IDs, links, thumbnails, and other available metadata.
6. Check for duplicate records.
7. Save the extracted data to JSON and SQLite.
8. Save checkpoints and generate a crawl report.

## Tech Stack

- Python
- Playwright
- SQLite
- SQLAlchemy
- JSON
- pytest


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
├── tests/
│   ├── test_checkpoint.py
│   ├── test_database.py
│   ├── test_database_batch.py
│   ├── test_json_exporter.py
│   └── test_url_resolver.py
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
├── data/                       # Generated data (not committed)
│   ├── crawler.db
│   ├── crawl_report.json
│   └── profiles/
│       └── <profile_name>/
│           ├── profile.json
│           ├── posts.json
│           └── checkpoint.json
│
├── logs/                       # Runtime logs (not committed)
├── .browser_profile/           # Browser session (not committed)
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

### Folder Description

- **crawler/** – Handles browser initialization, profile navigation, Reel crawling, scrolling, and URL resolution.
- **extractors/** – Extracts profile details, post information, Reel grid metadata, and video information.
- **downloader/** – Contains image and video downloading modules.
- **models/** – Defines the profile and post data models.
- **storage/** – Handles SQLite operations, crawl checkpoints, and JSON exports.
- **tests/** – Contains automated tests for URL resolution, database storage, checkpointing, and JSON exports.
- **diagnostics/** – Contains scripts used to inspect Facebook pages, Reel loading, and scrolling behaviour.
- **data/** – Stores extracted profile information, Reel records, the SQLite database, and crawl reports.
- **logs/** – Reserved for runtime logs.
- **config.py** – Contains crawler configuration and Facebook profile URLs.
- **main.py** – Entry point for running the crawler.
- **requirements.txt** – Lists the Python dependencies.
## Running the project locally

**1. Clone the repository**

```bash
git clone https://github.com/saralTripathi/Facebook-profile-crawler.git
cd Facebook-profile-crawler
```

**2. Create and activate a virtual environment**

```bash
python3 -m venv venv
source venv/bin/activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
playwright install chromium
```

**4. Run the crawler**

```bash
python main.py
```

The Facebook profile URLs and crawler settings can be changed in `config.py`.

## Data Storage

The crawler saves data in two formats:

**JSON**

Each profile has its own directory containing files such as:

- `profile.json` – extracted profile information.
- `posts.json` – extracted Reel records.
- Checkpoint JSON – saved crawl progress.

A consolidated `crawl_report.json` contains the overall extraction summary.

**SQLite**

The extracted records are also stored in `data/crawler.db`. SQLAlchemy is used for database operations, including batch saving and duplicate handling.

## Results from my test run

I tested the crawler with the eight Facebook profiles provided for the assignment.

| Metric | Result |
|---|---:|
| Profiles processed | 8 |
| Reel records extracted | 80 |
| Records per profile | 10 |
| SQLite records | 80 |
| JSON records | 80 |

I also checked the database count against the consolidated JSON report. Both contained 80 unique records.

These numbers represent the records available in the tested extraction runs, not the complete historical Reel count of each profile.

## A few implementation considerations

While building this, I worked on:

- Keeping browser handling separate from extraction logic.
- Avoiding duplicate records using Reel IDs.
- Saving records in batches instead of relying only on individual database inserts.
- Maintaining checkpoints for crawl progress.
- Handling profile URLs in different formats.
- Keeping the extraction limited to information actually exposed by Facebook.

One limitation I encountered was that Facebook does not always load all Reel information in the initial page. Some information is only available after opening an individual Reel, and direct video URLs are not always exposed.

The current implementation therefore focuses on collecting the publicly rendered information rather than claiming complete profile coverage.

## Future Improvements

There are still areas I would like to improve:

- More reliable Reel pagination and discovery.
- Better handling of temporary navigation failures.
- Controlled concurrency for processing multiple profiles.
- More detailed logging and monitoring.
- Testing the crawler with larger datasets.
- Improving recovery when a crawl is interrupted.

The current version provides a working foundation, but large-scale crawling would need further testing and engineering.

## Author

**Saral Tripathi**

GitHub: [saralTripathi](https://github.com/saralTripathi)