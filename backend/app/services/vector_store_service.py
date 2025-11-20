"""
Production-ready Vector Store Service
Clean implementation with LangChain integration and proper metadata handling
"""

import asyncio
import time
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
import certifi

from pymongo import MongoClient
from pymongo.operations import SearchIndexModel
from langchain_mongodb import MongoDBAtlasVectorSearch
from langchain_core.documents import Document
from rank_bm25 import BM25Okapi
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from ..core.config import settings
from ..models import UserStory, SearchResult, SearchQuery
from .embeddings_service import embeddings_service

logger = logging.getLogger(__name__)


class VectorStoreService:
    """Production-ready vector store service with MongoDB Atlas"""
    
    def __init__(self):
        self._client: Optional[MongoClient] = None
        self._collection = None
        self._vector_store: Optional[MongoDBAtlasVectorSearch] = None
        self._bm25_index: Optional[BM25Okapi] = None
        self._tfidf_vectorizer: Optional[TfidfVectorizer] = None
        self._tfidf_matrix = None
        self._stories_cache: List[Dict] = []
        self._initialized: bool = False
    
    async def initialize(self) -> None:
        """Initialize the vector store service"""
        if self._initialized:
            return
        
        try:
            await self._initialize_connection()
            await self._initialize_indexes()
            self._initialized = True
            logger.info("Vector store service initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize vector store service: {e}")
            raise
    
    async def _initialize_connection(self) -> None:
        """Initialize MongoDB connection and vector store"""
        self._client = MongoClient(
            settings.mongodb_atlas_uri,
            tlsCAFile=certifi.where()
        )
        
        # Test connection
        self._client.admin.command('ping')
        
        # Get collection
        self._collection = self._client[settings.mongodb_database][settings.mongodb_collection]
        
        # Initialize LangChain vector store
        self._vector_store = MongoDBAtlasVectorSearch(
            embedding=embeddings_service.get_embeddings_model(),
            collection=self._collection,
            index_name=settings.vector_index_name
        )
        
        logger.info("MongoDB Atlas connection established")
    
    async def _initialize_indexes(self) -> None:
        """Initialize search indexes and in-memory indexes"""
        await self._ensure_search_indexes()
        await self._refresh_text_indexes()
    
    async def _ensure_search_indexes(self) -> None:
        """Ensure required MongoDB Atlas search indexes exist"""
        try:
            indexes = list(self._collection.list_search_indexes())
            index_names = {idx["name"]: idx.get("type") for idx in indexes}
            
            # Vector search index
            if settings.vector_index_name not in index_names:
                logger.info("Creating vector search index...")
                self._create_vector_index()
                await asyncio.sleep(20)  # Wait for index to be ready
            
            # BM25 search index
            if settings.bm25_index_name not in index_names:
                logger.info("Creating BM25 search index...")
                self._create_bm25_index()
                await asyncio.sleep(10)  # Wait for index to be ready
                
        except Exception as e:
            logger.error(f"Failed to ensure search indexes: {e}")
            raise
    
    def _create_vector_index(self) -> None:
        """Create MongoDB Atlas vector search index"""
        index_definition = SearchIndexModel(
            definition={
                "fields": [{
                    "type": "vector",
                    "path": "embedding",
                    "numDimensions": settings.vector_dimensions,
                    "similarity": "cosine"
                }]
            },
            name=settings.vector_index_name,
            type="vectorSearch"
        )
        self._collection.create_search_index(index_definition)
        logger.info(f"Created vector search index: {settings.vector_index_name}")
    
    def _create_bm25_index(self) -> None:
        """Create MongoDB Atlas BM25 search index"""
        index_definition = SearchIndexModel(
            definition={
                "mappings": {
                    "dynamic": False,
                    "fields": {
                        "text": {"type": "string", "analyzer": "lucene.standard"},
                        "summary": {"type": "string", "analyzer": "lucene.standard"},
                        "analysis_summary": {"type": "string", "analyzer": "lucene.standard"}
                    }
                }
            },
            name=settings.bm25_index_name,
            type="search"
        )
        self._collection.create_search_index(index_definition)
        logger.info(f"Created BM25 search index: {settings.bm25_index_name}")
    
    async def _refresh_text_indexes(self) -> None:
        """Refresh in-memory BM25 and TF-IDF indexes"""
        try:
            cursor = self._collection.find({}, {"text": 1, "story_id": 1, "_id": 1})
            stories = list(cursor)
            
            if not stories:
                logger.warning("No stories found for text indexing")
                return
            
            # Create BM25 index
            texts = [story.get("text", "") for story in stories]
            tokenized_texts = [text.lower().split() for text in texts]
            self._bm25_index = BM25Okapi(tokenized_texts)
            
            # Create TF-IDF index
            self._tfidf_vectorizer = TfidfVectorizer(
                stop_words='english',
                max_features=10000,
                ngram_range=(1, 2)
            )
            self._tfidf_matrix = self._tfidf_vectorizer.fit_transform(texts)
            self._stories_cache = stories
            
            logger.info(f"Refreshed text indexes with {len(stories)} stories")
            
        except Exception as e:
            logger.error(f"Failed to refresh text indexes: {e}")
    
    async def vector_search(
        self, 
        query: str, 
        limit: int = 10, 
        threshold: Optional[float] = None
    ) -> List[SearchResult]:
        """Perform vector similarity search using LangChain"""
        try:
            start_time = time.time()
            
            docs = self._vector_store.similarity_search_with_score(query, k=limit)
            
            results = []
            for i, (doc, score) in enumerate(docs):
                if threshold and score < threshold:
                    continue
                
                # Create UserStory from LangChain metadata
                story = self._create_story_from_langchain_doc(doc, i)
                
                result = SearchResult(
                    story=story,
                    score=float(score),
                    search_type="vector",
                    rank=i + 1
                )
                results.append(result)
            
            execution_time = time.time() - start_time
            logger.info(f"Vector search completed in {execution_time:.3f}s, found {len(results)} results")
            
            return results
            
        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            return []
    
    async def bm25_search(
        self, 
        query: str, 
        limit: int = 10, 
        threshold: Optional[float] = None
    ) -> List[SearchResult]:
        """Perform BM25 keyword search"""
        try:
            if not self._bm25_index:
                await self._refresh_text_indexes()
            
            if not self._bm25_index:
                logger.warning("BM25 index not available")
                return []

            start_time = time.time()
            query_tokens = query.lower().split()
            scores = self._bm25_index.get_scores(query_tokens)
            top_indices = np.argsort(scores)[::-1][:limit * 2]
            
            results = []
            rank = 1
            
            for idx in top_indices:
                if len(results) >= limit:
                    break
                
                score = scores[idx]
                if threshold and score < threshold:
                    continue
                
                # Get full story from MongoDB
                story_data = self._stories_cache[idx]
                full_story_data = self._collection.find_one({"_id": story_data["_id"]})
                
                if full_story_data:
                    story = self._doc_to_story(full_story_data)
                    result = SearchResult(
                        story=story,
                        score=float(score),
                        search_type="bm25",
                        rank=rank
                    )
                    results.append(result)
                    rank += 1
            
            execution_time = time.time() - start_time
            logger.info(f"BM25 search completed in {execution_time:.3f}s, found {len(results)} results")
            
            return results
            
        except Exception as e:
            logger.error(f"BM25 search failed: {e}")
            return []
    
    async def hybrid_search(
        self, 
        query: str, 
        limit: int = 10, 
        vector_weight: float = 0.6,
        bm25_weight: float = 0.4,
        threshold: Optional[float] = None
    ) -> List[SearchResult]:
        """Perform hybrid search combining vector and BM25"""
        try:
            start_time = time.time()
            
            # Get results from both search methods
            vector_results = await self.vector_search(query, limit * 2)
            bm25_results = await self.bm25_search(query, limit * 2)
            
            # Normalize and combine scores
            combined_scores = {}
            
            # Process vector results
            if vector_results:
                max_vector_score = max(r.score for r in vector_results)
                for result in vector_results:
                    story_id = result.story.story_id
                    normalized_score = result.score / max_vector_score if max_vector_score > 0 else 0
                    combined_scores[story_id] = {
                        "story": result.story,
                        "vector_score": normalized_score,
                        "bm25_score": 0.0
                    }
            
            # Process BM25 results
            if bm25_results:
                max_bm25_score = max(r.score for r in bm25_results)
                for result in bm25_results:
                    story_id = result.story.story_id
                    normalized_score = result.score / max_bm25_score if max_bm25_score > 0 else 0
                    
                    if story_id in combined_scores:
                        combined_scores[story_id]["bm25_score"] = normalized_score
                    else:
                        combined_scores[story_id] = {
                            "story": result.story,
                            "vector_score": 0.0,
                            "bm25_score": normalized_score
                        }
            
            # Calculate final scores and create results
            temp_results = []
            for story_id, scores in combined_scores.items():
                combined_score = (
                    vector_weight * scores["vector_score"] + 
                    bm25_weight * scores["bm25_score"]
                )
                
                if threshold and combined_score < threshold:
                    continue
                
                temp_results.append({
                    "story": scores["story"],
                    "score": combined_score,
                    "search_type": "hybrid"
                })
            
            # Sort and limit results
            temp_results.sort(key=lambda x: x["score"], reverse=True)
            temp_results = temp_results[:limit]
            
            # Create SearchResult objects with correct ranks
            final_results = []
            for i, result_data in enumerate(temp_results):
                result = SearchResult(
                    story=result_data["story"],
                    score=result_data["score"],
                    search_type=result_data["search_type"],
                    rank=i + 1
                )
                final_results.append(result)
            
            execution_time = time.time() - start_time
            logger.info(f"Hybrid search completed in {execution_time:.3f}s, found {len(final_results)} results")
            
            return final_results
            
        except Exception as e:
            logger.error(f"Hybrid search failed: {e}")
            return []
    
    async def search(self, query: SearchQuery) -> List[SearchResult]:
        """Perform search based on query type"""
        # Get initial results based on search type
        if query.search_type == "vector":
            results = await self.vector_search(query.query, query.limit, query.threshold)
        elif query.search_type == "bm25":
            results = await self.bm25_search(query.query, query.limit, query.threshold)
        elif query.search_type == "hybrid":
            results = await self.hybrid_search(
                query.query, 
                query.limit, 
                query.vector_weight,
                query.bm25_weight,
                query.threshold
            )
        else:
            raise ValueError(f"Unsupported search type: {query.search_type}")
        
        # Apply metadata filters
        filtered_results = self._apply_metadata_filters(
            results,
            priority_filter=query.priority_filter,
            risk_filter=query.risk_filter,
            project_filter=query.project_filter,
            domain_filter=query.domain_filter
        )
        
        return filtered_results
    
    async def add_story(self, story: UserStory) -> bool:
        """Add a single story using LangChain"""
        try:
            document = self._create_langchain_document(story)
            result = self._vector_store.add_documents([document])
            
            if result and len(result) > 0:
                await self._refresh_text_indexes()
                logger.info(f"Successfully added story: {story.story_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to add story {story.story_id}: {e}")
            return False
    
    async def add_stories_batch(self, stories: List[UserStory]) -> int:
        """Add multiple stories in batches using LangChain"""
        try:
            added_count = 0
            batch_size = 10
            
            for i in range(0, len(stories), batch_size):
                batch = stories[i:i + batch_size]
                documents = []
                
                for story in batch:
                    try:
                        document = self._create_langchain_document(story)
                        documents.append(document)
                    except Exception as e:
                        logger.warning(f"Failed to prepare document for story {story.story_id}: {e}")
                        continue
                
                if documents:
                    try:
                        result_ids = self._vector_store.add_documents(documents)
                        if result_ids:
                            added_count += len(result_ids)
                            logger.info(f"Added batch of {len(result_ids)} stories")
                    except Exception as e:
                        logger.error(f"Failed to add batch: {e}")
            
            await self._refresh_text_indexes()
            logger.info(f"Successfully added {added_count} out of {len(stories)} stories")
            return added_count
            
        except Exception as e:
            logger.error(f"Batch add failed: {e}")
            return 0
    
    def _create_langchain_document(self, story: UserStory) -> Document:
        """Create LangChain Document from UserStory"""
        # Handle date fields
        created_at = story.created_at
        if hasattr(created_at, 'isoformat'):
            created_at = created_at.isoformat()
        
        updated_at = story.updated_at
        if hasattr(updated_at, 'isoformat'):
            updated_at = updated_at.isoformat()
        
        metadata = {
            "story_id": story.story_id,
            "summary": story.summary,
            "project_name": story.project_name,
            "priority": story.priority,
            "risk": story.risk,
            "domain": story.domain,
            "created_at": created_at,
            "updated_at": updated_at,
            "analysis_summary": story.analysis_summary
        }
        
        # Add custom metadata
        if story.metadata:
            metadata.update(story.metadata)
        
        return Document(page_content=story.text, metadata=metadata)
    
    def _create_story_from_langchain_doc(self, doc: Document, index: int = 0) -> UserStory:
        """Create UserStory from LangChain Document"""
        metadata = doc.metadata
        
        # Handle datetime conversion
        created_at = None
        updated_at = None
        
        if metadata.get('created_at'):
            try:
                created_at = datetime.fromisoformat(metadata['created_at'])
            except:
                pass
        
        if metadata.get('updated_at'):
            try:
                updated_at = datetime.fromisoformat(metadata['updated_at'])
            except:
                pass
        
        return UserStory(
            story_id=metadata.get('story_id', f'UNKNOWN_{index+1}'),
            text=doc.page_content,
            summary=metadata.get('summary', ''),
            analysis_summary=metadata.get('analysis_summary'),
            project_name=metadata.get('project_name', ''),
            priority=metadata.get('priority', 'Medium'),
            risk=metadata.get('risk', 'Medium'),
            domain=metadata.get('domain'),
            metadata={k: v for k, v in metadata.items() if k not in [
                'story_id', 'summary', 'project_name', 'priority', 
                'risk', 'domain', 'created_at', 'updated_at', 'analysis_summary'
            ]},
            created_at=created_at,
            updated_at=updated_at
        )
    
    def _doc_to_story(self, doc: Dict[str, Any]) -> UserStory:
        """Convert MongoDB document to UserStory"""
        # Handle datetime fields
        created_at = doc.get("created_at", "")
        if not created_at:
            created_at = datetime.now().isoformat()
        
        updated_at = doc.get("updated_at", "")
        if not updated_at:
            updated_at = datetime.now().isoformat()
        
        # Handle both camelCase and snake_case field names
        story_id = doc.get("story_id") or doc.get("storyId", "")
        if not story_id:
            logger.error(f"Document missing story_id. Keys: {list(doc.keys())}")
            story_id = "MISSING_STORY_ID"
        
        return UserStory(
            story_id=story_id,
            text=doc.get("text", ""),
            summary=doc.get("summary", ""),
            analysis_summary=doc.get("analysis_summary", ""),
            project_name=doc.get("project_name") or doc.get("projectName", ""),
            priority=doc.get("priority", "Medium"),
            risk=doc.get("risk", "Low"),
            domain=doc.get("domain"),
            metadata=doc.get("metadata", {}),
            created_at=created_at,
            updated_at=updated_at
        )
    
    def _apply_metadata_filters(
        self, 
        results: List[SearchResult], 
        priority_filter: Optional[List[str]] = None,
        risk_filter: Optional[List[str]] = None,
        project_filter: Optional[List[str]] = None,
        domain_filter: Optional[List[str]] = None
    ) -> List[SearchResult]:
        """Apply metadata filters to search results"""
        if not any([priority_filter, risk_filter, project_filter, domain_filter]):
            return results
        
        filtered_results = []
        for result in results:
            story = result.story
            
            # Apply priority filter
            if priority_filter and story.priority not in priority_filter:
                continue
            
            # Apply risk filter
            if risk_filter and story.risk not in risk_filter:
                continue
            
            # Apply project filter
            if project_filter and story.project_name not in project_filter:
                continue
            
            # Apply domain filter
            if domain_filter:
                if not story.domain or story.domain not in domain_filter:
                    continue
            
            filtered_results.append(result)
        
        # Update ranks after filtering
        for i, result in enumerate(filtered_results):
            result.rank = i + 1
        
        return filtered_results

    async def get_health_status(self) -> Dict[str, Any]:
        """Get service health status"""
        try:
            if not self._client:
                return {"status": "unhealthy", "error": "Not initialized"}
            
            self._client.admin.command('ping')
            count = self._collection.estimated_document_count()
            
            return {
                "status": "healthy",
                "mongodb_connected": True,
                "documents_count": count,
                "vector_store_initialized": self._vector_store is not None,
                "bm25_index_initialized": self._bm25_index is not None,
                "initialized": self._initialized
            }
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "mongodb_connected": False,
                "initialized": False
            }
    
    async def cleanup(self) -> None:
        """Cleanup resources"""
        try:
            if self._client:
                self._client.close()
                logger.info("MongoDB connection closed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")

    async def get_available_filters(self) -> Dict[str, List[str]]:
        """Get available filter options from the database"""
        try:
            # Use aggregation pipeline to get unique values
            pipeline = [
                {
                    "$group": {
                        "_id": None,
                        "priorities": {"$addToSet": "$priority"},
                        "risks": {"$addToSet": "$risk"},
                        "projects": {"$addToSet": "$project_name"},
                        "domains": {"$addToSet": "$domain"}
                    }
                }
            ]
            
            result = list(self._collection.aggregate(pipeline))
            
            if result:
                filters = result[0]
                return {
                    "priorities": sorted([p for p in filters.get("priorities", []) if p]),
                    "risks": sorted([r for r in filters.get("risks", []) if r]),
                    "projects": sorted([p for p in filters.get("projects", []) if p]),
                    "domains": sorted([d for d in filters.get("domains", []) if d])
                }
            else:
                return {"priorities": [], "risks": [], "projects": [], "domains": []}
                
        except Exception as e:
            logger.error(f"Failed to get filter options: {e}")
            return {"priorities": [], "risks": [], "projects": [], "domains": []}


# Create service instance
vector_store_service = VectorStoreService()
