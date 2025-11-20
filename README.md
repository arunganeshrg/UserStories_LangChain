# User Stories Search System

A production-ready search system with proper LangChain implementation for semantic search, keyword search, and hybrid search capabilities on user stories.

## Features

### 🔍 Search Capabilities

- **Vector Search**: Semantic similarity using Mistral AI embeddings
- **BM25 Search**: Traditional keyword-based search using MongoDB Atlas
- **Hybrid Search**: Combines vector and BM25 search for optimal results
- **Real-time Search**: Fast search with caching and optimized indexing

### 🧠 AI-Powered Analysis

- **LLM Analysis**: User story linkage analysis using Groq's LLaMA model
- **Smart Summarization**: Automatic generation of story summaries
- **Metadata Extraction**: AI-powered extraction of priority, risk, and domain
- **Similar Stories**: Find related user stories automatically

### 🏗️ Core Architecture

- **EmbeddingsService**: Handles text embeddings via Mistral AI
- **VectorStoreService**: MongoDB Atlas integration with multiple search types
- **LLMService**: Story analysis and enhancement using Groq
- **SearchOrchestrator**: Coordinates the complete pipeline

### 🎨 Modern UI

- **React/Next.js Frontend**: Modern, responsive interface built with Next.js 14
- **Real-time Search**: Debounced search with instant results
- **Interactive Analytics**: Charts and visualizations with Chart.js
- **Mobile-First**: Optimized for all device sizes

## Quick Start

### Prerequisites

- Python 3.8+
- MongoDB Atlas account
- Mistral AI API key
- Groq API key

### Installation

1. **Clone and setup**:

   ```bash
   cd "c:\Gen AI\UserStories_LangChain"
   pip install -r requirements.txt
   ```

2. **Configure environment**:
   Update `.env` file with your API keys:

   ```env
   MONGODB_ATLAS_URI=mongodb+srv://username:password@cluster.mongodb.net/
   MISTRAL_API_KEY=your_mistral_api_key_here
   GROQ_API_KEY=your_groq_api_key_here
   ```

3. **Initialize with sample data**:

   ```bash
   python init_data.py
   ```

4. **Start the application**:

   ```bash
   python app.py
   ```

5. **Open your browser**:
   Navigate to `http://localhost:8000`

### Frontend Setup (React/Next.js)

1. **Navigate to frontend directory**:

   ```bash
   cd frontend
   ```

2. **Install dependencies**:

   ```bash
   npm install
   ```

3. **Set up environment**:

   ```bash
   cp .env.example .env.local
   # Update NEXT_PUBLIC_API_URL if needed
   ```

4. **Start frontend development server**:

   ```bash
   npm run dev
   ```

5. **Open frontend**:
   Navigate to `http://localhost:3000`

## API Endpoints

### Search Operations

- `POST /api/search` - Search user stories
- `POST /api/search/compare` - Compare search methods
- `GET /api/stories/similar/{story_id}` - Find similar stories

### Story Management

- `POST /api/stories` - Add single story
- `POST /api/stories/batch` - Add multiple stories
- `GET /api/stories/{story_id}` - Get specific story
- `DELETE /api/stories/{story_id}` - Delete story
- `POST /api/stories/upload` - Upload CSV/JSON file

### Analysis

- `POST /api/analyze/linkage` - Analyze story linkage
- `GET /api/stats` - System statistics
- `GET /health` - Health check

## Example Usage

### Search Request

```json
{
  "query": "daycare nurse patient care activities",
  "search_type": "hybrid",
  "limit": 4,
  "threshold": 0.1
}
```

### Analysis Request

```json
{
  "new_story": "As a nurse, I want to...",
  "search_results": [...],
  "analysis_type": "linkage"
}
```

## 📮 API Testing

A comprehensive Postman collection is available for testing all API endpoints:

