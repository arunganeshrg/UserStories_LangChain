"""
Embeddings service for handling text embeddings with MistralAI
"""

import logging
from typing import List, Optional
from langchain_mistralai import MistralAIEmbeddings

from ..core.config import settings

logger = logging.getLogger(__name__)


class EmbeddingsService:
    """Service for generating text embeddings"""
    
    def __init__(self):
        self._embeddings_model: Optional[MistralAIEmbeddings] = None
        self._initialized: bool = False
    
    async def initialize(self) -> None:
        """Initialize the embeddings service"""
        if self._initialized:
            return
        
        try:
            self._embeddings_model = MistralAIEmbeddings(
                model=settings.mistral_model,
                mistral_api_key=settings.mistral_api_key
            )
            self._initialized = True
            logger.info("Embeddings service initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize embeddings service: {e}")
            raise
    
    def get_embeddings_model(self) -> MistralAIEmbeddings:
        """Get the embeddings model"""
        if not self._initialized or not self._embeddings_model:
            raise RuntimeError("Embeddings service not initialized")
        return self._embeddings_model
    
    async def embed_text(self, text: str) -> List[float]:
        """Generate embeddings for a single text"""
        if not self._initialized:
            await self.initialize()
        
        try:
            embeddings = await self._embeddings_model.aembed_query(text)
            return embeddings
        except Exception as e:
            logger.error(f"Failed to generate embeddings: {e}")
            raise
    
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts"""
        if not self._initialized:
            await self.initialize()
        
        try:
            embeddings = await self._embeddings_model.aembed_documents(texts)
            return embeddings
        except Exception as e:
            logger.error(f"Failed to generate batch embeddings: {e}")
            raise
    
    async def get_health_status(self) -> dict:
        """Get service health status"""
        try:
            if not self._initialized:
                return {"status": "unhealthy", "error": "Not initialized"}
            
            # Test with a simple embedding
            await self.embed_text("test")
            return {
                "status": "healthy",
                "model": settings.mistral_model,
                "initialized": self._initialized
            }
        except Exception as e:
            return {
                "status": "unhealthy", 
                "error": str(e),
                "initialized": self._initialized
            }


# Create service instance
embeddings_service = EmbeddingsService()
