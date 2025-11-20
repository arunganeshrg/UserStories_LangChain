"""
Embeddings service using Mistral AI
"""
import asyncio
from typing import List, Optional
import logging
from langchain_mistralai.embeddings import MistralAIEmbeddings
from pydantic.v1 import SecretStr

from config import settings

logger = logging.getLogger(__name__)


class EmbeddingsService:
    """Service for generating text embeddings using Mistral AI"""
    
    def __init__(self):
        """Initialize the embeddings service"""
        self._embeddings_model = None
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize the Mistral AI embeddings model"""
        try:
            api_key = SecretStr(settings.mistral_api_key).get_secret_value()
            
            self._embeddings_model = MistralAIEmbeddings(
                api_key=api_key,
                model=settings.embedding_model,
                endpoint=settings.embedding_endpoint,
                max_concurrent_requests=64,
                max_retries=5,
                timeout=120
            )
            logger.info("Mistral AI embeddings model initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize embeddings model: {e}")
            raise
    
    async def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text
        
        Args:
            text: Text to embed
            
        Returns:
            List of float values representing the embedding
        """
        try:
            if not text.strip():
                raise ValueError("Text cannot be empty")
            
            # Run in thread pool since langchain embeddings are sync
            loop = asyncio.get_event_loop()
            embedding = await loop.run_in_executor(
                None, 
                self._embeddings_model.embed_query, 
                text
            )
            
            logger.debug(f"Generated embedding for text of length {len(text)}")
            return embedding
            
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            raise
    
    async def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embeddings
        """
        try:
            if not texts:
                return []
            
            # Filter out empty texts
            valid_texts = [text for text in texts if text.strip()]
            if not valid_texts:
                raise ValueError("No valid texts to embed")
            
            # Run in thread pool since langchain embeddings are sync
            loop = asyncio.get_event_loop()
            embeddings = await loop.run_in_executor(
                None, 
                self._embeddings_model.embed_documents, 
                valid_texts
            )
            
            logger.info(f"Generated embeddings for {len(valid_texts)} documents")
            return embeddings
            
        except Exception as e:
            logger.error(f"Failed to generate embeddings: {e}")
            raise
    
    def get_dimensions(self) -> int:
        """Get the dimensionality of the embeddings"""
        return settings.vector_dimensions
    
    async def health_check(self) -> bool:
        """
        Check if the embeddings service is healthy
        
        Returns:
            True if service is healthy, False otherwise
        """
        try:
            # Test with a simple text
            test_embedding = await self.embed_text("health check")
            return len(test_embedding) == self.get_dimensions()
        except Exception as e:
            logger.error(f"Embeddings service health check failed: {e}")
            return False


# Global embeddings service instance
embeddings_service = EmbeddingsService()
