
from config import (
    BROWSER_HEADLESS,
    FACEBOOK_PROFILES,
    PROFILES_DIR
)

from crawler.browser import BrowserManager
from crawler.profile_crawler import ProfileCrawler
from crawler.post_crawler import PostCrawler


def main():

    browser_manager = BrowserManager(
        headless=BROWSER_HEADLESS
    )

    try:
        print("\n========================================")
        print("       FACEBOOK PROFILE CRAWLER")
        print("========================================")

        # Start one browser session for all profiles.
        page = browser_manager.start()

        profile_crawler = ProfileCrawler(
            page=page,
            output_dir=PROFILES_DIR
        )

        total_profiles = len(FACEBOOK_PROFILES)
        successful_profiles = 0
        failed_profiles = 0

        for index, profile_url in enumerate(
            FACEBOOK_PROFILES,
            start=1
        ):

            print("\n\n========================================")
            print(
                f"PROFILE {index}/{total_profiles}"
            )
            print("URL:", profile_url)
            print("========================================")

            profile_identifier = (
                profile_crawler.get_profile_identifier(
                    profile_url
                )
            )

            if not profile_identifier:
                print("Could not identify this profile. Skipping.")
                failed_profiles += 1
                continue

            profile_output_dir = (
                PROFILES_DIR / profile_identifier
            )

            post_crawler = None

            try:
                # Extract profile information.
                profile_result = profile_crawler.crawl(
                    profile_url
                )

                if not profile_result:
                    print(
                        "Profile extraction unsuccessful. "
                        "Skipping post crawl for this profile."
                    )
                    failed_profiles += 1
                    continue

                print("\n========== PROFILE SUMMARY ==========")

                for key, value in profile_result.items():
                    print(f"{key}: {value}")

                # Extract posts and videos.
                post_crawler = PostCrawler(
                    page=page,
                    output_dir=profile_output_dir
                )

                posts = post_crawler.crawl(
                    profile_url,
                    max_scrolls=20
                )

                print("\n========== PROFILE CRAWL RESULT ==========")
                print("Profile:", profile_identifier)
                print("Posts extracted:", len(posts))
                print("==========================================")

                successful_profiles += 1

            except Exception as error:
                failed_profiles += 1

                print(
                    f"\nError processing {profile_identifier}:",
                    error
                )

            finally:
                if post_crawler is not None:
                    try:
                        post_crawler.close()
                    except Exception as close_error:
                        print(
                            "Database close error:",
                            close_error
                        )

        print("\n\n========================================")
        print("          FINAL CRAWL SUMMARY")
        print("========================================")
        print("Total profiles:", total_profiles)
        print("Successful profiles:", successful_profiles)
        print("Failed profiles:", failed_profiles)
        print("========================================")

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
