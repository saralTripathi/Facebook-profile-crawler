import json
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qs, urlencode

from config import DATABASE_URL
from extractors.post_extractor import PostExtractor
from extractors.reel_grid_extractor import ReelGridExtractor
from storage.checkpoint import CheckpointManager
from storage.database import DatabaseManager
from storage.json_exporter import JSONExporter


class PostCrawler:
    """Crawl one public Facebook profile section at a time.

    Supported sections:
      - posts: visible [role='article'] containers -> posts.json
      - reels: visible Reel grid cards -> reels.json

    A Reel grid card is metadata discovery, not proof that its video file
    was extracted or downloaded.
    """

    VALID_SECTIONS = {"posts", "reels"}

    def __init__(self, page, output_dir, database_url=DATABASE_URL):
        self.page = page
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.extractor = PostExtractor(page)
        self.reel_grid_extractor = ReelGridExtractor(page)
        self.profile_identifier = self.output_dir.name
        self.profile_url = None
        self.section = "posts"

        self.checkpoint_manager = CheckpointManager(self.output_dir)
        self.json_exporter = JSONExporter(self.output_dir)
        self.database = DatabaseManager(database_url)

        self.posts = []
        self.seen = set()
        self.post_index = {}
        self.pending_db_posts = {}
        self.posts_file = self.output_dir / "posts.json"
        self.checkpoint_identifier = f"{self.profile_identifier}_posts"
        self.checkpoint_file = self.checkpoint_manager.get_checkpoint_path(
            self.checkpoint_identifier
        )

    # ---------------------------------------------------------
    # URL and section configuration
    # ---------------------------------------------------------

    @staticmethod
    def build_section_url(profile_url, section):
        """Build a profile Posts or Reels URL from a supplied profile URL."""
        if section not in PostCrawler.VALID_SECTIONS:
            raise ValueError("section must be either 'posts' or 'reels'")

        parsed = urlsplit(profile_url)
        path = parsed.path or "/"
        query = parse_qs(parsed.query, keep_blank_values=True)

        # Remove a trailing /reels/ segment to get the base profile path.
        path_parts = [part for part in path.split("/") if part]
        if path_parts and path_parts[-1].lower() == "reels":
            path_parts.pop()
        base_path = "/" + "/".join(path_parts)
        if not base_path.endswith("/"):
            base_path += "/"

        # Preserve profile.php?id=... but remove any existing tab selector.
        query.pop("sk", None)
        if section == "reels":
            query["sk"] = ["reels_tab"]

        return urlunsplit((
            parsed.scheme or "https",
            parsed.netloc,
            base_path,
            urlencode(query, doseq=True),
            "",
        ))

    def configure_section(self, section):
        if section not in self.VALID_SECTIONS:
            raise ValueError("section must be either 'posts' or 'reels'")

        self.section = section
        filename = "posts.json" if section == "posts" else "reels.json"
        self.posts_file = self.output_dir / filename
        self.checkpoint_identifier = f"{self.profile_identifier}_{section}"
        self.checkpoint_file = self.checkpoint_manager.get_checkpoint_path(
            self.checkpoint_identifier
        )

        # Each section gets independent in-memory state and deduplication.
        self.posts = []
        self.seen = set()
        self.post_index = {}
        self.pending_db_posts = {}

    # ---------------------------------------------------------
    # Record identity and merging
    # ---------------------------------------------------------

    def get_post_key(self, post):
        post_id = post.get("post_id")
        if post_id:
            return f"id:{post_id}"

        permalink = post.get("permalink")
        if permalink:
            parsed = urlsplit(permalink)
            normalized_url = f"{parsed.netloc}{parsed.path.rstrip('/')}"
            if normalized_url:
                return f"url:{normalized_url}"

        text = post.get("post_text", "").strip()
        timestamp = post.get("timestamp_text", "")
        if text:
            return f"text:{text}|{timestamp}"
        return None

    def update_existing_post(self, existing, new_post):
        for field, value in new_post.items():
            if isinstance(value, dict):
                old_value = existing.get(field, {})
                if not isinstance(old_value, dict):
                    old_value = {}
                for key, new_value in value.items():
                    if new_value not in (None, "", []):
                        old_value[key] = new_value
                existing[field] = old_value
            elif isinstance(value, list):
                if value:
                    existing[field] = value
            elif value not in (None, "", []):
                existing[field] = value

        if new_post.get("extraction_status"):
            existing["extraction_status"] = new_post["extraction_status"]

    def add_or_update_record(self, record):
        key = self.get_post_key(record)
        if not key:
            return "ignored"

        if key in self.seen:
            existing = self.post_index.get(key)
            if existing is not None:
                self.update_existing_post(existing, record)
                self.pending_db_posts[key] = existing
                return "updated"
            return "ignored"

        self.seen.add(key)
        self.posts.append(record)
        self.post_index[key] = record
        self.pending_db_posts[key] = record
        return "added"

    # ---------------------------------------------------------
    # Load and save section-specific progress
    # ---------------------------------------------------------

    def load_previous_data(self):
        # Earlier crawler versions stored Posts and Reel cards together in
        # posts.json. Split those legacy records logically without deleting
        # or rewriting the old file before the new section export is saved.
        source_file = self.posts_file
        if self.section == "reels" and not self.posts_file.exists():
            legacy_file = self.output_dir / "posts.json"
            if legacy_file.exists():
                source_file = legacy_file
                print("Importing legacy Reel records from posts.json.")

        if not source_file.exists():
            print(f"No previous {self.posts_file.name} found.")
            return

        try:
            with open(source_file, "r", encoding="utf-8") as file:
                previous_records = json.load(file)

            if not isinstance(previous_records, list):
                raise ValueError(f"{source_file.name} must contain a list.")

            for record in previous_records:
                if not isinstance(record, dict):
                    continue

                record_type = str(record.get("post_type", "")).lower()
                if self.section == "posts" and record_type == "reel":
                    continue
                if self.section == "reels" and record_type != "reel":
                    continue

                key = self.get_post_key(record)
                if not key:
                    continue
                if key in self.post_index:
                    self.update_existing_post(self.post_index[key], record)
                    continue
                self.seen.add(key)
                self.posts.append(record)
                self.post_index[key] = record

            print(
                f"Previously saved unique {self.section} records:",
                len(self.posts),
            )

            # Keep the database synchronized with records already in this
            # section's JSON file. The DB profile identifier stays unchanged.
            for record in self.posts:
                key = self.get_post_key(record)
                if key:
                    self.pending_db_posts[key] = record

        except (json.JSONDecodeError, OSError, ValueError) as error:
            print(f"Could not load {self.posts_file.name}:", error)
            raise

    def save_progress(self, scroll_count, status):
        self.json_exporter.export_posts(
            self.posts,
            filename=self.posts_file.name,
        )

        if self.pending_db_posts:
            changed_records = list(self.pending_db_posts.values())
            self.database.save_posts(
                self.profile_identifier,
                changed_records,
            )
            print("Database records processed:", len(changed_records))
            self.pending_db_posts.clear()

        last_record_key = self.get_post_key(self.posts[-1]) if self.posts else None
        self.checkpoint_manager.save(
            profile_identifier=self.checkpoint_identifier,
            profile_url=self.profile_url or self.page.url,
            status=status,
            scroll_count=scroll_count,
            last_post_key=last_record_key,
            discovered_count=len(self.seen),
            extracted_count=len(self.posts),
        )
        print("Checkpoint saved:", self.checkpoint_file)

    # ---------------------------------------------------------
    # Section-specific extraction
    # ---------------------------------------------------------

    def extract_visible_posts(self):
        """Extract normal post/article containers only."""
        articles = self.page.locator('[role="article"]')
        article_count = articles.count()
        print("Article containers found:", article_count)

        added = 0
        updated = 0
        for index in range(article_count):
            try:
                record = self.extractor.extract_post(articles.nth(index))
                if not record:
                    continue
                # The Posts section must not store Reel grid cards.
                if record.get("post_type") == "reel":
                    continue
                result = self.add_or_update_record(record)
                if result == "added":
                    added += 1
                    print("New post extracted:", record.get("post_id"))
                elif result == "updated":
                    updated += 1
            except Exception as error:
                print(f"Could not extract article {index + 1}:", error)

        print("New article posts:", added)
        print("Updated article posts:", updated)
        return added

    def extract_visible_reels(self):
        """Extract visible Reel grid-card metadata only."""
        reels = self.reel_grid_extractor.extract()
        added = 0
        updated = 0

        for reel in reels:
            result = self.add_or_update_record(reel)
            if result == "added":
                added += 1
                print("New Reel grid card saved:", reel.get("post_id"))
            elif result == "updated":
                updated += 1

        print("New Reel cards:", added)
        print("Existing Reel cards refreshed:", updated)
        return added

    def extract_current_section(self):
        if self.section == "posts":
            return self.extract_visible_posts()
        return self.extract_visible_reels()

    # ---------------------------------------------------------
    # Scrolling
    # ---------------------------------------------------------

    def get_scroll_state(self, target=None):
        if target is None:
            return self.page.evaluate("""() => ({
                kind: 'window',
                top: window.scrollY,
                documentHeight: document.documentElement.scrollHeight
            })""")

        return target.evaluate("""element => {
            let node = element;
            while (node && node !== document.body) {
                const style = getComputedStyle(node);
                const scrollable = ['auto', 'scroll'].includes(style.overflowY)
                    && node.scrollHeight > node.clientHeight + 50;
                if (scrollable) {
                    return {
                        kind: 'container',
                        top: node.scrollTop,
                        documentHeight: document.documentElement.scrollHeight
                    };
                }
                node = node.parentElement;
            }
            return {
                kind: 'window',
                top: window.scrollY,
                documentHeight: document.documentElement.scrollHeight
            };
        }""")

    def scroll_feed_container(self):
        if self.section == "posts":
            candidates = self.page.locator('[role="article"]')
        else:
            candidates = self.page.locator('a[aria-label="Reel tile preview"]')

        target = None
        box = None
        if candidates.count() > 0:
            target = candidates.first
            box = target.bounding_box()

        if box:
            x = box["x"] + box["width"] / 2
            y = box["y"] + box["height"] / 2
            print(f"Scrolling using a visible {self.section} item.")
            before = self.get_scroll_state(target)
        else:
            target = None
            viewport = self.page.evaluate(
                "() => ({width: window.innerWidth, height: window.innerHeight})"
            )
            x = viewport["width"] // 2
            y = viewport["height"] // 2
            before = self.get_scroll_state()
            print("No section item found; scrolling the page viewport.")

        self.page.mouse.move(x, y)
        self.page.mouse.wheel(0, 700)
        self.page.wait_for_timeout(3000)

        after = self.get_scroll_state(target)
        moved = before["kind"] == after["kind"] and after["top"] > before["top"]
        print("Scroll state before:", before)
        print("Scroll state after:", after)
        print("Scroll movement detected:", moved)

        return {
            "previousTop": before["top"],
            "currentTop": after["top"],
            "scrollKind": after["kind"],
            "moved": moved,
        }

    def inspect_after_scroll(self):
        if self.section != "posts":
            return
        print("\n========== POST-SCROLL INSPECTION ==========")
        articles = self.page.locator('[role="article"]')
        print("Article count:", articles.count())
        for index in range(articles.count()):
            try:
                text = articles.nth(index).inner_text(timeout=5000)
                print(f"\nARTICLE {index + 1}")
                print("Text length:", len(text))
                print("Text preview:", text[:300])
            except Exception as error:
                print(f"Article {index + 1} inspection error:", error)
        print("========== END INSPECTION ==========\n")

    # ---------------------------------------------------------
    # Access checks and crawl entry point
    # ---------------------------------------------------------

    def check_access(self):
        current_url = self.page.url.lower()
        if "/login" in current_url or "/checkpoint" in current_url:
            raise RuntimeError(
                "Facebook access restriction encountered. Stopping this crawl."
            )

    def crawl(self, profile_url, max_scrolls=20, section="posts"):
        """Crawl one section. Call once with section='posts' and once with 'reels'."""
        self.configure_section(section)
        self.profile_url = self.build_section_url(profile_url, section)

        print(f"\nStarting {section} crawl for {self.profile_identifier}")
        print("Section URL:", self.profile_url)
        scroll_count = 0
        crawl_status = "interrupted"

        try:
            self.load_previous_data()
            self.page.goto(
                self.profile_url,
                wait_until="domcontentloaded",
                timeout=60000,
            )
            self.page.wait_for_timeout(3000)
            self.check_access()

            print("\n========== PAGE DIAGNOSTICS ==========")
            print("Current page URL:", self.page.url)
            print("Page title:", self.page.title())
            if section == "posts":
                print(
                    "Article containers:",
                    self.page.locator('[role="article"]').count(),
                )
            else:
                print(
                    "Reel grid cards:",
                    self.page.locator(
                        'a[aria-label="Reel tile preview"]'
                    ).count(),
                )
            print("======================================")

            no_new_records = 0
            for scroll_count in range(1, max_scrolls + 1):
                print(
                    f"\n========== {section.upper()} SCROLL "
                    f"ITERATION {scroll_count} =========="
                )
                added = self.extract_current_section()
                print("New records this iteration:", added)
                no_new_records = no_new_records + 1 if added == 0 else 0
                print("Total unique section records:", len(self.posts))
                self.save_progress(scroll_count, "in_progress")

                if no_new_records >= 3:
                    print(
                        "No new records after 3 iterations. "
                        "Stopping visible-range crawl."
                    )
                    break

                scroll_info = self.scroll_feed_container()
                if not scroll_info["moved"]:
                    print("Feed did not move further; ending visible-range crawl.")
                    break

                self.page.wait_for_timeout(2000)
                self.check_access()
                self.inspect_after_scroll()

            crawl_status = "completed_visible_range"

        except Exception as error:
            crawl_status = "interrupted"
            print(f"\n{section.title()} crawl interrupted:", error)

        finally:
            try:
                self.save_progress(scroll_count, crawl_status)
            except Exception as save_error:
                print("Final save failed:", save_error)

            print("\n========== SECTION SUMMARY ==========")
            print("Profile:", self.profile_identifier)
            print("Section:", self.section)
            print("Unique records:", len(self.posts))
            print("JSON file:", self.posts_file)
            print("Checkpoint:", self.checkpoint_file)
            print("Crawl status:", crawl_status)
            if self.section == "reels":
                print(
                    "Note: Reel records are grid-card metadata; "
                    "this count is not a video-download count."
                )
            print("=====================================")

        return self.posts

    def close(self):
        self.database.close()
