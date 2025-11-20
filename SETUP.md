# 🚀 Quick Setup Guide

## Prerequisites Checklist

- ✅ **Python 3.8+** with pip
- ✅ **Node.js 18+** with npm
- ✅ **MongoDB Atlas** account and URI
- ✅ **Mistral AI** API key
- ✅ **Groq** API key

## 1. Clone & Setup

```bash
git clone <your-repo-url>
cd UserStories_LangChain
```

## 2. Backend Setup

```bash
# Install Python dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys and MongoDB URI

# Initialize with sample data
python init_data.py
```

## 3. Frontend Setup

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Configure environment
cp .env.example .env.local
# Edit .env.local if needed (default API URL should work)
```

## 4. Start the System

### Option 1: Automatic (Recommended)

```bash
# Windows
./start.bat

# Linux/Mac
chmod +x start.sh
./start.sh
```

### Option 2: Manual

```bash
# Terminal 1 - Backend
python app.py

# Terminal 2 - Frontend
cd frontend
npm run dev
```

### Option 3: Using npm scripts (if you have concurrently)

```bash
npm run setup     # Install all dependencies + init data
npm run dev       # Start both frontend and backend
```

## 5. Access the Application

- 🌐 **Frontend**: http://localhost:3000
- 🔧 **Backend API**: http://localhost:8000
- 📚 **API Docs**: http://localhost:8000/docs

## Environment Variables

### Backend (.env)

```env
MONGODB_ATLAS_URI=mongodb+srv://user:pass@cluster.mongodb.net/
MISTRAL_API_KEY=your_mistral_key
GROQ_API_KEY=your_groq_key
```

### Frontend (.env.local)

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Troubleshooting

### Backend Issues

- **Import errors**: Run `pip install -r requirements.txt`
- **MongoDB connection**: Verify your Atlas URI and network access
- **API key errors**: Check your Mistral and Groq API keys

### Frontend Issues

- **Module not found**: Run `npm install` in frontend directory
- **API connection**: Ensure backend is running on port 8000
- **Build errors**: Clear `.next` folder and restart

### Common Solutions

```bash
# Reset everything
npm run clean
npm run setup

# Check health
curl http://localhost:8000/health
```

## Development Workflow

1. **Make changes** to backend or frontend code
2. **Hot reload** automatically updates the application
3. **API changes** are reflected immediately
4. **Frontend changes** update in real-time

## Production Deployment

### Docker (Recommended)

```bash
# Build and run with Docker Compose
docker-compose up --build
```

### Manual Deployment

```bash
# Backend
pip install -r requirements.txt
python app.py

# Frontend
cd frontend
npm run build
npm start
```

## Next Steps

- 📊 **Explore Analytics**: View search statistics and visualizations
- 🔍 **Try Different Search Types**: Vector, keyword, and hybrid search
- 📝 **Add More Stories**: Use the API to add your own user stories
- 🎨 **Customize UI**: Modify the frontend components as needed

## Support

- 📖 **Documentation**: Check the README files for detailed information
- 🐛 **Issues**: Report bugs in the GitHub repository
- 💬 **Discussions**: Join our community discussions

Happy searching! 🎉
