# User Stories Search API - Postman Collection

This Postman collection contains all the main API endpoints for the User Stories Search System. The collection includes examples for all three search types (vector, BM25, and hybrid) as well as utility endpoints for managing user stories.

## 📋 Collection Overview

The collection includes the following requests:

### 🔍 Search Endpoints

- **Vector Search** - Semantic similarity search using embeddings
- **BM25 Search** - Keyword-based search using BM25 algorithm
- **Hybrid Search** - Combined vector and BM25 search
- **Compare Search Methods** - Side-by-side comparison of all search types

### 🏥 System Health

- **Health Check** - Check system status and component health
- **Get System Statistics** - Database and service statistics

### 📝 Story Management

- **Add Single User Story** - Add a new user story to the database
- **Get Story by ID** - Retrieve a specific user story
- **Get Similar Stories** - Find stories similar to a given story
- **Delete Story by ID** - Remove a user story from the database

## 🚀 Getting Started

### 1. Import the Collection

1. Open Postman
2. Click **Import** button
3. Select the `User_Stories_Search_API.postman_collection.json` file
4. Click **Import**

### 2. Set Base URL

The collection uses a variable `{{baseUrl}}` that defaults to `http://localhost:8000`.

To change it:

1. Go to the collection settings (click on the collection name)
2. Go to **Variables** tab
3. Update the `baseUrl` value if your API is running on a different host/port

### 3. Start the Backend Server

Make sure your FastAPI backend is running:

```bash
cd "c:\Gen AI\UserStories_LangChain"
python app.py
```

## 🔍 Search Types Explained

### Vector Search

- **Use case**: Finding conceptually similar user stories
- **How it works**: Uses semantic embeddings to find stories with similar meaning
- **Best for**: When you want to find stories that are conceptually related but might use different wording
- **Example query**: "user authentication and login functionality"

### BM25 Search

- **Use case**: Finding stories with specific keywords
- **How it works**: Uses BM25 algorithm for keyword matching and ranking
- **Best for**: When you know specific terms that should appear in the user stories
- **Example query**: "payment processing checkout"

### Hybrid Search

- **Use case**: Balanced approach combining semantic and keyword matching
- **How it works**: Combines vector similarity and BM25 scores
- **Best for**: Most general searches where you want both semantic and keyword relevance
- **Example query**: "user profile management settings"

## 📊 Request Parameters

### Search Request Body

```json
{
  "query": "your search query here",
  "search_type": "vector|bm25|hybrid",
  "limit": 10,
  "threshold": 0.7 // optional, for filtering results
}
```

### Parameter Details

- **query** (required): The text you want to search for
- **search_type** (required): One of "vector", "bm25", or "hybrid"
- **limit** (optional, default: 10): Maximum number of results to return (1-50)
- **threshold** (optional): Minimum score threshold for filtering results

## 📱 Example Workflows

### Basic Search Workflow

1. Start with **Health Check** to ensure the system is running
2. Run a **Hybrid Search** with your query to get balanced results
3. If needed, try **Vector Search** for semantic matches or **BM25** for keyword matches
4. Use **Compare Search Methods** to see how different approaches rank results

### Data Management Workflow

1. Check **System Statistics** to see current data status
2. **Add Single User Story** to insert new stories
3. **Get Story by ID** to verify the story was added
4. **Get Similar Stories** to find related stories
5. Use search endpoints to test how the new story affects search results

## 🔧 Troubleshooting

### Common Issues

**Connection Refused**

- Make sure the FastAPI backend is running on the correct port
- Check the `baseUrl` variable in the collection

**Empty Results**

- Verify the database has user stories loaded
- Try lowering the `threshold` parameter
- Use **Get System Statistics** to check database status

**Invalid Search Type**

- Ensure `search_type` is one of: "vector", "bm25", or "hybrid"
- Check for typos in the request body

**Timeout Errors**

- The first search might take longer as embeddings are generated
- Subsequent searches should be faster
- Check **Health Check** endpoint to verify all services are running

## 📈 Response Format

### Search Response

```json
{
  "query": "your search query",
  "search_type": "hybrid",
  "results": [
    {
      "story": {
        "story_id": "US001",
        "text": "As a user, I want to...",
        "summary": "Brief summary",
        "project_name": "ProjectName",
        "priority": "High",
        "risk": "Medium"
      },
      "score": 0.85,
      "search_type": "hybrid",
      "rank": 1
    }
  ],
  "total_results": 5,
  "execution_time": 0.234,
  "analysis": null
}
```

### Score Interpretation

- **Vector scores**: 0.0 to 1.0 (higher = more similar)
- **BM25 scores**: Variable range (higher = more relevant)
- **Hybrid scores**: 0.0 to 1.0 (weighted combination)

## 🎯 Testing Tips

1. **Start Simple**: Begin with basic queries like "login" or "payment"
2. **Compare Methods**: Use the compare endpoint to see how different search types perform
3. **Adjust Limits**: Try different limit values to see more or fewer results
4. **Use Thresholds**: Filter out low-relevance results with threshold parameters
5. **Test Edge Cases**: Try empty queries, very long queries, or special characters

## 📚 Additional Resources

- **API Documentation**: Visit `http://localhost:8000/docs` when the server is running
- **Health Status**: Use the `/health` endpoint to check system status
- **Database Stats**: Use the `/api/stats` endpoint to monitor database health

---

**Note**: This collection is designed for the User Stories Search System backend. Make sure you have MongoDB Atlas and the required AI services (MistralAI, Groq) configured as per the project setup instructions.
