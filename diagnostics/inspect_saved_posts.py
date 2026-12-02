
import json
from pathlib import Path

posts_file = Path(
    "data/profiles/TinyTrouble3/posts.json"
)

with open(posts_file, "r", encoding="utf-8") as file:
    posts = json.load(file)

print("\nTOTAL POSTS:", len(posts))

for index, post in enumerate(posts, start=1):

    print("\n" + "=" * 50)

    print("POST:", index)
    print("ID:", post.get("post_id"))
    print("AUTHOR:", post.get("author"))
    print("TYPE:", post.get("post_type"))
    print("PERMALINK:", post.get("permalink"))
    print("TIMESTAMP:", post.get("timestamp_text"))

    print(
        "IMAGE COUNT:",
        len(post.get("images", []))
    )

    print(
        "VIDEO COUNT:",
        len(post.get("videos", []))
    )

    print(
        "ENGAGEMENT:",
        post.get("engagement")
    )
