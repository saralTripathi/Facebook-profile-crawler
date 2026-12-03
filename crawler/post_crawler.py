import json
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qs, urlencode

from config import DATABASE_URL
from extractors.post_extractor import PostExtractor
from extractors.reel_grid_extractor import ReelGridExtractor
from extractors.video_extractor import VideoExtractor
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

    def get_resume_checkpoint(self):
        """Load a valid checkpoint for the current profile section."""
        checkpoint = self.checkpoint_manager.load(
            self.checkpoint_identifier
        )

        if not checkpoint:
            print("No previous checkpoint found. Starting from the beginning.")
            return None

        if checkpoint.get("profile_url") != self.profile_url:
            print("Checkpoint URL mismatch. Starting from the beginning.")
            return None

        status = checkpoint.get("crawl_status")

        if status not in (
            "in_progress",
            "interrupted",
            "feed_stalled",
            "no_new_records",
            "scroll_limit_reached",
        ):
            print("Previous crawl was not interrupted. Starting a fresh pass.")
            return None

        print("\n========== RESUME CHECKPOINT ==========")
        print("Previous scroll count:", checkpoint.get("scroll_count", 0))
        print("Previous records:", checkpoint.get("extracted_count", 0))
        print("Last record key:", checkpoint.get("last_post_key"))
        print("=======================================")

        return checkpoint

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

    
    def save_progress(self, scroll_count, status,
                      consecutive_empty_scrolls=0):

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

        last_record_key = (
            self.get_post_key(self.posts[-1])
            if self.posts else None
        )

        try:
            scroll_state = self.get_scroll_state()
            last_scroll_top = scroll_state.get("top", 0)
        except Exception:
            last_scroll_top = 0

        self.checkpoint_manager.save(
            profile_identifier=self.checkpoint_identifier,
            profile_url=self.profile_url or self.page.url,
            status=status,
            scroll_count=scroll_count,
            last_post_key=last_record_key,
            discovered_count=len(self.seen),
            extracted_count=len(self.posts),
            last_scroll_top=last_scroll_top,
            consecutive_empty_scrolls=consecutive_empty_scrolls,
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

    def enrich_reel_video_urls(self, reels, max_reels=None, wait_ms=5000):
        """Visit Reel permalinks and capture exposed media URLs.

        By default, inspect every Reel record discovered by the grid crawler.
        Pass max_reels to limit work for a diagnostic run.

        This is deliberately separate from grid scrolling. It only records
        direct media URLs exposed by the rendered page/network; it does not
        bypass login walls, protected streams, or other access controls.
        """
        if not reels:
            print("No Reel records available for video detail extraction.")
            return {"checked": 0, "direct_urls": 0, "statuses": {}}

        original_url = self.profile_url
        checked = 0
        direct_url_count = 0
        statuses = {}

        candidates = [
            reel for reel in reels
            if isinstance(reel, dict) and reel.get("permalink")
        ]
        if max_reels is not None:
            candidates = candidates[:max_reels]

        print("\n========== INDIVIDUAL REEL VIDEO EXTRACTION ==========")
        print("Reels selected for detail inspection:", len(candidates))

        try:
            for reel in candidates:
                reel_url = reel.get("permalink")
                reel_id = reel.get("post_id") or reel.get("reel_id") or "unknown"
                extractor = VideoExtractor(self.page)

                try:
                    print("\nInspecting Reel:", reel_id)
                    self.page.goto(
                        reel_url,
                        wait_until="domcontentloaded",
                        timeout=60000,
                    )
                    self.page.wait_for_timeout(wait_ms)
                    self.check_access()

                    extraction = extractor.extract()
                    direct_candidates = extraction.get(
                        "direct_video_candidates", []
                    )

                    # The downloader expects a list of {"url": ...} objects.
                    reel["videos"] = [
                        {
                            "url": item["url"],
                            "media_type": item.get("media_type"),
                            "source": "rendered_page_or_network",
                        }
                        for item in direct_candidates
                        if item.get("url")
                    ]
                    reel["video_extraction_status"] = extraction.get(
                        "video_extraction_status"
                    )
                    reel["video_element_metadata"] = extraction.get(
                        "videos", []
                    )
                    reel["network_media_candidates"] = extraction.get(
                        "network_media_candidates", []
                    )

                    checked += 1
                    direct_url_count += len(reel["videos"])
                    status = reel["video_extraction_status"]
                    statuses[status] = statuses.get(status, 0) + 1

                    print(
                        "Reel {}: status={} direct_urls={}".format(
                            reel_id, status, len(reel["videos"])
                        )
                    )

                    # Persist after each Reel so an interruption loses little work.
                    self.json_exporter.export_posts(
                        reels, filename="reels.json"
                    )

                except Exception as error:
                    reel["videos"] = reel.get("videos", [])
                    reel["video_extraction_status"] = "extraction_error"
                    reel["video_extraction_error"] = str(error)
                    print("Could not inspect Reel {}: {}".format(reel_id, error))
                finally:
                    extractor.close()

        finally:
            # Restore the profile Reels tab for any subsequent page operations.
            if original_url:
                try:
                    self.page.goto(
                        original_url,
                        wait_until="domcontentloaded",
                        timeout=60000,
                    )
                    self.page.wait_for_timeout(1500)
                except Exception as error:
                    print("Could not restore profile Reels page:", error)

            self.json_exporter.export_posts(reels, filename="reels.json")

        print("\nReels inspected:", checked)
        print("Direct video URLs captured:", direct_url_count)
        print("Extraction statuses:", statuses)
        print("======================================================")

        return {
            "checked": checked,
            "direct_urls": direct_url_count,
            "statuses": statuses,
        }

    # ---------------------------------------------------------
    # Scrolling
    # ---------------------------------------------------------

    
    def get_scroll_state(self, target=None):
        if target is None:
            return self.page.evaluate("""() => ({
                kind: 'window',
                top: window.scrollY,
                documentHeight: document.documentElement.scrollHeight,
                viewportHeight: window.innerHeight,
                scrollHeight: document.documentElement.scrollHeight
            })""")

        return target.evaluate("""element => {
            let node = element;

            while (node && node !== document.body) {
                const style = getComputedStyle(node);
                const scrollable =
                    ['auto', 'scroll'].includes(style.overflowY) &&
                    node.scrollHeight > node.clientHeight + 50;

                if (scrollable) {
                    return {
                        kind: 'container',
                        top: node.scrollTop,
                        documentHeight: document.documentElement.scrollHeight,
                        viewportHeight: node.clientHeight,
                        scrollHeight: node.scrollHeight
                    };
                }

                node = node.parentElement;
            }

            return {
                kind: 'window',
                top: window.scrollY,
                documentHeight: document.documentElement.scrollHeight,
                viewportHeight: window.innerHeight,
                scrollHeight: document.documentElement.scrollHeight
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
            before = self.get_scroll_state(target)
            print(f"Scrolling using a visible {self.section} item.")
        else:
            target = None
            viewport = self.page.evaluate(
                "() => ({width: window.innerWidth, height: window.innerHeight})"
            )
            x = viewport["width"] // 2
            y = viewport["height"] // 2
            before = self.get_scroll_state()
            print("No section item found; scrolling the page viewport.")

        initial_count = candidates.count()

        self.page.mouse.move(x, y)
        self.page.mouse.wheel(0, 700)

        # Allow lazy-loaded content to appear.
        after = before
        current_count = initial_count
        progressed = False

        for attempt in range(12):
            self.page.wait_for_timeout(500)

            after = self.get_scroll_state(target)
            current_count = candidates.count()

            position_changed = after["top"] > before["top"]
            height_changed = (
                after["documentHeight"] > before["documentHeight"]
                or after["scrollHeight"] > before["scrollHeight"]
            )
            count_changed = current_count > initial_count

            if position_changed or height_changed or count_changed:
                progressed = True
                break

        near_bottom = (
            after["top"] + after["viewportHeight"]
            >= after["scrollHeight"] - 100
        )

        print("Scroll state before:", before)
        print("Scroll state after:", after)
        print("Items before:", initial_count)
        print("Items after:", current_count)
        print("Scroll progress detected:", progressed)
        print("Near bottom:", near_bottom)

        return {
            "previousTop": before["top"],
            "currentTop": after["top"],
            "scrollKind": after["kind"],
            "moved": progressed,
            "near_bottom": near_bottom,
            "item_count_before": initial_count,
            "item_count_after": current_count,
        }


    def scroll_with_retries(self, max_retries=2):
        """Retry a stalled scroll a small number of times with longer waits.

        A retry is not an attempt to bypass platform controls. It only allows
        ordinary lazy-loaded page content additional time to render.
        """
        for attempt in range(max_retries + 1):
            self.check_access()
            result = self.scroll_feed_container()

            if result.get("moved"):
                return result

            if attempt < max_retries:
                wait_ms = 1500 * (attempt + 1)
                print(
                    f"Scroll did not progress. Waiting {wait_ms} ms "
                    f"before retry {attempt + 1}/{max_retries}."
                )
                self.page.wait_for_timeout(wait_ms)

        return result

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

    def restore_feed_position(self, checkpoint):
        """
        Re-establish the previous feed position by replaying saved scrolls.

        This is best-effort recovery because Facebook can change feed content
        between sessions.
        """
        if not checkpoint:
            return 0

        previous_scrolls = max(
            0,
            int(checkpoint.get("scroll_count", 0))
        )

        if previous_scrolls == 0:
            return 0

        print(
            f"\nRe-establishing previous feed position: "
            f"{previous_scrolls} scrolls"
        )

        restored = 0

        for index in range(previous_scrolls):
            self.check_access()

            try:
                scroll_info = self.scroll_feed_container()

                if not scroll_info["moved"]:
                    print(
                        "Could not restore the full previous position. "
                        "Feed stopped moving at replay step",
                        index + 1,
                    )
                    break

                restored += 1

            except Exception as error:
                print("Feed recovery interrupted:", error)
                break

        print(
            f"Feed position recovery: {restored}/{previous_scrolls} "
            "scrolls replayed."
        )

        return restored

    
    def crawl(self, profile_url, max_scrolls=20, section="posts"):
        """Crawl a visible profile section with best-effort checkpoint recovery.

        scroll_count represents successful feed scrolls, not extraction cycles.
        Completion is deliberately not inferred from a stalled feed or a
        configured scroll limit.
        """
        if not isinstance(max_scrolls, int) or max_scrolls < 0:
            raise ValueError("max_scrolls must be a non-negative integer")

        self.configure_section(section)
        self.profile_url = self.build_section_url(profile_url, section)

        print(f"\\nStarting {section} crawl for {self.profile_identifier}")
        print("Section URL:", self.profile_url)

        scroll_count = 0
        crawl_status = "interrupted"
        consecutive_empty_scrolls = 0

        try:
            self.load_previous_data()
            checkpoint = self.get_resume_checkpoint()

            self.page.goto(
                self.profile_url,
                wait_until="domcontentloaded",
                timeout=60000,
            )
            self.page.wait_for_timeout(3000)
            self.check_access()

            print("\\n========== PAGE DIAGNOSTICS ==========")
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

            if checkpoint:
                scroll_count = self.restore_feed_position(checkpoint)
                consecutive_empty_scrolls = max(
                    0, int(checkpoint.get("consecutive_empty_scrolls", 0))
                )

                # If recovery could not replay all saved scrolls, continue
                # from the position actually restored, not the old count.
                expected_scrolls = max(0, int(checkpoint.get("scroll_count", 0)))
                if scroll_count < expected_scrolls:
                    print(
                        "Checkpoint position was only partially restored. "
                        "Continuing from the restored visible position."
                    )

            # Extract the currently visible batch, then scroll. This makes
            # the checkpoint count consistently represent successful scrolls.
            while scroll_count < max_scrolls:
                self.check_access()

                print(
                    f"\\n========== {section.upper()} "
                    f"AFTER {scroll_count}/{max_scrolls} SCROLLS =========="
                )

                added = self.extract_current_section()
                print("New records this extraction:", added)
                print("Total unique section records:", len(self.posts))

                if added == 0:
                    consecutive_empty_scrolls += 1
                else:
                    consecutive_empty_scrolls = 0

                self.save_progress(
                    scroll_count,
                    "in_progress",
                    consecutive_empty_scrolls,
                )

                if consecutive_empty_scrolls >= 5:
                    print(
                        "No new unique records across five extraction cycles. "
                        "Stopping; this does not prove the end of the feed."
                    )
                    crawl_status = "no_new_records"
                    break

                self.check_access()
                scroll_info = self.scroll_with_retries(max_retries=2)

                if not scroll_info.get("moved"):
                    print(
                        "Feed did not progress after bounded retries. "
                        "The end of the feed is not confirmed."
                    )
                    crawl_status = "feed_stalled"
                    break

                scroll_count += 1
                self.save_progress(
                    scroll_count,
                    "in_progress",
                    consecutive_empty_scrolls,
                )

                self.page.wait_for_timeout(1500)
                self.check_access()
                self.inspect_after_scroll()

            else:
                # The configured cap was reached. This is not end-of-feed.
                self.extract_current_section()
                crawl_status = "scroll_limit_reached"

        except Exception as error:
            crawl_status = "interrupted"
            print(f"\\n{section.title()} crawl interrupted:", error)

        finally:
            try:
                self.save_progress(
                    scroll_count,
                    crawl_status,
                    consecutive_empty_scrolls,
                )
            except Exception as save_error:
                print("Final save failed:", save_error)

            print("\\n========== SECTION SUMMARY ==========")
            print("Profile:", self.profile_identifier)
            print("Section:", self.section)
            print("Unique records:", len(self.posts))
            print("Successful scrolls:", scroll_count)
            print("JSON file:", self.posts_file)
            print("Checkpoint:", self.checkpoint_file)
            print("Crawl status:", crawl_status)

            if self.section == "reels":
                print(
                    "Note: Reel records are grid-card metadata; "
                    "this count is not a video-download count."
                )

            if crawl_status in (
                "feed_stalled",
                "no_new_records",
                "scroll_limit_reached",
            ):
                print(
                    "Coverage: partial/inconclusive; no verified end-of-feed "
                    "signal was established."
                )

            print("=====================================")

        return self.posts
