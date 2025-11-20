"""
Script to initialize the system with sample data
"""
import asyncio
import logging
from utils.data_ingestion import data_ingestion_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def main():
    """Initialize the system with sample healthcare user stories"""
    try:
        logger.info("Starting system initialization...")
        
        # Ingest sample data
        logger.info("Ingesting sample user stories...")
        added_count = await data_ingestion_service.ingest_sample_data()
        logger.info(f"Successfully added {added_count} sample stories")
        
        # Validate data integrity
        logger.info("Validating data integrity...")
        validation_result = await data_ingestion_service.validate_data_integrity()
        
        if validation_result["validation_passed"]:
            logger.info("Data validation passed successfully")
            logger.info(f"Total stories in database: {validation_result['total_stories']}")
        else:
            logger.warning(f"Data validation issues: {validation_result['issues']}")
        
        logger.info("System initialization completed successfully")
        
    except Exception as e:
        logger.error(f"System initialization failed: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
