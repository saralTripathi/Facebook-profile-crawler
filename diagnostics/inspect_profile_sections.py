
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from crawler.browser import BrowserManager

URL = "https://www.facebook.com/TinyTrouble3/"

manager = BrowserManager(headless=False)

try:
    page = manager.start()

    page.goto(
        URL,
        wait_until="domcontentloaded",
        timeout=60000
    )

    page.wait_for_timeout(10000)

    result = page.evaluate("""
    () => {
        const links = [...document.querySelectorAll('a')];

        const navigation = links.map(a => ({
            text: (a.innerText || a.getAttribute('aria-label') || '').trim(),
            href: a.href
        })).filter(x =>
            /about|posts|reels|photos|videos|albums|friends/i.test(
                x.text + ' ' + x.href
            )
        );

        const images = [...document.querySelectorAll('img')].map(img => ({
            alt: img.alt,
            src: img.currentSrc || img.src,
            width: img.naturalWidth,
            height: img.naturalHeight
        })).filter(x => x.src);

        const meta = [...document.querySelectorAll('meta')].map(m => ({
            property: m.getAttribute('property'),
            name: m.getAttribute('name'),
            content: m.content
        })).filter(x =>
            /og:|description/i.test(
                (x.property || '') + ' ' + (x.name || '')
            )
        );

        return {
            url: location.href,
            title: document.title,
            navigation: navigation,
            images: images,
            metadata: meta,
            visibleText: document.body.innerText.slice(0, 7000)
        };
    }
    """)

    print("\\n========== PROFILE INSPECTION ==========")

    for key, value in result.items():
        print(f"\\n--- {key.upper()} ---")
        print(value)

finally:
    manager.close()
