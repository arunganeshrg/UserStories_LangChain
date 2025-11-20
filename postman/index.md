# Postman Collection for User Stories Search API

This folder contains the Postman collection and documentation for testing the User Stories Search API.

## 📁 Contents

- **`User_Stories_Search_API.postman_collection.json`** - The complete Postman collection with all API endpoints
- **`README.md`** - Comprehensive documentation for using the collection

## 🚀 Quick Start

1. Import `User_Stories_Search_API.postman_collection.json` into Postman
2. Set the `{{baseUrl}}` variable to your API endpoint (default: `http://localhost:8000`)
3. Start testing the API endpoints

## 📖 Documentation

See `README.md` for detailed information about:

- All available endpoints
- Request/response examples
- Search types explanation
- Troubleshooting guide
- Testing workflows

## 🔗 API Endpoints Summary

- **POST /api/search** - Unified search endpoint (vector/BM25/hybrid)
- **POST /api/search/compare** - Compare all search methods
- **GET /health** - System health check
- **GET /api/stats** - System statistics
- **POST /api/stories** - Add user story
- **GET /api/stories/{id}** - Get story by ID
- **GET /api/stories/similar/{id}** - Find similar stories
- **DELETE /api/stories/{id}** - Delete story

---

_Part of the User Stories Search System project_
