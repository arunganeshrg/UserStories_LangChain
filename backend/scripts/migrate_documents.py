"""
Production-ready migration script for existing documents
"""

import asyncio
import sys
import os
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent.parent
sys.path.insert(0, str(backend_path))

from app.services.vector_store_service import vector_store_service
from app.models import UserStory
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def migrate_existing_documents():
    """Migrate existing documents to use LangChain's add_documents method"""
    try:
        # Initialize service
        await vector_store_service.initialize()
        
        # Get current collection stats
        health = await vector_store_service.get_health_status()
        total_docs = health.get("documents_count", 0)
        
        logger.info(f"Found {total_docs} documents to potentially migrate")
        
        if total_docs == 0:
            logger.info("No documents found to migrate")
            return
        
        # Get all existing documents
        collection = vector_store_service._collection
        cursor = collection.find({})
        existing_docs = list(cursor)
        
        # Convert to UserStory objects
        stories_to_migrate = []
        for doc in existing_docs:
            try:
                story = vector_store_service._doc_to_story(doc)
                stories_to_migrate.append(story)
            except Exception as e:
                logger.error(f"Failed to convert document {doc.get('_id')}: {e}")
                continue
        
        logger.info(f"Converted {len(stories_to_migrate)} documents to UserStory objects")
        
        if not stories_to_migrate:
            logger.warning("No valid stories found to migrate")
            return
        
        # Confirm migration
        response = input(f"\nMigrate {len(stories_to_migrate)} stories? (y/N): ")
        if response.lower() != 'y':
            logger.info("Migration cancelled")
            return
        
        # Clear existing collection
        logger.info("Clearing existing collection...")
        result = collection.delete_many({})
        logger.info(f"Deleted {result.deleted_count} documents")
        
        # Re-add using LangChain
        logger.info("Re-adding stories using LangChain...")
        added_count = await vector_store_service.add_stories_batch(stories_to_migrate)
        
        logger.info(f"Migration completed: {added_count}/{len(stories_to_migrate)} stories migrated")
        
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        raise
    finally:
        await vector_store_service.cleanup()


if __name__ == "__main__":
    asyncio.run(migrate_existing_documents())
