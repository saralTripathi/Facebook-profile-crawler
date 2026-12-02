
import json
from pathlib import Path
from urllib.parse import urlsplit

from config import DATABASE_URL
from extractors.post_extractor import PostExtractor
from extractors.reel_grid_extractor import ReelGridExtractor
from storage.checkpoint import CheckpointManager
from storage.database import DatabaseManager
from storage.json_exporter import JSONExporter


class PostCrawler:
    def __init__(self, page, output_dir, database_url=DATABASE_URL):
        self.page = page
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.extractor = PostExtractor(page)
        self.reel_grid_extractor = ReelGridExtractor(page)

        self.profile_identifier = self.output_dir.name
        self.profile_url = None

        self.posts_file = self.output_dir / "posts.json"

        self.checkpoint_manager = CheckpointManager(self.output_dir)
        self.checkpoint_file = (
            self.checkpoint_manager.get_checkpoint_path(
                self.profile_identifier
            )
        )

        self.json_exporter = JSONExporter(self.output_dir)
        self.database = DatabaseManager(database_url)

        self.posts = []
        self.seen = set()
        self.post_index = {}
        self.pending_db_posts = {}

    # ==========================================
    # 1. Generate a unique post key
    # ==========================================

    def get_post_key(self, post):
        post_id = post.get("post_id")

        if post_id:
            return f"id:{post_id}"

        permalink = post.get("permalink")

        if permalink:
            parsed = urlsplit(permalink)
            normalized_url = (
                f"{parsed.netloc}{parsed.path.rstrip('/')}"
            )
            return f"url:{normalized_url}"

        text = post.get("post_text", "").strip()
        timestamp = post.get("timestamp_text", "")

        if text:
            return f"text:{text}|{timestamp}"

        return None

    # ==========================================
    # 2. Load previously saved posts
    # ==========================================

    def load_previous_data(self):
        if not self.posts_file.exists():
            print("No previous JSON posts found.")
            return

        try:
            with open(self.posts_file, "r", encoding="utf-8") as file:
                previous_posts = json.load(file)

            if not isinstance(previous_posts, list):
                raise ValueError("posts.json must contain a list.")

            for post in previous_posts:
                key = self.get_post_key(post)

                if not key:
                    continue

                if key in self.post_index:
                    self.update_existing_post(
                        self.post_index[key],
                        post
                    )
                    continue

                self.seen.add(key)
                self.posts.append(post)
                self.post_index[key] = post

            print("Previously saved unique posts:", len(self.posts))

            # Seed the database with existing JSON records.
            # This also helps when upgrading an older project.
            if self.posts:
                self.pending_db_posts.update(
                    {
                        self.get_post_key(post): post
                        for post in self.posts
                        if self.get_post_key(post)
                    }
                )

        except (json.JSONDecodeError, OSError, ValueError) as error:
            print("Could not load previous posts:", error)
            raise

    # ==========================================
    # 3. Update an existing post
    # ==========================================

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

        existing["extraction_status"] = "success"

    # ==========================================
    # 4. Persist progress
    # ==========================================

    def save_progress(self, scroll_count, status):
        # Save the complete JSON snapshot.
        self.json_exporter.export_posts(self.posts)

        # Save only changed/new records to SQLite.
        # This avoids repeatedly writing the entire dataset.
        if self.pending_db_posts:
            changed_posts = list(self.pending_db_posts.values())

            self.database.save_posts(
                self.profile_identifier,
                changed_posts
            )

            print(
                "Database records processed:",
                len(changed_posts)
            )

            self.pending_db_posts.clear()

        # Save checkpoint information.
        last_post_key = None

        if self.posts:
            last_post_key = self.get_post_key(self.posts[-1])

        self.checkpoint_manager.save(
            profile_identifier=self.profile_identifier,
            profile_url=self.profile_url or self.page.url,
            status=status,
            scroll_count=scroll_count,
            last_post_key=last_post_key,
            discovered_count=len(self.seen),
            extracted_count=len(self.posts)
        )

        print("Checkpoint saved:", self.checkpoint_file)

    # ==========================================
    # 5. Extract visible posts
    # ==========================================


    def extract_visible_posts(self):

        articles = self.page.locator('[role="article"]')
        article_count = articles.count()

        print("Article containers found:", article_count)

        added = 0
        updated = 0

        # 1. Extract normal post/article containers.
        for i in range(article_count):
            try:
                post = self.extractor.extract_post(articles.nth(i))

                if not post:
                    continue

                key = self.get_post_key(post)

                if not key:
                    continue

                if key in self.seen:
                    existing = self.post_index.get(key)

                    if existing is not None:
                        self.update_existing_post(existing, post)
                        self.pending_db_posts[key] = existing
                        updated += 1

                else:
                    self.seen.add(key)
                    self.posts.append(post)
                    self.post_index[key] = post
                    self.pending_db_posts[key] = post
                    added += 1

                    print(
                        "New post extracted:",
                        post.get("post_id")
                    )

            except Exception as error:
                print(
                    f"Could not extract article {i + 1}:",
                    error
                )

        print("New article posts:", added)
        print("Updated article posts:", updated)

        # 2. Extract Reel grid cards independently.
        reel_added = self.extract_visible_reels()

        # 3. Return the combined number of newly discovered records.
        total_added = added + reel_added

        print("New Reel cards:", reel_added)
        print("Total new records this iteration:", total_added)

        return total_added


    # Extract publicly visible Reel grid cards
    # ==========================================


    def extract_visible_reels(self):

        reels = self.reel_grid_extractor.extract()

        added = 0
        updated = 0

        for reel in reels:

            key = self.get_post_key(reel)

            if not key:
                continue

            if key in self.seen:

                existing = self.post_index.get(key)

                if existing is not None:

                    existing["grid_metadata"] = reel.get(
                        "grid_metadata", {}
                    )

                    if not existing.get("images") and reel.get("images"):
                        existing["images"] = reel["images"]

                    # Queue updated record for SQLite.
                    self.pending_db_posts[key] = existing

                    updated += 1

            else:

                self.seen.add(key)
                self.posts.append(reel)

                # Maintain the in-memory index.
                self.post_index[key] = reel

                # Queue new Reel for SQLite.
                self.pending_db_posts[key] = reel

                added += 1

                print(
                    "New Reel grid card saved:",
                    reel.get("post_id")
                )

        print("New Reel cards:", added)
        print("Existing Reel cards refreshed:", updated)

        return added

    # ==========================================
    # 6. Scroll the actual feed container
    # ==========================================



    
    def scroll_feed_container(self):
        """
        Scroll the visible post or Reel area.

        Prefer a visible article. Fall back to a Reel card.
        If neither exists, use the page viewport.
        """

        articles = self.page.locator('[role="article"]')
        reels = self.page.locator(
            'a[aria-label="Reel tile preview"]'
        )

        target = None

        if articles.count() > 0:
            target = articles.first
            print("Scrolling using a visible post article.")

        elif reels.count() > 0:
            target = reels.first
            print("Scrolling using a visible Reel card.")

        else:
            print("No article or Reel card found. Scrolling page viewport.")

        if target is not None:
            box = target.bounding_box()

            if not box:
                target = None

        if target is None:
            viewport = self.page.evaluate("""
                () => ({
                    width: window.innerWidth,
                    height: window.innerHeight
                })
            """)

            x = viewport["width"] // 2
            y = viewport["height"] // 2

            before = {
                "windowScrollY": self.page.evaluate(
                    "() => window.scrollY"
                ),
                "containerScrollTop": None,
                "documentHeight": self.page.evaluate(
                    "() => document.documentElement.scrollHeight"
                )
            }

            self.page.mouse.move(x, y)
            self.page.mouse.wheel(0, 700)
            self.page.wait_for_timeout(3000)

            after = {
                "windowScrollY": self.page.evaluate(
                    "() => window.scrollY"
                ),
                "containerScrollTop": None,
                "documentHeight": self.page.evaluate(
                    "() => document.documentElement.scrollHeight"
                )
            }

        else:
            x = box["x"] + box["width"] / 2
            y = box["y"] + box["height"] / 2

            before = target.evaluate("""
                element => {
                    let node = element;

                    while (node && node !== document.body) {
                        const style = getComputedStyle(node);

                        if (
                            ['auto', 'scroll'].includes(style.overflowY) &&
                            node.scrollHeight > node.clientHeight + 50
                        ) {
                            return {
                                windowScrollY: window.scrollY,
                                containerScrollTop: node.scrollTop,
                                documentHeight:
                                    document.documentElement.scrollHeight
                            };
                        }

                        node = node.parentElement;
                    }

                    return {
                        windowScrollY: window.scrollY,
                        containerScrollTop: null,
                        documentHeight:
                            document.documentElement.scrollHeight
                    };
                }
            """)

            self.page.mouse.move(x, y)
            self.page.mouse.wheel(0, 700)
            self.page.wait_for_timeout(3000)

            after = target.evaluate("""
                element => {
                    let node = element;

                    while (node && node !== document.body) {
                        const style = getComputedStyle(node);

                        if (
                            ['auto', 'scroll'].includes(style.overflowY) &&
                            node.scrollHeight > node.clientHeight + 50
                        ) {
                            return {
                                windowScrollY: window.scrollY,
                                containerScrollTop: node.scrollTop,
                                documentHeight:
                                    document.documentElement.scrollHeight
                            };
                        }

                        node = node.parentElement;
                    }

                    return {
                        windowScrollY: window.scrollY,
                        containerScrollTop: null,
                        documentHeight:
                            document.documentElement.scrollHeight
                    };
                }
            """)

        window_moved = (
            after["windowScrollY"] > before["windowScrollY"]
        )

        container_moved = (
            before["containerScrollTop"] is not None
            and after["containerScrollTop"] is not None
            and after["containerScrollTop"] >
                before["containerScrollTop"]
        )

        moved = window_moved or container_moved

        print("Scroll state before:", before)
        print("Scroll state after:", after)
        print("Scroll movement detected:", moved)

        return {
            "previousTop": before["windowScrollY"],
            "currentTop": (
                after["windowScrollY"]
                if window_moved
                else (
                    after["containerScrollTop"]
                    if container_moved
                    else before["windowScrollY"]
                )
            ),
            "scrollHeight": after["documentHeight"],
            "clientHeight": self.page.evaluate(
                "() => window.innerHeight"
            ),
            "maxTop": max(
                0,
                after["documentHeight"] -
                self.page.evaluate("() => window.innerHeight")
            ),
            "cardsBefore": reels.count(),
            "cardsAfter": reels.count(),
            "moved": moved
        }

    # ==========================================
    # 7. Inspect articles after scrolling
    # ==========================================

    def inspect_after_scroll(self):
        print("\n========== POST-SCROLL INSPECTION ==========")

        articles = self.page.locator('[role="article"]')
        article_count = articles.count()

        print("Article count:", article_count)

        for i in range(article_count):
            article = articles.nth(i)

            try:
                text = article.inner_text(timeout=5000)

                print(f"\nARTICLE {i + 1}")
                print("Text length:", len(text))
                print("Text preview:", text[:300])

            except Exception as error:
                print(
                    f"Article {i + 1} inspection error:",
                    error
                )

        print("\n========== END INSPECTION ==========\n")

    # ==========================================
    # 8. Check Facebook access restrictions
    # ==========================================

    def check_access(self):
        current_url = self.page.url.lower()

        if (
            "/login" in current_url
            or "/checkpoint" in current_url
        ):
            raise RuntimeError(
                "Facebook access restriction encountered. "
                "Stopping this crawl."
            )

    # ==========================================
    # 9. Main crawling function
    # ==========================================

    def crawl(self, profile_url, max_scrolls=20):
        print("\nStarting post crawl")

        self.profile_url = profile_url

        self.load_previous_data()

        scroll_count = 0
        crawl_status = "interrupted"

        try:
            self.page.goto(
                profile_url,
                wait_until="domcontentloaded",
                timeout=60000
            )

            self.page.wait_for_timeout(3000)
            self.check_access()

            print("\n========== PAGE DIAGNOSTICS ==========")
            print("Current page URL:", self.page.url)
            print("Page title:", self.page.title())

            print(
                "Article containers:",
                self.page.locator('[role="article"]').count()
            )

            print("======================================")

            no_new_posts = 0

            for scroll_count in range(1, max_scrolls + 1):
                print(
                    f"\n========== SCROLL ITERATION "
                    f"{scroll_count} =========="
                )

                added = self.extract_visible_posts()

                print("New posts this iteration:", added)

                if added == 0:
                    no_new_posts += 1
                else:
                    no_new_posts = 0

                print("Total unique posts:", len(self.posts))

                # Persist after every extraction iteration.
                self.save_progress(
                    scroll_count,
                    "in_progress"
                )

                if no_new_posts >= 3:
                    print(
                        "\nNo new posts after 3 iterations. "
                        "Stopping visible-range crawl."
                    )
                    break

                scroll_info = self.scroll_feed_container()

                if scroll_info is None:
                    print(
                        "Unable to identify a scrollable container."
                    )
                    break

                if (
                    scroll_info["currentTop"] <=
                    scroll_info["previousTop"]
                ):
                    print("Feed did not move further.")
                    break

                self.page.wait_for_timeout(3000)
                self.check_access()

                self.inspect_after_scroll()

            crawl_status = "completed_visible_range"

        except Exception as error:
            crawl_status = "interrupted"

            print("\nCrawl interrupted:", error)

        finally:
            try:
                self.save_progress(
                    scroll_count,
                    crawl_status
                )
            except Exception as save_error:
                print("Final save failed:", save_error)

            print("\n========== FINAL SUMMARY ==========")
            print("Profile:", self.profile_identifier)
            print("Total unique posts:", len(self.posts))
            print("Posts JSON:", self.posts_file)
            print("Checkpoint:", self.checkpoint_file)
            print("Crawl status:", crawl_status)
            print("===================================")

        return self.posts

    # ==========================================
    # 10. Close database connection
    # ==========================================

    def close(self):
        self.database.close()
