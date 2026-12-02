from config import (
    BROWSER_HEADLESS,
    FACEBOOK_PROFILES,
    PROFILES_DIR,
)

from crawler.browser import BrowserManager
from crawler.profile_crawler import ProfileCrawler
from crawler.post_crawler import PostCrawler


def print_profile_summary(profile_identifier, profile_result):
    print("\n========== PROFILE SUMMARY ==========")
    print("Profile:", profile_identifier)
    for key, value in profile_result.items():
        print(f"{key}: {value}")


def main():
    browser_manager = BrowserManager(headless=BROWSER_HEADLESS)

    total_profiles = len(FACEBOOK_PROFILES)
    successful_profiles = 0
    failed_profiles = 0
    total_posts_discovered = 0
    total_reel_cards_discovered = 0

    try:
        print("\n========================================")
        print("       FACEBOOK PROFILE CRAWLER")
        print("========================================")

        # One browser session is reused for all configured profiles.
        page = browser_manager.start()
        profile_crawler = ProfileCrawler(
            page=page,
            output_dir=PROFILES_DIR,
        )

        for index, profile_url in enumerate(FACEBOOK_PROFILES, start=1):
            print("\n\n========================================")
            print(f"PROFILE {index}/{total_profiles}")
            print("URL:", profile_url)
            print("========================================")

            profile_identifier = profile_crawler.get_profile_identifier(
                profile_url
            )
            if not profile_identifier:
                print("Could not identify this profile. Skipping.")
                failed_profiles += 1
                continue

            profile_output_dir = PROFILES_DIR / profile_identifier
            post_crawler = None

            try:
                profile_result = profile_crawler.crawl(profile_url)
                if not profile_result:
                    print(
                        "Profile extraction unsuccessful. "
                        "Skipping Posts and Reels for this profile."
                    )
                    failed_profiles += 1
                    continue

                print_profile_summary(profile_identifier, profile_result)

                post_crawler = PostCrawler(
                    page=page,
                    output_dir=profile_output_dir,
                )

                # Crawl the normal Posts section independently.
                print("\n========== POSTS SECTION ==========")
                posts = post_crawler.crawl(
                    profile_url,
                    max_scrolls=20,
                    section="posts",
                )
                post_count = len(posts)
                total_posts_discovered += post_count
                print("Posts records in posts.json:", post_count)

                # Crawl the Reels tab independently. Reel grid records are
                # metadata discoveries, not confirmed video downloads.
                print("\n========== REELS SECTION ==========")
                reels = post_crawler.crawl(
                    profile_url,
                    max_scrolls=20,
                    section="reels",
                )
                reel_count = len(reels)
                total_reel_cards_discovered += reel_count
                print("Reel grid records in reels.json:", reel_count)
                print(
                    "Reminder: Reel grid-card discovery does not mean "
                    "the video file was extracted or downloaded."
                )

                print("\n========== PROFILE CRAWL RESULT ==========")
                print("Profile:", profile_identifier)
                print("Posts records:", post_count)
                print("Reel grid records:", reel_count)
                print("Posts output:", profile_output_dir / "posts.json")
                print("Reels output:", profile_output_dir / "reels.json")
                print("==========================================")

                successful_profiles += 1

            except Exception as error:
                failed_profiles += 1
                print(f"\nError processing {profile_identifier}:", error)

            finally:
                if post_crawler is not None:
                    try:
                        post_crawler.close()
                    except Exception as close_error:
                        print("Database close error:", close_error)

        print("\n\n========================================")
        print("          FINAL CRAWL SUMMARY")
        print("========================================")
        print("Total profiles:", total_profiles)
        print("Successful profiles:", successful_profiles)
        print("Failed profiles:", failed_profiles)
        print("Posts records returned:", total_posts_discovered)
        print("Reel grid records returned:", total_reel_cards_discovered)
        print("========================================")
        print(
            "Counts represent records returned by the visible-range "
            "crawler, not guaranteed complete profile history."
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
