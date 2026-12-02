
import json
from datetime import datetime, timezone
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


def current_utc_time():
    return datetime.now(timezone.utc)


def json_dump(value):
    return json.dumps(value, ensure_ascii=False)


def json_load(value, default):
    try:
        return json.loads(value) if value else default
    except (json.JSONDecodeError, TypeError):
        return default


# ==========================================
# PROFILE TABLE
# ==========================================

class ProfileRecord(Base):

    __tablename__ = "profiles"

    id = Column(Integer, primary_key=True, autoincrement=True)

    profile_identifier = Column(
        String(255),
        nullable=False,
        unique=True
    )

    name = Column(String(255), nullable=True)
    profile_url = Column(Text, nullable=True)
    bio = Column(Text, nullable=True)

    profile_photo = Column(Text, nullable=True)
    profile_photo_source = Column(String(100), nullable=True)
    cover_photo = Column(Text, nullable=True)

    followers = Column(Integer, nullable=True)
    following = Column(Integer, nullable=True)
    friends = Column(Integer, nullable=True)
    talking_about = Column(Integer, nullable=True)

    category = Column(String(255), nullable=True)

    contact_info_json = Column(Text, default="{}")
    about_json = Column(Text, default="{}")
    metadata_json = Column(Text, default="{}")
    extraction_status_json = Column(Text, default="{}")

    crawl_status = Column(String(100), nullable=True)
    crawled_at = Column(String(100), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=current_utc_time
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=current_utc_time,
        onupdate=current_utc_time
    )


# ==========================================
# POST TABLE — EXISTING STRUCTURE PRESERVED
# ==========================================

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
        default=current_utc_time
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=current_utc_time,
        onupdate=current_utc_time
    )

    __table_args__ = (
        UniqueConstraint(
            "profile_identifier",
            "post_key",
            name="uq_profile_post"
        ),
    )


# ==========================================
# DATABASE MANAGER
# ==========================================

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

        # Creates missing tables without deleting existing tables.
        Base.metadata.create_all(self.engine)

        self.Session = sessionmaker(
            bind=self.engine,
            expire_on_commit=False
        )

    # ==========================================
    # PROFILE STORAGE
    # ==========================================

    def save_profile(self, profile_identifier, profile):

        session = self.Session()

        try:

            record = session.query(ProfileRecord).filter_by(
                profile_identifier=profile_identifier
            ).first()

            if record is None:
                record = ProfileRecord(
                    profile_identifier=profile_identifier
                )
                session.add(record)

            # Update scalar fields when a value is available.
            scalar_fields = [
                "name",
                "profile_url",
                "bio",
                "profile_photo",
                "profile_photo_source",
                "cover_photo",
                "followers",
                "following",
                "friends",
                "talking_about",
                "category",
                "crawl_status",
                "crawled_at"
            ]

            for field in scalar_fields:
                value = profile.get(field)

                if value is not None:
                    setattr(record, field, value)

            # Update structured JSON fields when supplied.
            json_fields = {
                "contact_info": "contact_info_json",
                "about": "about_json",
                "metadata": "metadata_json",
                "extraction_status": "extraction_status_json"
            }

            for source_field, db_field in json_fields.items():

                value = profile.get(source_field)

                if value is not None:
                    setattr(
                        record,
                        db_field,
                        json_dump(value)
                    )

            session.commit()

            return True

        except Exception:
            session.rollback()
            raise

        finally:
            session.close()

    # ==========================================
    # RETRIEVE ONE PROFILE
    # ==========================================

    def get_profile(self, profile_identifier):

        session = self.Session()

        try:

            record = session.query(ProfileRecord).filter_by(
                profile_identifier=profile_identifier
            ).first()

            if record is None:
                return None

            return {
                "profile_identifier": record.profile_identifier,
                "name": record.name,
                "profile_url": record.profile_url,
                "bio": record.bio,
                "profile_photo": record.profile_photo,
                "profile_photo_source": record.profile_photo_source,
                "cover_photo": record.cover_photo,
                "followers": record.followers,
                "following": record.following,
                "friends": record.friends,
                "talking_about": record.talking_about,
                "category": record.category,

                "contact_info": json_load(
                    record.contact_info_json, {}
                ),

                "about": json_load(
                    record.about_json, {}
                ),

                "metadata": json_load(
                    record.metadata_json, {}
                ),

                "extraction_status": json_load(
                    record.extraction_status_json, {}
                ),

                "crawl_status": record.crawl_status,
                "crawled_at": record.crawled_at
            }

        finally:
            session.close()

    # ==========================================
    # COUNT PROFILES
    # ==========================================

    def get_profile_count(self):

        session = self.Session()

        try:
            return session.query(ProfileRecord).count()

        finally:
            session.close()

    # ==========================================
    # EXISTING POST STORAGE METHODS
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
            record.images_json = json_dump(post["images"])

        if post.get("videos"):
            record.videos_json = json_dump(post["videos"])

        if post.get("engagement"):

            old_engagement = json_load(
                record.engagement_json, {}
            )

            old_engagement.update(post["engagement"])

            record.engagement_json = json_dump(old_engagement)

        record.extraction_status = (
            post.get("extraction_status") or "success"
        )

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

    def save_posts(self, profile_identifier, posts):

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

                    "images": json_load(
                        record.images_json, []
                    ),

                    "videos": json_load(
                        record.videos_json, []
                    ),

                    "engagement": json_load(
                        record.engagement_json, {}
                    ),

                    "extraction_status": record.extraction_status

                })

            return results

        finally:
            session.close()

    def get_post_count(self, profile_identifier):

        session = self.Session()

        try:

            return session.query(PostRecord).filter_by(
                profile_identifier=profile_identifier
            ).count()

        finally:
            session.close()

    def close(self):
        self.engine.dispose()
