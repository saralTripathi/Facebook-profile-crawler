
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Text,
    DateTime,
    UniqueConstraint
)
from sqlalchemy.orm import declarative_base, sessionmaker


Base = declarative_base()


class PostRecord(Base):

    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, autoincrement=True)

    profile_identifier = Column(String(255), nullable=False)
    post_key = Column(String(1024), nullable=False)

    post_id = Column(String(255), nullable=True)
    permalink = Column(Text, nullable=True)
    post_type = Column(String(50), nullable=True)

    author = Column(String(255), nullable=True)
    post_text = Column(Text, nullable=True)
    timestamp_text = Column(String(255), nullable=True)

    images_json = Column(Text, default="[]")
    videos_json = Column(Text, default="[]")
    engagement_json = Column(Text, default="{}")

    extraction_status = Column(String(50), default="success")

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        UniqueConstraint(
            "profile_identifier",
            "post_key",
            name="uq_profile_post"
        ),
    )


class DatabaseManager:

    def __init__(self, database_url):

        self.database_url = database_url

        self.engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False}
            if database_url.startswith("sqlite")
            else {},
            pool_pre_ping=True
        )

        Base.metadata.create_all(self.engine)

        self.Session = sessionmaker(
            bind=self.engine,
            expire_on_commit=False
        )

    # ==========================================
    # Generate unique post key
    # ==========================================

    def get_post_key(self, post):

        post_id = post.get("post_id")
        permalink = post.get("permalink")

        if post_id:
            return f"id:{post_id}"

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
    # Update existing record
    # ==========================================

    def update_record(self, record, post):

        record.post_id = post.get("post_id") or record.post_id

        record.permalink = (
            post.get("permalink") or record.permalink
        )

        record.post_type = (
            post.get("post_type") or record.post_type
        )

        record.author = (
            post.get("author") or record.author
        )

        record.post_text = (
            post.get("post_text") or record.post_text
        )

        record.timestamp_text = (
            post.get("timestamp_text") or record.timestamp_text
        )

        if post.get("images"):
            record.images_json = json.dumps(
                post["images"],
                ensure_ascii=False
            )

        if post.get("videos"):
            record.videos_json = json.dumps(
                post["videos"],
                ensure_ascii=False
            )

        if post.get("engagement"):

            old_engagement = json.loads(
                record.engagement_json or "{}"
            )

            old_engagement.update(
                post["engagement"]
            )

            record.engagement_json = json.dumps(
                old_engagement,
                ensure_ascii=False
            )

        record.extraction_status = (
            post.get("extraction_status") or "success"
        )

    # ==========================================
    # Save one post
    # ==========================================

    def save_post(self, profile_identifier, post):

        post_key = self.get_post_key(post)

        if not post_key:
            return False

        session = self.Session()

        try:

            record = session.query(PostRecord).filter_by(
                profile_identifier=profile_identifier,
                post_key=post_key
            ).first()

            if record is None:

                record = PostRecord(
                    profile_identifier=profile_identifier,
                    post_key=post_key
                )

                session.add(record)

            self.update_record(record, post)

            session.commit()

            return True

        except Exception:

            session.rollback()
            raise

        finally:
            session.close()

    # ==========================================
    # Save multiple posts in one transaction
    # ==========================================

    def save_posts(self, profile_identifier, posts):
        """
        Save multiple posts in one transaction.
        Existing records are updated instead of duplicated.
        """

        session = self.Session()

        processed_count = 0

        try:

            for post in posts:

                post_key = self.get_post_key(post)

                if not post_key:
                    continue

                record = session.query(PostRecord).filter_by(
                    profile_identifier=profile_identifier,
                    post_key=post_key
                ).first()

                if record is None:

                    record = PostRecord(
                        profile_identifier=profile_identifier,
                        post_key=post_key
                    )

                    session.add(record)

                self.update_record(record, post)

                processed_count += 1

            session.commit()

            print(
                "Posts processed in batch:",
                processed_count
            )

            return processed_count

        except Exception:

            session.rollback()
            raise

        finally:
            session.close()

    # ==========================================
    # Retrieve posts
    # ==========================================

    def get_posts(self, profile_identifier):

        session = self.Session()

        try:

            records = session.query(PostRecord).filter_by(
                profile_identifier=profile_identifier
            ).all()

            results = []

            for record in records:

                results.append({

                    "post_id": record.post_id,
                    "permalink": record.permalink,
                    "post_type": record.post_type,
                    "author": record.author,
                    "post_text": record.post_text,
                    "timestamp_text": record.timestamp_text,

                    "images": json.loads(
                        record.images_json or "[]"
                    ),

                    "videos": json.loads(
                        record.videos_json or "[]"
                    ),

                    "engagement": json.loads(
                        record.engagement_json or "{}"
                    ),

                    "extraction_status": record.extraction_status

                })

            return results

        finally:
            session.close()

    # ==========================================
    # Count posts
    # ==========================================

    def get_post_count(self, profile_identifier):

        session = self.Session()

        try:

            return session.query(PostRecord).filter_by(
                profile_identifier=profile_identifier
            ).count()

        finally:
            session.close()

    # ==========================================
    # Close database connection
    # ==========================================

    def close(self):

        self.engine.dispose()