- **Location**: `postman/User_Stories_Search_API.postman_collection.json`
- **Documentation**: `postman/README.md`
- **Quick Start**: Import the collection into Postman and set `{{baseUrl}}` to `http://localhost:8000`

The collection includes:

- All three search types (vector, BM25, hybrid)
- Search comparison endpoints
- Story management operations
- Health checks and system statistics
- Sample requests and responses

See `postman/README.md` for detailed usage instructions.

## Configuration

### Environment Variables

- `MONGODB_ATLAS_URI`: MongoDB connection string
- `MISTRAL_API_KEY`: Mistral AI API key
- `GROQ_API_KEY`: Groq API key
- `VECTOR_INDEX_NAME`: Vector search index name
- `VECTOR_DIMENSIONS`: Embedding dimensions (1024)
- `SEARCH_RESULTS_LIMIT`: Default result limit (4)

### Search Configuration

- **Vector Search**: Uses cosine similarity with Mistral embeddings
- **BM25 Search**: Traditional keyword matching with TF-IDF
- **Hybrid Search**: Combines both with configurable weights (60% vector, 40% BM25)

## Architecture Components

### Services Layer

```
services/
├── embeddings_service.py    # Mistral AI embeddings
├── llm_service.py          # Groq LLaMA integration
├── vector_store_service.py # MongoDB Atlas operations
└── __init__.py
```

### Data Models

```python
class UserStory(BaseModel):
    story_id: str
    text: str
    summary: Optional[str]
    project_name: Optional[str]
    priority: Optional[str]
    risk: Optional[str]
    metadata: Dict[str, Any]
    embedding: Optional[List[float]]
```

### Search Orchestration

The `SearchOrchestrator` coordinates:

- Multi-type search execution
- Result combination and ranking
- LLM analysis integration
- Performance optimization

## MongoDB Atlas Setup

1. **Create Collection**:

   ```javascript
   use rag_userstories
   db.createCollection("stories")
   ```

2. **Create Vector Search Index**:
   ```json
   {
     "fields": [
       {
         "type": "vector",
         "path": "embedding",
         "numDimensions": 1024,
         "similarity": "cosine"
       }
     ]
   }
   ```

## Performance Optimization

- **Caching**: Vector embeddings and search results
- **Indexing**: Optimized MongoDB indexes for fast retrieval
- **Batch Processing**: Efficient batch operations for bulk data
- **Connection Pooling**: Reused database connections
- **Async Operations**: Non-blocking I/O for better throughput

## Sample Healthcare User Stories

The system includes 15 sample healthcare user stories covering:

- Daycare ward management
- EHR integration
- Compliance reporting
- Drug interaction checking
- Patient portal functionality
- Medical imaging systems
- Laboratory information systems

## Monitoring & Health Checks

- Real-time health monitoring
- Service availability checks
- Database connection status
- API response time tracking
- Error rate monitoring

## Security Features

- Input validation and sanitization
- API rate limiting
- Secure environment variable handling
- MongoDB security best practices
- CORS configuration

## Development

### Running Tests

```bash
python -m pytest tests/
```

### Code Formatting

```bash
black .
isort .
```

### Type Checking

```bash
mypy .
```

## Deployment

### Production Configuration

1. Set `DEBUG=False` in environment
2. Configure proper MongoDB Atlas security
3. Use production-grade WSGI server
4. Set up monitoring and logging
5. Configure SSL/TLS certificates

### Docker Deployment

```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For questions or support:

- Create an issue in the repository
- Check the API documentation at `/docs`
- Review the health check endpoint at `/health`

## Architecture

### Frontend (React/Next.js)

```
frontend/
├── src/app/                    # Next.js App Router
├── src/components/             # React components
├── src/lib/                    # API client & utilities
└── src/types/                  # TypeScript definitions
```

### Backend (Python/FastAPI)

```
├── services/                   # Core business logic
├── models.py                   # Data models
├── app.py                      # FastAPI application
└── search_orchestrator.py     # Search coordination
```
