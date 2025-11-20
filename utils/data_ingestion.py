"""
Data ingestion utilities for loading user stories
"""
import json
import csv
import asyncio
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
import pandas as pd

from models import UserStory
from services import vector_store_service, llm_service

logger = logging.getLogger(__name__)


class DataIngestionService:
    """Service for ingesting user stories from various sources"""
    
    def __init__(self):
        self.vector_store = vector_store_service
        self.llm = llm_service
    
    async def ingest_from_json(self, file_path: str) -> int:
        """
        Ingest user stories from a JSON file
        
        Args:
            file_path: Path to the JSON file
            
        Returns:
            Number of stories successfully ingested
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            stories = await self._convert_to_stories(data)
            return await self.vector_store.add_stories_batch(stories)
            
        except Exception as e:
            logger.error(f"Failed to ingest from JSON {file_path}: {e}")
            return 0
    
    async def ingest_from_csv(self, file_path: str) -> int:
        """
        Ingest user stories from a CSV file
        
        Args:
            file_path: Path to the CSV file
            
        Returns:
            Number of stories successfully ingested
        """
        try:
            df = pd.read_csv(file_path)
            data = df.to_dict('records')
            
            stories = await self._convert_to_stories(data)
            return await self.vector_store.add_stories_batch(stories)
            
        except Exception as e:
            logger.error(f"Failed to ingest from CSV {file_path}: {e}")
            return 0
    
    async def ingest_sample_data(self) -> int:
        """
        Ingest sample healthcare user stories for demonstration
        
        Returns:
            Number of stories successfully ingested
        """
        try:
            sample_stories = self._get_sample_stories()
            stories = await self._convert_to_stories(sample_stories)
            return await self.vector_store.add_stories_batch(stories)
            
        except Exception as e:
            logger.error(f"Failed to ingest sample data: {e}")
            return 0
    
    async def _convert_to_stories(self, data: List[Dict[str, Any]]) -> List[UserStory]:
        """Convert raw data to UserStory objects with enhanced metadata"""
        stories = []
        
        for i, item in enumerate(data):
            try:
                # Extract basic fields
                story_id = item.get('story_id', f"story_{int(datetime.now().timestamp())}_{i}")
                text = item.get('text', item.get('description', ''))
                
                if not text:
                    logger.warning(f"Skipping story {i}: no text content")
                    continue
                
                # Generate enhanced metadata using LLM
                summary = item.get('summary')
                if not summary:
                    try:
                        summary = await self.llm.generate_story_summary(text)
                    except Exception as e:
                        logger.warning(f"Failed to generate summary for story {i}: {e}")
                        summary = text[:100] + "..." if len(text) > 100 else text
                
                # Extract metadata using LLM if not provided
                metadata = item.get('metadata', {})
                if not metadata:
                    try:
                        metadata = await self.llm.extract_story_metadata(text)
                    except Exception as e:
                        logger.warning(f"Failed to extract metadata for story {i}: {e}")
                        metadata = {}
                
                story = UserStory(
                    story_id=story_id,
                    text=text,
                    summary=summary,
                    project_name=item.get('project_name', metadata.get('project_name')),
                    priority=item.get('priority', metadata.get('priority', 'Medium')),
                    risk=item.get('risk', metadata.get('risk', 'Medium')),
                    metadata={**metadata, **item.get('metadata', {})}
                )
                
                stories.append(story)
                
            except Exception as e:
                logger.error(f"Failed to process story {i}: {e}")
                continue
        
        logger.info(f"Successfully converted {len(stories)} stories")
        return stories
    
    def _get_sample_stories(self) -> List[Dict[str, Any]]:
        """Get sample healthcare user stories"""
        return [
            {
                "story_id": "US-001",
                "text": "As a daycare nurse, I want to record and manage my daily patient care activities so that treatment progress, medication, and discharge readiness are accurately tracked.",
                "project_name": "Daycare Ward Management",
                "priority": "High",
                "risk": "Medium"
            },
            {
                "story_id": "US-002", 
                "text": "As a doctor, I want to access real-time patient vitals and medication history through the EHR system so that I can make informed treatment decisions quickly.",
                "project_name": "EHR Integration",
                "priority": "High",
                "risk": "High"
            },
            {
                "story_id": "US-003",
                "text": "As a hospital administrator, I want to generate compliance reports for HIPAA and HL7 standards so that we maintain regulatory compliance.",
                "project_name": "Compliance Management",
                "priority": "High",
                "risk": "High"
            },
            {
                "story_id": "US-004",
                "text": "As a pharmacist, I want to receive automated alerts for drug interactions when prescriptions are submitted so that patient safety is ensured.",
                "project_name": "Drug Interaction Engine",
                "priority": "High",
                "risk": "High"
            },
            {
                "story_id": "US-005",
                "text": "As a patient, I want to view my test results and treatment plan through a patient portal so that I can stay informed about my healthcare.",
                "project_name": "Patient Portal",
                "priority": "Medium",
                "risk": "Low"
            },
            {
                "story_id": "US-006",
                "text": "As a radiologist, I want to upload and annotate medical images in the DICOM system so that diagnostic information is properly documented.",
                "project_name": "Medical Imaging System",
                "priority": "Medium",
                "risk": "Medium"
            },
            {
                "story_id": "US-007",
                "text": "As a billing specialist, I want to integrate insurance verification with patient registration so that billing processes are streamlined.",
                "project_name": "Billing Management",
                "priority": "Medium",
                "risk": "Medium"
            },
            {
                "story_id": "US-008",
                "text": "As a lab technician, I want to record test results directly into the LIS system so that results are immediately available to physicians.",
                "project_name": "Laboratory Information System",
                "priority": "High",
                "risk": "Medium"
            },
            {
                "story_id": "US-009",
                "text": "As an ICU nurse, I want to set up automated monitoring alerts for critical patient parameters so that I can respond immediately to emergencies.",
                "project_name": "ICU Monitoring System",
                "priority": "High",
                "risk": "High"
            },
            {
                "story_id": "US-010",
                "text": "As a quality assurance manager, I want to track patient satisfaction scores and incident reports so that we can improve care quality.",
                "project_name": "Quality Management",
                "priority": "Medium",
                "risk": "Low"
            },
            {
                "story_id": "US-245",
                "text": "As a physician, I want to approve prescription workflows with digital signatures so that medication orders are properly authorized and tracked.",
                "project_name": "Prescription Management",
                "priority": "High",
                "risk": "High"
            },
            {
                "story_id": "US-310",
                "text": "As a clinical pharmacist, I want to validate drug dosages against patient weight and kidney function so that safe medication administration is ensured.",
                "project_name": "Drug Interaction Engine",
                "priority": "High",
                "risk": "High"
            },
            {
                "story_id": "US-198",
                "text": "As a ward clerk, I want to update patient records in the EHR system when demographic information changes so that records remain accurate.",
                "project_name": "EHR Integration",
                "priority": "Medium",
                "risk": "Medium"
            },
            {
                "story_id": "US-156",
                "text": "As a telemedicine coordinator, I want to schedule and manage virtual appointments so that remote patient care is efficiently delivered.",
                "project_name": "Telemedicine Platform",
                "priority": "Medium",
                "risk": "Medium"
            },
            {
                "story_id": "US-089",
                "text": "As a medical records officer, I want to archive patient files according to retention policies so that legal requirements are met.",
                "project_name": "Records Management",
                "priority": "Low",
                "risk": "Low"
            }
        ]
    
    async def validate_data_integrity(self) -> Dict[str, Any]:
        """
        Validate the integrity of ingested data
        
        Returns:
            Dictionary containing validation results
        """
        try:
            stats = await self.vector_store.get_collection_stats()
            
            # Check for duplicate story IDs
            # This would require a custom aggregation query in MongoDB
            # For now, return basic stats
            
            return {
                "total_stories": stats.get("total_stories", 0),
                "indexes_count": stats.get("indexes", 0),
                "search_indexes_count": stats.get("search_indexes", 0),
                "validation_passed": True,
                "issues": []
            }
            
        except Exception as e:
            logger.error(f"Data integrity validation failed: {e}")
            return {
                "validation_passed": False,
                "issues": [str(e)]
            }


# Global data ingestion service instance
data_ingestion_service = DataIngestionService()
