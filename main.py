
from config import (
    BROWSER_HEADLESS,
    FACEBOOK_PROFILES,
    PROFILES_DIR,
)

from crawler.browser import BrowserManager
from crawler.profile_crawler import ProfileCrawler
from crawler.post_crawler import PostCrawler

from downloader.image_downloader import download_reel_images
from downloader.video_downloader import download_reel_videos


def print_profile_summary(profile_identifier, profile_result):
    print("\n========== PROFILE SUMMARY ==========")
    print("Profile:", profile_identifier)

    for key, value in profile_result.items():
        print(f"{key}: {value}")


def main():

    browser_manager = BrowserManager(headless=BROWSER_HEADLESS)

    # -------------------------------------
    # INITIALIZE COUNTERS
    # -------------------------------------

    total_profiles = len(FACEBOOK_PROFILES)

    successful_profiles = 0
    failed_profiles = 0

    total_posts_discovered = 0
    total_reel_cards_discovered = 0

    total_images_downloaded = 0
    total_images_failed = 0
    total_images_skipped = 0

    total_videos_downloaded = 0
    total_videos_failed = 0
    total_videos_skipped = 0
    total_reels_without_video_url = 0

    try:

        print("\n========================================")
        print("       FACEBOOK PROFILE CRAWLER")
        print("========================================")

        # -------------------------------------
        # START ONE BROWSER SESSION
        # -------------------------------------

        page = browser_manager.start()

        profile_crawler = ProfileCrawler(
            page=page,
            output_dir=PROFILES_DIR,
        )

        # -------------------------------------
        # PROCESS ALL CONFIGURED PROFILES
        # -------------------------------------

        for index, profile_url in enumerate(
            FACEBOOK_PROFILES,
            start=1,
        ):

            print("\n\n========================================")
            print(f"PROFILE {index}/{total_profiles}")
            print("URL:", profile_url)
            print("========================================")

            profile_identifier = (
                profile_crawler.get_profile_identifier(profile_url)
            )

            if not profile_identifier:

                print("Could not identify this profile. Skipping.")
                failed_profiles += 1
                continue

            profile_output_dir = PROFILES_DIR / profile_identifier

            # -------------------------------------
            # PROFILE PROCESSING
            # -------------------------------------

            try:

                # 1. PROFILE INFORMATION
                print("\n========== PROFILE INFORMATION ==========")

                profile_result = profile_crawler.crawl(profile_url)

                if not profile_result:

                    print(
                        "Profile extraction unsuccessful. "
                        "Skipping Posts and Reels for this profile."
                    )

                    failed_profiles += 1
                    continue

                print_profile_summary(
                    profile_identifier,
                    profile_result,
                )

                # -------------------------------------
                # INITIALIZE POST CRAWLER
                # -------------------------------------

                post_crawler = PostCrawler(
                    page=page,
                    output_dir=profile_output_dir,
                )

                # -------------------------------------
                # 2. NORMAL POSTS
                # -------------------------------------

                print("\n========== POSTS SECTION ==========")

                posts = post_crawler.crawl(
                    profile_url,
                    max_scrolls=20,
                    section="posts",
                )

                post_count = len(posts)

                total_posts_discovered += post_count

                print("Posts records in posts.json:", post_count)

                # -------------------------------------
                # 3. REELS METADATA
                # -------------------------------------

                print("\n========== REELS SECTION ==========")

                reels = post_crawler.crawl(
                    profile_url,
                    max_scrolls=20,
                    section="reels",
                )

                reel_count = len(reels)

                total_reel_cards_discovered += reel_count

                print("Reel grid records in reels.json:", reel_count)

                # Inspect every Reel discovered for this profile.
                # This covers all configured profiles; grid discovery itself
                # remains subject to max_scrolls above.
                video_extraction_result = post_crawler.enrich_reel_video_urls(
                    reels,
                    max_reels=None,
                    wait_ms=5000,
                )
                print("Individual Reels inspected:", video_extraction_result["checked"])
                print("Direct video URLs captured:", video_extraction_result["direct_urls"])

                # -------------------------------------
                # 4. DOWNLOAD REEL THUMBNAIL IMAGES
                # -------------------------------------

                print("\n========== REEL IMAGE DOWNLOAD ==========")

                image_result = {
                    "attempted": 0,
                    "downloaded": 0,
                    "failed": 0,
                    "skipped": 0,
                }

                try:

                    image_result = download_reel_images(
                        profile_output_dir
                    )

                    total_images_downloaded += image_result["downloaded"]
                    total_images_failed += image_result["failed"]
                    total_images_skipped += image_result["skipped"]

                    print(
                        "Images attempted:",
                        image_result["attempted"],
                    )

                    print(
                        "Images downloaded:",
                        image_result["downloaded"],
                    )

                    print(
                        "Images failed:",
                        image_result["failed"],
                    )

                    print(
                        "Images already available:",
                        image_result["skipped"],
                    )

                except Exception as image_error:

                    print(
                        "Reel image download error:",
                        image_error,
                    )

                    print(
                        "Continuing with the remaining profile processing."
                    )

                # -------------------------------------
                # 5. DOWNLOAD REEL VIDEOS
                # -------------------------------------

                print("\n========== REEL VIDEO DOWNLOAD ==========")

                video_result = {
                    "attempted": 0,
                    "downloaded": 0,
                    "failed": 0,
                    "skipped": 0,
                    "no_video_url": 0,
                }

                try:

                    video_result = download_reel_videos(
                        profile_output_dir
                    )

                    total_videos_downloaded += video_result["downloaded"]
                    total_videos_failed += video_result["failed"]
                    total_videos_skipped += video_result["skipped"]

                    total_reels_without_video_url += (
                        video_result["no_video_url"]
                    )

                    print(
                        "Videos attempted:",
                        video_result["attempted"],
                    )

                    print(
                        "Videos downloaded:",
                        video_result["downloaded"],
                    )

                    print(
                        "Videos failed:",
                        video_result["failed"],
                    )

                    print(
                        "Videos already available:",
                        video_result["skipped"],
                    )

                    print(
                        "Reels without direct video URL:",
                        video_result["no_video_url"],
                    )

                except Exception as video_error:

                    print(
                        "Reel video download error:",
                        video_error,
                    )

                    print(
                        "Continuing with the remaining profile processing."
                    )

                # -------------------------------------
                # 6. PROFILE RESULT
                # -------------------------------------

                print("\n========== PROFILE CRAWL RESULT ==========")

                print("Profile:", profile_identifier)

                print("Posts records:", post_count)

                print("Reel grid records:", reel_count)

                print(
                    "Images downloaded:",
                    image_result["downloaded"],
                )

                print(
                    "Images failed:",
                    image_result["failed"],
                )

                print(
                    "Videos downloaded:",
                    video_result["downloaded"],
                )

                print(
                    "Videos failed:",
                    video_result["failed"],
                )

                print(
                    "Posts output:",
                    profile_output_dir / "posts.json",
                )

                print(
                    "Reels output:",
                    profile_output_dir / "reels.json",
                )

                print(
                    "Reel media directory:",
                    profile_output_dir / "media" / "reels",
                )

                print(
                    "Video media directory:",
                    profile_output_dir / "media" / "videos",
                )

                print("==========================================")

                successful_profiles += 1

            except Exception as error:

                failed_profiles += 1

                print(
                    f"\nError processing {profile_identifier}:",
                    error,
                )

        # -------------------------------------
        # 7. FINAL CRAWL SUMMARY
        # -------------------------------------

        print("\n\n========================================")
        print("          FINAL CRAWL SUMMARY")
        print("========================================")

        print("\n--- PROFILE STATISTICS ---")

        print("Total profiles:", total_profiles)
        print("Successful profiles:", successful_profiles)
        print("Failed profiles:", failed_profiles)

        print("\n--- DISCOVERED RECORDS ---")

        print(
            "Posts records returned:",
            total_posts_discovered,
        )

        print(
            "Reel grid records returned:",
            total_reel_cards_discovered,
        )

        print("\n--- REEL IMAGE DOWNLOADS ---")

        print(
            "Images downloaded:",
            total_images_downloaded,
        )

        print(
            "Images failed:",
            total_images_failed,
        )

        print(
            "Images already available:",
            total_images_skipped,
        )

        print("\n--- REEL VIDEO DOWNLOADS ---")

        print(
            "Videos downloaded:",
            total_videos_downloaded,
        )

        print(
            "Videos failed:",
            total_videos_failed,
        )

        print(
            "Videos already available:",
            total_videos_skipped,
        )

        print(
            "Reels without direct video URL:",
            total_reels_without_video_url,
        )

        print("\n========================================")

        print(
            "\nNote: Counts represent records returned by the "
            "visible-range crawler, not guaranteed complete profile history."
        )

        print(
            "Reel image downloads are thumbnail/image downloads. "
            "They do not confirm that Reel video files were downloaded."
        )

        print(
            "Video downloads require accessible direct video URLs."
        )

        input("\nPress Enter to close browser...")

    except KeyboardInterrupt:

        print("\nCrawl stopped by user.")

    except Exception as error:

        print("\nCrawler startup error:", error)

    finally:

        browser_manager.close()

        print("\nBrowser closed.")


if __name__ == "__main__":
    main()
