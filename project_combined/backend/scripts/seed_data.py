"""
Seed the database with a realistic dataset: an admin, a manager, several
creator users, content items across every type/status, generation jobs
covering every AI feature, notifications, activity logs, and the template
catalog shown on the frontend's /templates screen.

Usage:
    python scripts/seed_data.py
"""
import random
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from faker import Faker  # noqa: E402

from app.core.security import hash_password  # noqa: E402
from app.db.session import SyncSessionLocal, sync_engine  # noqa: E402
from app.models import Base  # noqa: E402
from app.models.activity_log import ActivityLog  # noqa: E402
from app.models.content import (  # noqa: E402
    ContentItem,
    ContentStatus,
    ContentType,
    ExportRecord,
    GenerationJob,
    GenerationStatus,
    GenerationType,
    Template,
)
from app.models.notification import Notification, NotificationType  # noqa: E402
from app.models.user import AuthProvider, User, UserRole  # noqa: E402

fake = Faker()
Faker.seed(42)
random.seed(42)

PLATFORMS = ["YouTube", "Instagram", "Twitter", "Blog", "TikTok", "LinkedIn"]
TEMPLATE_CATALOG = [
    ("YouTube to Blog", "Blog", "Turn a long-form video transcript into an SEO-ready blog post."),
    ("Podcast Highlights", "Social", "Extract quotable moments from a podcast episode as social posts."),
    ("Instagram Reel Caption", "Caption", "Punchy, hook-driven captions tuned for Reels engagement."),
    ("Multi-language Rollout", "Translation", "Translate a caption into five languages in one pass."),
    ("LinkedIn Thought Leadership", "Social", "Reframe a video talk into a LinkedIn-native long post."),
    ("Hashtag Booster", "Hashtags", "Generate platform-tuned hashtag sets for maximum discovery."),
    ("Webinar Recap", "Blog", "Summarize a 60-minute webinar into a scannable recap article."),
    ("Short-form Video Teaser", "Video", "Generate a 15-second vertical teaser clip from a text prompt."),
]


