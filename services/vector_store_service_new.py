"""
Vector store service with MongoDB Atlas integration
"""
import asyncio
import time
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import certifi
import tempfile

from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.operations import SearchIndexModel
from langchain_mongodb import MongoDBAtlasVectorSearch
from langchain_core.documents import Document
from rank_bm25 import BM25Okapi
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import settings
from models import UserStory, SearchResult, SearchQuery
from services.embeddings_service import embeddings_service

logger = logging.getLogger(__name__)


class VectorStoreService:
    """Service for vector operations with MongoDB Atlas"""
    
    def __init__(self):
        """Initialize the vector store service"""
        self._client = None
        self._collection = None
        self._vector_store = None
        self._bm25_index = None
        self._tfidf_vectorizer = None
        self._tfidf_matrix = None
        self._stories_cache = []
        self._initialized = False

    async def _ensure_initialized(self):
        """Ensure the service is initialized"""
        if not self._initialized:
            self._initialize_connection()
            await self._initialize_text_search()
            self._initialized = True

    def _initialize_connection(self):
        """Initialize MongoDB connection and vector store"""
        try:
            # Initialize MongoDB client
            self._client = MongoClient(
                settings.mongodb_atlas_uri,
                tlsCAFile=certifi.where()
            )
            
            # Get collection
            self._collection = self._client[settings.mongodb_database][settings.mongodb_collection]
            
            # Initialize vector store
            self._vector_store = MongoDBAtlasVectorSearch(
                embedding=embeddings_service._embeddings_model,
                collection=self._collection,
                index_name=settings.vector_index_name
            )
            
            # Initialize search indexes
            self._ensure_search_indexes()
            
            logger.info("MongoDB Atlas vector store initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize vector store: {e}")
            raise

    def _ensure_search_indexes(self):
        """Ensure required search indexes exist"""
        try:
            indexes = list(self._collection.list_search_indexes())
            index_names = {idx["name"]: idx.get("type") for idx in indexes}
            
            # Check if vector search index exists
            if settings.vector_index_name not in index_names:
                logger.info("Creating vector search index...")
                self._create_vector_index()
                time.sleep(20)  # Wait for index to be ready
                
            # Check if BM25 search index exists
            if settings.bm25_index_name not in index_names:
                logger.info("Creating BM25 search index...")
                self._create_bm25_index()
                time.sleep(10)  # Wait for index to be ready
            
        except Exception as e:
            logger.error(f"Failed to ensure search indexes: {e}")
            raise

    def _create_vector_index(self):
        """Create vector search index"""
        fields = [
            {
                "type": "vector",
                "path": "embedding",
                "numDimensions": settings.vector_dimensions,
                "similarity": "cosine"
            }
        ]
        
        index_definition = SearchIndexModel(
            definition={"fields": fields},
            name=settings.vector_index_name,
            type="vectorSearch"
        )
        
        self._collection.create_search_index(index_definition)
        logger.info(f"Created vector search index: {settings.vector_index_name}")

    def _create_bm25_index(self):
        """Create BM25 search index for text search"""
        index_definition = SearchIndexModel(
            definition={
                "mappings": {
                    "dynamic": False,
                    "fields": {
                        "title": {
                            "type": "string",
                            "analyzer": "lucene.standard"
                        },
                        "text": {
                            "type": "string",
                            "analyzer": "lucene.standard"
                        },
                        "description": {
                            "type": "string",
                            "analyzer": "lucene.standard"
                        },
                        "tags": {
                            "type": "string",
                            "analyzer": "lucene.standard"
                        }
                    }
                }
            },
            name=settings.bm25_index_name,
            type="search"
        )
        
        self._collection.create_search_index(index_definition)
        logger.info(f"Created BM25 search index: {settings.bm25_index_name}")

    async def _initialize_text_search(self):
        """Initialize BM25 and TF-IDF indexes for text search"""
        try:
            # Load all stories for text search indexing
            await self._refresh_text_indexes()
            logger.info("Text search indexes initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize text search indexes: {e}")

    async def _refresh_text_indexes(self):
        """Refresh BM25 and TF-IDF indexes with current data"""
        try:
            # Fetch all stories
            cursor = self._collection.find({}, {"text": 1, "story_id": 1, "_id": 1})
            stories = list(cursor)
            
            if not stories:
                logger.warning("No stories found for text indexing")
                return
            
            # Prepare texts for indexing
            texts = [story.get("text", "") for story in stories]
            
            # Create BM25 index
            tokenized_texts = [text.lower().split() for text in texts]
            self._bm25_index = BM25Okapi(tokenized_texts)
            
            # Create TF-IDF index
            self._tfidf_vectorizer = TfidfVectorizer(
                stop_words='english',
                max_features=10000,
                ngram_range=(1, 2)
            )
            self._tfidf_matrix = self._tfidf_vectorizer.fit_transform(texts)
            
            # Cache stories for quick lookup
            self._stories_cache = stories
            
            logger.info(f"Refreshed text indexes with {len(stories)} stories")
            
        except Exception as e:
            logger.error(f"Failed to refresh text indexes: {e}")

    async def vector_search(
        self, 
        query: str, 
        limit: int = 4, 
        threshold: Optional[float] = None
    ) -> List[SearchResult]:
        """Perform vector similarity search"""
        try:
            await self._ensure_initialized()
            
            start_time = time.time()
            
            # Perform vector search
            docs = self._vector_store.similarity_search_with_score(query, k=limit)
            
            results = []
            for i, (doc, score) in enumerate(docs):
                if threshold and score < threshold:
                    continue
                
                # Convert document to story
                story = self._doc_to_story(doc.metadata)
                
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
        limit: int = 4, 
        threshold: Optional[float] = None
    ) -> List[SearchResult]:
        """Perform BM25 keyword search"""
        try:
            await self._ensure_initialized()
            
            if not self._bm25_index:
                await self._refresh_text_indexes()
            
            if not self._bm25_index:
                logger.warning("BM25 index not available")
                return []

            start_time = time.time()
            
            # Tokenize query
            query_tokens = query.lower().split()
            
            # Get BM25 scores
            scores = self._bm25_index.get_scores(query_tokens)
            
            # Get top results
            top_indices = np.argsort(scores)[::-1][:limit * 2]
            
            results = []
            rank = 1
            
            for idx in top_indices:
                if len(results) >= limit:
                    break
                
                score = scores[idx]
                if threshold and score < threshold:
                    continue
                
                # Get story data
                story_data = self._stories_cache[idx]
                
                # Fetch full story from MongoDB
                full_story_data = self._collection.find_one({"_id": story_data["_id"]})
                if not full_story_data:
                    continue
                
                # Convert to UserStory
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

    async def atlas_text_search(
        self, 
        query: str, 
        limit: int = 4, 
        threshold: Optional[float] = None
    ) -> List[SearchResult]:
        """Perform text search using MongoDB Atlas Search (BM25-based)"""
        try:
            await self._ensure_initialized()
            
            start_time = time.time()
            
            # Create aggregation pipeline for Atlas Search
            pipeline = [
                {
                    "$search": {
                        "index": settings.bm25_index_name,
                        "text": {
                            "query": query,
                            "path": ["title", "text", "description", "tags"]
                        }
                    }
                },
                {
                    "$addFields": {
                        "score": {"$meta": "searchScore"}
                    }
                },
                {"$limit": limit},
                {
                    "$match": {
                        "score": {"$gte": threshold} if threshold else {"$gte": 0}
                    }
                }
            ]
            
            # Execute search
            cursor = self._collection.aggregate(pipeline)
            documents = list(cursor)
            
            results = []
            for i, doc in enumerate(documents):
                story = self._doc_to_story(doc)
                result = SearchResult(
                    story=story,
                    score=float(doc.get("score", 0.0)),
                    search_type="atlas_text",
                    rank=i + 1
                )
                results.append(result)
            
            execution_time = time.time() - start_time
            logger.info(f"Atlas text search completed in {execution_time:.3f}s, found {len(results)} results")
            
            return results
            
        except Exception as e:
            logger.error(f"Atlas text search failed: {e}")
            return []

    async def hybrid_search(
        self, 
        query: str, 
        limit: int = 4, 
        vector_weight: float = 0.6,
        bm25_weight: float = 0.4,
        threshold: Optional[float] = None
    ) -> List[SearchResult]:
        """Perform hybrid search combining vector and BM25"""
        try:
            await self._ensure_initialized()
            
            start_time = time.time()
            
            # Perform both searches
            vector_results = await self.vector_search(query, limit * 2)
            
            # Choose BM25 method based on configuration
            if settings.use_atlas_text_search:
                bm25_results = await self.atlas_text_search(query, limit * 2)
            else:
                bm25_results = await self.bm25_search(query, limit * 2)
            
            # Combine and normalize scores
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
                max_bm25_score = max(r.score for r in bm25_results) if bm25_results else 1.0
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
            
            # Calculate combined scores
            final_results = []
            for story_id, scores in combined_scores.items():
                combined_score = (
                    vector_weight * scores["vector_score"] + 
                    bm25_weight * scores["bm25_score"]
                )
                
                if threshold and combined_score < threshold:
                    continue
                
                result = SearchResult(
                    story=scores["story"],
                    score=combined_score,
                    search_type="hybrid",
                    rank=0
                )
                final_results.append(result)
            
            # Sort by combined score and limit results
            final_results.sort(key=lambda x: x.score, reverse=True)
            final_results = final_results[:limit]
            
            # Set ranks
            for i, result in enumerate(final_results):
                result.rank = i + 1
            
            execution_time = time.time() - start_time
            logger.info(f"Hybrid search completed in {execution_time:.3f}s, found {len(final_results)} results")
            
            return final_results
            
        except Exception as e:
            logger.error(f"Hybrid search failed: {e}")
            return []

    async def search(self, query: SearchQuery) -> List[SearchResult]:
        """Perform search based on query type"""
        if query.search_type == "vector":
            return await self.vector_search(
                query.query, 
                query.limit, 
                query.threshold
            )
        elif query.search_type == "bm25":
            # Choose between Atlas text search and in-memory BM25
            if settings.use_atlas_text_search:
                return await self.atlas_text_search(
                    query.query, 
                    query.limit, 
                    query.threshold
                )
            else:
                return await self.bm25_search(
                    query.query, 
                    query.limit, 
                    query.threshold
                )
        elif query.search_type == "hybrid":
            return await self.hybrid_search(
                query.query, 
                query.limit, 
                threshold=query.threshold
            )
        else:
            raise ValueError(f"Unsupported search type: {query.search_type}")

    def _doc_to_story(self, doc: Dict[str, Any]) -> UserStory:
        """Convert MongoDB document to UserStory object"""
        return UserStory(
            story_id=doc.get("story_id", ""),
            text=doc.get("text", ""),
            summary=doc.get("summary", ""),
            project_name=doc.get("project_name", ""),
            priority=doc.get("priority", "Medium"),
            risk=doc.get("risk", "Low"),
            domain=doc.get("domain"),
            created_at=doc.get("created_at", ""),
            updated_at=doc.get("updated_at", "")
        )


# Global instance
vector_store_service = VectorStoreService()
