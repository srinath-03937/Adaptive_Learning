"""Database seed hook.

This platform is a universal dynamic learning ecosystem: no predefined courses,
roadmaps, or static subject catalogs are forced at startup. All courses, modules,
topics, quizzes, and reference notes are dynamically created from user search.
"""

import logging

from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


def seed_demo_data(db: Session) -> None:
    """No-op seed preserving a clean universal catalog."""
    logger.info("Universal dynamic mode active: no predefined courses seeded.")