def seed():
    Base.metadata.create_all(bind=sync_engine)
    db = SyncSessionLocal()

    try:
        if db.query(User).count() > 0:
            print("Database already contains data -- skipping seed.")
            return

        # --- Users ---
        admin = User(
            id=uuid.uuid4(), name="Ava Thompson", email="admin@repurpose.ai",
            hashed_password=hash_password("Admin123!"), role=UserRole.ADMIN,
            auth_provider=AuthProvider.LOCAL, is_active=True, is_verified=True, plan="enterprise",
        )
        manager = User(
            id=uuid.uuid4(), name="Marcus Lee", email="manager@repurpose.ai",
            hashed_password=hash_password("Manager123!"), role=UserRole.MANAGER,
            auth_provider=AuthProvider.LOCAL, is_active=True, is_verified=True, plan="pro",
        )
        creators = [
            User(
                id=uuid.uuid4(), name=fake.name(), email=f"creator{i}@repurpose.ai",
                hashed_password=hash_password("Creator123!"), role=UserRole.USER,
                auth_provider=AuthProvider.LOCAL, is_active=True, is_verified=True,
                plan=random.choice(["free", "pro", "pro", "enterprise"]),
                last_login_at=datetime.now(timezone.utc) - timedelta(days=random.randint(0, 10)),
            )
            for i in range(1, 9)
        ]
        db.add_all([admin, manager, *creators])
        db.flush()

        # --- Templates ---
        for name, category, description in TEMPLATE_CATALOG:
            db.add(
                Template(
                    id=uuid.uuid4(), name=name, category=category, description=description,
                    prompt_template=f"Generate {category.lower()} content: {description}",
                    uses=random.randint(10, 4000),
                )
            )

        # --- Content items + generation jobs + exports + notifications + activity logs ---
        job_type_by_content_type = {
            ContentType.VIDEO: [
                GenerationType.TRANSCRIPT, GenerationType.SUMMARY, GenerationType.CAPTION,
                GenerationType.HASHTAGS, GenerationType.BLOG, GenerationType.SOCIAL_POST,
            ],
            ContentType.AUDIO: [GenerationType.TRANSCRIPT, GenerationType.SUMMARY, GenerationType.BLOG],
            ContentType.TEXT: [
                GenerationType.SUMMARY, GenerationType.TRANSLATION, GenerationType.SOCIAL_POST,
            ],
            ContentType.IMAGE: [GenerationType.CAPTION, GenerationType.HASHTAGS],
        }

        titles = [
            "How We 10x'd Organic Reach in 90 Days", "Behind the Scenes: Product Launch Week",
            "Founder AMA - Scaling Content Ops", "5 Lessons From Our Worst Campaign",
            "Customer Success Story: Nova Retail", "Weekly Marketing Roundup Ep. 12",
            "Building a Content Engine From Scratch", "Q3 Growth Recap and 2027 Roadmap",
        ]

        for creator in creators:
            num_items = random.randint(3, 7)
            for _ in range(num_items):
                content_type = random.choice(list(job_type_by_content_type.keys()))
                status = random.choices(
                    [ContentStatus.COMPLETED, ContentStatus.PROCESSING, ContentStatus.FAILED, ContentStatus.DRAFT],
                    weights=[0.6, 0.2, 0.1, 0.1],
                )[0]
                created_at = datetime.now(timezone.utc) - timedelta(days=random.randint(0, 60))
                content = ContentItem(
                    id=uuid.uuid4(), owner_id=creator.id, title=random.choice(titles),
                    content_type=content_type, status=status,
                    platforms=random.sample(PLATFORMS, k=random.randint(1, 3)),
                    file_path=f"/app/uploads/{creator.id}/seed_{uuid.uuid4().hex[:8]}.mp4",
                    file_url=f"/media/{creator.id}/seed_{uuid.uuid4().hex[:8]}.mp4",
                    mime_type="video/mp4" if content_type == ContentType.VIDEO else "audio/mpeg",
                    file_size_bytes=random.randint(2_000_000, 500_000_000),
                    duration_seconds=round(random.uniform(30, 1800), 1),
                    created_at=created_at, updated_at=created_at,
                )
                db.add(content)
                db.flush()

                db.add(ActivityLog(
                    id=uuid.uuid4(), user_id=creator.id, action="content.upload",
                    resource_type="content_item", resource_id=str(content.id),
                    description=f"Uploaded '{content.title}'.",
                    created_at=created_at, updated_at=created_at,
                ))

                if status in (ContentStatus.COMPLETED, ContentStatus.FAILED):
                    for job_type in random.sample(
                        job_type_by_content_type[content_type],
                        k=min(3, len(job_type_by_content_type[content_type])),
                    ):
                        job_status = GenerationStatus.COMPLETED if status == ContentStatus.COMPLETED else GenerationStatus.FAILED
                        job = GenerationJob(
                            id=uuid.uuid4(), content_item_id=content.id, owner_id=creator.id,
                            job_type=job_type, status=job_status,
                            input_params={"seed": True},
                            result_text=fake.paragraph(nb_sentences=4) if job_status == GenerationStatus.COMPLETED else None,
                            error_message=None if job_status == GenerationStatus.COMPLETED else "Provider timeout.",
                            tokens_used=random.randint(50, 900),
                            processing_ms=random.randint(200, 8000),
                            created_at=created_at, updated_at=created_at,
                        )
                        db.add(job)
                        db.flush()

                        db.add(ActivityLog(
                            id=uuid.uuid4(), user_id=creator.id,
                            action=f"generation.{job_type.value}.{job_status.value}",
                            resource_type="generation_job", resource_id=str(job.id),
                            description=f"{job_type.value.replace('_', ' ').title()} job {job_status.value} for '{content.title}'.",
                            created_at=created_at, updated_at=created_at,
                        ))

                        if job_status == GenerationStatus.COMPLETED and random.random() < 0.5:
                            db.add(ExportRecord(
                                id=uuid.uuid4(), content_item_id=content.id, owner_id=creator.id,
                                export_format=random.choice(["pdf", "docx", "csv", "json"]),
                                file_path=f"/app/uploads/{creator.id}/exports/seed_{uuid.uuid4().hex[:8]}.pdf",
                                file_url=f"/media/{creator.id}/exports/seed_{uuid.uuid4().hex[:8]}.pdf",
                                created_at=created_at, updated_at=created_at,
                            ))

                        db.add(Notification(
                            id=uuid.uuid4(), user_id=creator.id,
                            type=NotificationType.JOB_COMPLETED if job_status == GenerationStatus.COMPLETED else NotificationType.JOB_FAILED,
                            title=f"{job_type.value.replace('_', ' ').title()} {'completed' if job_status == GenerationStatus.COMPLETED else 'failed'}",
                            message=f"Your {job_type.value.replace('_', ' ')} for '{content.title}' is ready." if job_status == GenerationStatus.COMPLETED else "Something went wrong -- please retry.",
                            is_read=random.random() < 0.4,
                            created_at=created_at, updated_at=created_at,
                        ))

        db.commit()
        print("Seed complete:")
        print(f"  Admin login:    admin@repurpose.ai / Admin123!")
        print(f"  Manager login:  manager@repurpose.ai / Manager123!")
        print(f"  Creator login:  creator1@repurpose.ai / Creator123!  (creator1..creator8)")

    finally:
        db.close()


if __name__ == "__main__":
    seed()
