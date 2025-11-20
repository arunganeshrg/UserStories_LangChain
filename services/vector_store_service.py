"""
Vector store service with MongoDB Atlas integration
"""
import asyncio
import time
import logging
import re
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
                        "summary": {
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
                        },
                        "analysis_summary": {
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
        limit: int = 10, 
        threshold: Optional[float] = None
    ) -> List[SearchResult]:
        """Perform vector similarity search using LangChain with proper metadata"""
        try:
            await self._ensure_initialized()
            
            start_time = time.time()
            
            # Perform vector search
            docs = self._vector_store.similarity_search_with_score(query, k=limit)
            
            results = []
            for i, (doc, score) in enumerate(docs):
                if threshold and score < threshold:
                    continue
                
                try:
                    # Use the metadata from LangChain document directly
                    metadata = doc.metadata
                    
                    # Convert datetime strings back to datetime objects if needed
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
                    
                    # Create UserStory from LangChain metadata
                    story = UserStory(
                        story_id=metadata.get('story_id', f'UNKNOWN_{i+1}'),
                        text=doc.page_content,
                        summary=metadata.get('summary', ''),
                        project_name=metadata.get('project_name', ''),
                        priority=metadata.get('priority', 'Medium'),
                        risk=metadata.get('risk', 'Medium'),
                        domain=metadata.get('domain', ''),
                        metadata={k: v for k, v in metadata.items() if k not in [
                            'story_id', 'summary', 'project_name', 'priority', 
                            'risk', 'domain', 'created_at', 'updated_at', 'analysis_summary'
                        ]},
                        created_at=created_at,
                        updated_at=updated_at
                    )
                    
                    # Add analysis_summary if available
                    if metadata.get('analysis_summary'):
                        story.analysis_summary = metadata['analysis_summary']
                    
                    logger.debug(f"Found story from LangChain metadata with ID: {story.story_id}")
                        
                except Exception as e:
                    logger.error(f"Error processing LangChain document metadata: {e}")
                    # Fallback to basic story creation
                    story = UserStory(
                        story_id=f"ERROR_{i+1}",
                        text=doc.page_content,
                        summary="Error processing metadata",
                        priority="Unknown",
                        risk="Unknown"
                    )
                
                result = SearchResult(
                    story=story,
                    score=float(score),
                    search_type="vector",
                    rank=i + 1
                )
                results.append(result)
            
            execution_time = time.time() - start_time
            logger.info(f"LangChain vector search completed in {execution_time:.3f}s, found {len(results)} results")
            
            return results
            
        except Exception as e:
            logger.error(f"LangChain vector search failed: {e}")
            return []

    async def bm25_search(
        self, 
        query: str, 
        limit: int = 10, 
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
        limit: int = 10, 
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
        limit: int = 10, 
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
        from datetime import datetime
        
        # Handle datetime fields safely
        created_at = doc.get("created_at", "")
        if not created_at or created_at == "":
            created_at = datetime.now().isoformat()
        
        updated_at = doc.get("updated_at", "")
        if not updated_at or updated_at == "":
            updated_at = datetime.now().isoformat()
        
        # Get story_id - handle both camelCase and snake_case formats
        story_id = doc.get("story_id") or doc.get("storyId", "")
        
        # Log if story_id is missing to help debug the issue
        if not story_id or story_id == "":
            logger.error(f"Document missing both story_id and storyId. Document keys: {list(doc.keys())}")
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

    async def health_check(self) -> Dict[str, Any]:
        """Check the health of the vector store service"""
        try:
            # Check if we can connect to MongoDB
            if not self._client:
                await self._ensure_initialized()
            
            # Test MongoDB connection
            self._client.admin.command('ping')
            
            # Check collection access
            count = self._collection.estimated_document_count()
            
            # Check if vector store is accessible
            vector_store_status = self._vector_store is not None
            
            # Check BM25 index status
            bm25_status = self._bm25_index is not None
            
            return {
                "status": "healthy",
                "mongodb_connected": True,
                "documents_count": count,
                "vector_store_initialized": vector_store_status,
                "bm25_index_initialized": bm25_status,
                "initialized": self._initialized
            }
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "mongodb_connected": False,
                "documents_count": 0,
                "vector_store_initialized": False,
                "bm25_index_initialized": False,
                "initialized": False
            }

    async def clear_collection(self) -> bool:
        """
        Clear all documents from the collection
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            await self._ensure_initialized()
            
            # Delete all documents from the collection
            result = self._collection.delete_many({})
            deleted_count = result.deleted_count
            
            logger.info(f"Cleared collection: deleted {deleted_count} documents")
            return True
            
        except Exception as e:
            logger.error(f"Failed to clear collection: {e}")
            return False

    async def get_collection_stats(self) -> Dict[str, Any]:
        """Get collection statistics"""
        try:
            await self._ensure_initialized()
            
            # Get document count
            total_docs = self._collection.estimated_document_count()
            
            # Get sample document to check structure
            sample_doc = self._collection.find_one()
            
            # Get collection size info
            stats = self._collection.database.command("collStats", self._collection.name)
            
            return {
                "total_documents": total_docs,
                "collection_size_bytes": stats.get("size", 0),
                "avg_document_size": stats.get("avgObjSize", 0),
                "has_sample_data": sample_doc is not None,
                "indexes": stats.get("nindexes", 0),
                "storage_size": stats.get("storageSize", 0)
            }
            
        except Exception as e:
            logger.error(f"Failed to get collection stats: {e}")
            return {
                "total_documents": 0,
                "collection_size_bytes": 0,
                "avg_document_size": 0,
                "has_sample_data": False,
                "indexes": 0,
                "storage_size": 0,
                "error": str(e)
            }

    async def add_story(self, story: UserStory) -> bool:
        """
        Add a single user story to the vector store using LangChain
        
        Args:
            story: UserStory object to add
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            await self._ensure_initialized()
            
            # Prepare metadata with all story fields
            metadata = {
                "story_id": story.story_id,
                "summary": story.summary,
                "project_name": story.project_name,
                "priority": story.priority,
                "risk": story.risk,
                "domain": story.domain,
                "created_at": story.created_at.isoformat() if story.created_at else None,
                "updated_at": story.updated_at.isoformat() if story.updated_at else None,
                "analysis_summary": getattr(story, 'analysis_summary', None)
            }
            
            # Add any custom metadata
            if story.metadata:
                metadata.update(story.metadata)
            
            # Create LangChain Document
            document = Document(
                page_content=story.text,
                metadata=metadata
            )
            
            # Add document to LangChain vector store
            # This will handle embedding generation and proper storage
            result = self._vector_store.add_documents([document])
            
            if result and len(result) > 0:
                logger.info(f"Successfully added story via LangChain: {story.story_id}")
                return True
            else:
                logger.error(f"Failed to insert story via LangChain: {story.story_id}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to add story {story.story_id}: {e}")
            return False

    async def add_stories_batch(self, stories: List[UserStory]) -> int:
        """
        Add multiple user stories in batch using LangChain
        
        Args:
            stories: List of UserStory objects to add
            
        Returns:
            int: Number of successfully added stories
        """
        try:
            await self._ensure_initialized()
            
            added_count = 0
            batch_size = 10  # Process in smaller batches for LangChain
            
            for i in range(0, len(stories), batch_size):
                batch = stories[i:i + batch_size]
                batch_documents = []
                
                for story in batch:
                    try:
                        # Prepare metadata with all story fields
                        # Handle date fields - they might be strings or datetime objects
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
                            "analysis_summary": getattr(story, 'analysis_summary', None)
                        }
                        
                        # Add any custom metadata
                        if story.metadata:
                            metadata.update(story.metadata)
                        
                        # Create LangChain Document
                        document = Document(
                            page_content=story.text,
                            metadata=metadata
                        )
                        batch_documents.append(document)
                        
                    except Exception as e:
                        logger.warning(f"Failed to prepare document for story {story.story_id}: {e}")
                        continue
                
                # Add batch to LangChain vector store
                if batch_documents:
                    try:
                        result_ids = self._vector_store.add_documents(batch_documents)
                        if result_ids and len(result_ids) > 0:
                            added_count += len(result_ids)
                            logger.info(f"Added batch of {len(result_ids)} stories via LangChain")
                        else:
                            logger.warning(f"Failed to add batch of {len(batch_documents)} stories")
                    except Exception as e:
                        logger.error(f"Failed to add batch via LangChain: {e}")
            
            logger.info(f"Successfully added {added_count} out of {len(stories)} stories")
            return added_count
            
        except Exception as e:
            logger.error(f"Batch add failed: {e}")
            return 0

    async def get_story_by_id(self, story_id: str) -> Optional[UserStory]:
        """Get a specific story by ID"""
        try:
            await self._ensure_initialized()
            
            doc = self._collection.find_one({"story_id": story_id})
            if doc:
                return self._doc_to_story(doc)
            return None
            
        except Exception as e:
            logger.error(f"Failed to get story {story_id}: {e}")
            return None

    async def delete_story(self, story_id: str) -> bool:
        """Delete a story by ID"""
        try:
            await self._ensure_initialized()
            
            result = self._collection.delete_one({"story_id": story_id})
            
            if result.deleted_count > 0:
                # Refresh text indexes
                await self._refresh_text_indexes()
                logger.info(f"Deleted story {story_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to delete story {story_id}: {e}")
            return False

    async def get_similar_stories(self, text: str, limit: int = 5, exclude_story_id: Optional[str] = None) -> List[SearchResult]:
        """Find stories similar to given text"""
        try:
            # Use vector search to find similar stories
            results = await self.vector_search(text, limit + 1)  # Get extra in case we need to exclude one
            
            # Filter out the excluded story if specified
            if exclude_story_id:
                results = [r for r in results if r.story.story_id != exclude_story_id]
            
            # Return only the requested number
            return results[:limit]
            
        except Exception as e:
            logger.error(f"Failed to get similar stories: {e}")
            return []

    async def debug_collection_structure(self) -> Dict[str, Any]:
        """Debug method to check collection structure and sample documents"""
        try:
            await self._ensure_initialized()
            
            # Get total count
            total_count = self._collection.estimated_document_count()
            
            # Get sample documents
            sample_docs = list(self._collection.find().limit(3))
            
            # Check for documents with missing story_id
            missing_story_id = self._collection.count_documents({"story_id": {"$in": ["", None]}})
            
            # Check for empty text fields
            missing_text = self._collection.count_documents({"text": {"$in": ["", None]}})
            
            return {
                "total_documents": total_count,
                "sample_documents": sample_docs,
                "missing_story_id_count": missing_story_id,
                "missing_text_count": missing_text,
                "sample_doc_keys": list(sample_docs[0].keys()) if sample_docs else []
            }
            
        except Exception as e:
            logger.error(f"Debug collection structure failed: {e}")
            return {"error": str(e)}

    async def fix_missing_story_ids(self) -> Dict[str, Any]:
        """Fix documents that have missing or empty story_ids"""
        try:
            await self._ensure_initialized()
            
            # Find documents with missing or empty story_id
            docs_to_fix = list(self._collection.find({
                "$or": [
                    {"story_id": {"$exists": False}},
                    {"story_id": ""},
                    {"story_id": None}
                ]
            }))
            
            fixed_count = 0
            for doc in docs_to_fix:
                new_story_id = f"STORY_{int(time.time() * 1000)}_{fixed_count}"
                
                # Update the document
                self._collection.update_one(
                    {"_id": doc["_id"]},
                    {"$set": {"story_id": new_story_id}}
                )
                fixed_count += 1
                
            logger.info(f"Fixed {fixed_count} documents with missing story_ids")
            return {
                "fixed_count": fixed_count,
                "total_checked": len(docs_to_fix)
            }
            
        except Exception as e:
            logger.error(f"Failed to fix missing story_ids: {e}")
            return {"error": str(e), "fixed_count": 0}

    async def fix_story_ids_to_hc_format(self) -> Dict[str, Any]:
        """Fix all story IDs to use HC-XXX format"""
        try:
            await self._ensure_initialized()
            
            # Get all documents
            all_docs = list(self._collection.find({}))
            logger.info(f"Found {len(all_docs)} documents to process")
            
            # Track changes
            updated_count = 0
            hc_counter = 1
            
            # Find the highest existing HC number to avoid conflicts
            existing_hc_numbers = []
            for doc in all_docs:
                story_id = doc.get("story_id", "")
                if story_id.startswith("HC-"):
                    try:
                        hc_num = int(story_id.replace("HC-", ""))
                        existing_hc_numbers.append(hc_num)
                    except ValueError:
                        pass
            
            # Start from the next available number
            if existing_hc_numbers:
                hc_counter = max(existing_hc_numbers) + 1
            
            # Update documents that don't have proper HC format
            for doc in all_docs:
                current_story_id = doc.get("story_id", "")
                
                # Skip if already in HC-XXX format
                if current_story_id.startswith("HC-") and current_story_id.replace("HC-", "").isdigit():
                    continue
                
                # Generate new HC-XXX ID
                new_story_id = f"HC-{hc_counter}"
                hc_counter += 1
                
                # Update the document
                result = self._collection.update_one(
                    {"_id": doc["_id"]},
                    {"$set": {"story_id": new_story_id}}
                )
                
                if result.modified_count > 0:
                    updated_count += 1
                    logger.info(f"Updated story ID: '{current_story_id}' -> '{new_story_id}'")
            
            # Refresh text indexes after updates
            await self._refresh_text_indexes()
            
            return {
                "updated_count": updated_count,
                "total_documents": len(all_docs),
                "next_hc_number": hc_counter,
                "message": f"Successfully updated {updated_count} story IDs to HC-XXX format"
            }
            
        except Exception as e:
            logger.error(f"Failed to fix story IDs to HC format: {e}")
            return {"error": str(e), "updated_count": 0}

    async def get_sample_documents(self) -> Dict[str, Any]:
        """Get sample documents from the database for debugging"""
        try:
            await self._ensure_initialized()
            
            # Get a few sample documents
            sample_docs = list(self._collection.find().limit(5))
            
            # Convert ObjectId to string for JSON serialization
            for doc in sample_docs:
                if '_id' in doc:
                    doc['_id'] = str(doc['_id'])
            
            # Get count of documents with HC-format story_ids
            hc_count = self._collection.count_documents({"story_id": {"$regex": "^HC-"}})
            
            # Get count of documents with missing story_ids
            missing_count = self._collection.count_documents({
                "$or": [
                    {"story_id": {"$exists": False}},
                    {"story_id": ""},
                    {"story_id": None}
                ]
            })
            
            return {
                "sample_documents": sample_docs,
                "hc_format_count": hc_count,
                "missing_story_id_count": missing_count,
                "total_documents": self._collection.estimated_document_count()
            }
            
        except Exception as e:
            logger.error(f"Get sample documents failed: {e}")
            return {"error": str(e)}

    async def debug_vector_search(self, query: str) -> Dict[str, Any]:
        """Debug vector search to see what's happening with document retrieval"""
        try:
            await self._ensure_initialized()
            
            # Perform vector search
            docs = self._vector_store.similarity_search_with_score(query, k=3)
            
            debug_results = []
            for i, (doc, score) in enumerate(docs):
                # Get the document metadata from LangChain
                langchain_metadata = doc.metadata
                langchain_content = doc.page_content
                
                # Try to find the same document in MongoDB
                mongo_doc = self._collection.find_one({"text": doc.page_content})
                
                debug_result = {
                    "rank": i + 1,
                    "score": score,
                    "langchain_metadata": langchain_metadata,
                    "langchain_content_preview": langchain_content[:200] + "..." if len(langchain_content) > 200 else langchain_content,
                    "mongodb_doc_found": mongo_doc is not None
                }
                
                if mongo_doc:
                    # Convert ObjectId to string
                    if '_id' in mongo_doc:
                        mongo_doc['_id'] = str(mongo_doc['_id'])
                    debug_result["mongodb_doc"] = mongo_doc
                    debug_result["mongodb_story_id"] = mongo_doc.get("story_id", "MISSING")
                else:
                    debug_result["mongodb_doc"] = None
                    debug_result["mongodb_story_id"] = "DOCUMENT_NOT_FOUND"
                
                debug_results.append(debug_result)
            
            return {
                "query": query,
                "results_count": len(docs),
                "debug_results": debug_results
            }
            
        except Exception as e:
            logger.error(f"Debug vector search failed: {e}")
            return {"error": str(e)}

    # ...existing code...


# Create the service instance
vector_store_service = VectorStoreService()
