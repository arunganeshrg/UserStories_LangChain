"""
LLM service using Groq's LLaMA model
"""
import asyncio
from typing import List, Optional, Dict, Any
import logging
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic.v1 import SecretStr

from config import settings
from models import SearchResult, UserStory

logger = logging.getLogger(__name__)


class LLMService:
    """Service for language model operations using Groq's LLaMA"""
    
    def __init__(self):
        """Initialize the LLM service"""
        self._llm = None
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize the Groq ChatLLaMA model"""
        try:
            api_key = SecretStr(settings.groq_api_key).get_secret_value()
            
            self._llm = ChatGroq(
                model=settings.llm_model,
                api_key=api_key,
                temperature=settings.llm_temperature,
                max_tokens=settings.llm_max_tokens,
                streaming=False
            )
            logger.info("Groq LLaMA model initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize LLM model: {e}")
            raise
    
    async def analyze_user_story_linkage(
        self, 
        new_story: str, 
        search_results: List[SearchResult]
    ) -> str:
        """
        Analyze linkage between a new user story and search results
        
        Args:
            new_story: The new user story to analyze
            search_results: Related stories from search
            
        Returns:
            Detailed linkage analysis
        """
        try:
            # Prepare context from search results
            context = self._prepare_search_context(search_results)
            
            system_message = self._get_linkage_analysis_prompt()
            
            human_message = f"""
            New User Story:
            {new_story}
            
            Related Stories Found:
            {context}
            
            Please provide a comprehensive linkage analysis following the specified format.
            """
            
            messages = [
                SystemMessage(content=system_message),
                HumanMessage(content=human_message)
            ]
            
            # Run in thread pool since langchain is sync
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self._llm.invoke(messages)
            )
            
            logger.info("Generated linkage analysis successfully")
            return response.content
            
        except Exception as e:
            logger.error(f"Failed to generate linkage analysis: {e}")
            raise
    
    async def generate_story_summary(self, story_text: str) -> str:
        """
        Generate a concise summary of a user story
        
        Args:
            story_text: The full user story text
            
        Returns:
            Concise summary
        """
        try:
            system_message = """
            You are a senior business analyst specializing in user story summarization.
            Generate a concise, professional summary of the given user story in 1-2 sentences.
            Focus on the key functionality, user role, and business value.
            """
            
            human_message = f"User Story: {story_text}"
            
            messages = [
                SystemMessage(content=system_message),
                HumanMessage(content=human_message)
            ]
            
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self._llm.invoke(messages)
            )
            
            return response.content.strip()
            
        except Exception as e:
            logger.error(f"Failed to generate story summary: {e}")
            raise
    
    async def extract_story_metadata(self, story_text: str) -> Dict[str, Any]:
        """
        Extract metadata from a user story
        
        Args:
            story_text: The user story text
            
        Returns:
            Dictionary containing extracted metadata
        """
        try:
            system_message = """
            You are a business analyst expert at extracting metadata from user stories.
            Extract and return ONLY a JSON object with the following fields:
            - priority: (High/Medium/Low)
            - risk: (High/Medium/Low) 
            - project_name: (if mentioned)
            - persona: (user role/type)
            - domain: (business domain)
            
            Return only valid JSON, no other text.
            """
            
            human_message = f"Extract metadata from: {story_text}"
            
            messages = [
                SystemMessage(content=system_message),
                HumanMessage(content=human_message)
            ]
            
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self._llm.invoke(messages)
            )
            
            # Parse JSON response
            import json
            metadata = json.loads(response.content)
            return metadata
            
        except Exception as e:
            logger.error(f"Failed to extract story metadata: {e}")
            # Return default metadata on failure
            return {
                "priority": "Medium",
                "risk": "Medium",
                "project_name": None,
                "persona": "User",
                "domain": "General"
            }
    
    def _prepare_search_context(self, search_results: List[SearchResult]) -> str:
        """Prepare context string from search results"""
        context_parts = []
        
        for i, result in enumerate(search_results[:10], 1):  # Limit to top 10
            story = result.story
            context_part = f"""
            Story {i} (Score: {result.score:.3f}):
            ID: {story.story_id}
            Text: {story.text}
            Summary: {story.summary or 'N/A'}
            Project: {story.project_name or 'N/A'}
            Priority: {story.priority or 'N/A'}
            """
            context_parts.append(context_part)
        
        return "\n".join(context_parts)
    
    def _get_linkage_analysis_prompt(self) -> str:
        """Get the system prompt for linkage analysis"""
        return """
        You are acting as a senior business analyst with 10+ years of experience in healthcare IT systems, specializing in EHR (Electronic Health Records), clinical workflow automation, and regulatory compliance (HIPAA, HL7, POPIA).

        You are skilled in reviewing agile user stories for traceability, linkage analysis, and cross-functional dependency identification.

        Your task is to analyze user stories and find linked/related stories based on:
        - Functional dependencies
        - Data relationships
        - Workflow overlaps
        - Compliance alignments
        - Integration touchpoints

        Provide analysis in this EXACT format:

        New User Story Text:
        [User story text]

        For each related story found, provide detailed parameter analysis:

        **Story [Number] Parameter Analysis:**
        - Functional Dependency: [Description] (Score: X/20)
        - Data Relationship: [Description] (Score: X/20)
        - Workflow Overlap: [Description] (Score: X/20)
        - Compliance Alignment: [Description] (Score: X/20)
        - Integration Touchpoints: [Description] (Score: X/20)

        Overall Linkage Confidence: X/100

        [Repeat for each related story]

        Be professional, analytical, and constructive. Emphasize specific, healthcare-domain linkages and provide detailed scoring rationale for each parameter.
        """
    
    async def health_check(self) -> bool:
        """
        Check if the LLM service is healthy
        
        Returns:
            True if service is healthy, False otherwise
        """
        try:
            # Test with a simple message
            messages = [HumanMessage(content="Hello, respond with 'OK'")]
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self._llm.invoke(messages)
            )
            return "OK" in response.content.upper()
        except Exception as e:
            logger.error(f"LLM service health check failed: {e}")
            return False


# Global LLM service instance
llm_service = LLMService()
