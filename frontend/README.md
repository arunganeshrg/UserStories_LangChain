# User Stories Search Frontend

A modern React/Next.js frontend for the User Stories Search System with AI-powered search capabilities.

## Features

- 🎨 **Modern UI**: Clean, responsive design with Tailwind CSS
- 🔍 **Advanced Search**: Vector, keyword, and hybrid search interfaces
- 📊 **Analytics**: Real-time search analytics and visualization
- ⚡ **Performance**: Optimized with caching and debounced search
- 🎭 **Interactive**: Real-time results with smooth animations
- 📱 **Responsive**: Mobile-first design approach

## Tech Stack

- **Framework**: Next.js 14 with App Router
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **Icons**: Lucide React
- **Charts**: Chart.js with React-Chartjs-2
- **State Management**: React Context + useReducer
- **HTTP Client**: Axios with React Query
- **Animation**: Framer Motion

## Getting Started

### Prerequisites

- Node.js 18.x or later
- npm or yarn
- Backend API running on port 8000

### Installation

1. **Navigate to frontend directory**:
   ```bash
   cd frontend
   ```

2. **Install dependencies**:
   ```bash
   npm install
   ```

3. **Set up environment variables**:
   ```bash
   cp .env.example .env.local
   ```
   
   Update `.env.local`:
   ```env
   NEXT_PUBLIC_API_URL=http://localhost:8000
   ```

4. **Start development server**:
   ```bash
   npm run dev
   ```

5. **Open your browser**:
   Navigate to `http://localhost:3000`

## Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run start` - Start production server
- `npm run lint` - Run ESLint
- `npm run type-check` - Run TypeScript checks

## Project Structure

```
frontend/
├── src/
│   ├── app/                    # Next.js App Router
│   │   ├── globals.css         # Global styles
│   │   ├── layout.tsx          # Root layout
│   │   └── page.tsx            # Home page
│   ├── components/             # React components
│   │   ├── Providers.tsx       # Context providers
│   │   ├── SearchInterface.tsx # Search form
│   │   ├── SearchResults.tsx   # Results display
│   │   └── SearchAnalytics.tsx # Analytics charts
│   ├── lib/                    # Utilities
│   │   ├── api.ts              # API client
│   │   └── utils.ts            # Helper functions
│   └── types/                  # TypeScript types
│       └── index.ts            # Type definitions
├── public/                     # Static assets
├── package.json                # Dependencies
├── tailwind.config.js          # Tailwind configuration
├── tsconfig.json               # TypeScript configuration
└── next.config.js              # Next.js configuration
```

## Key Components

### SearchInterface
- Real-time search with debouncing
- Search type selection (vector, keyword, hybrid)
- Error handling and loading states
- Form validation

### SearchResults
- Formatted search results
- Score visualization
- Priority and risk badges
- LLM analysis display
- Loading skeletons

### SearchAnalytics
- Interactive charts and graphs
- Search statistics
- Performance metrics
- Priority/risk distributions

## API Integration

The frontend communicates with the FastAPI backend through:

- **Search Endpoint**: `POST /api/search`
- **Story Management**: `GET/POST/DELETE /api/stories`
- **Analytics**: `GET /api/stats`
- **Health Check**: `GET /health`

All requests are handled by the `api.ts` client with:
- Automatic request/response interceptors
- Error handling and transformation
- Request timeout configuration
- Base URL configuration

## Styling

### Tailwind CSS Classes

Custom utility classes:
- `.text-gradient` - Gradient text effect
- `.btn-*` - Button variants
- `.badge-*` - Badge variants
- `.card` - Card component
- `.animate-shimmer` - Loading animation

### Color Palette

- **Primary**: Blue shades for main actions
- **Secondary**: Gray shades for secondary elements
- **Success**: Green for positive states
- **Warning**: Yellow for attention
- **Error**: Red for errors

## State Management

Uses React Context with useReducer for:
- Search query and type
- Results and loading states
- Error handling
- Filters and preferences

```typescript
interface SearchState {
  query: string;
  searchType: SearchType;
  results: SearchResult[];
  isLoading: boolean;
  error: string | null;
  // ... more state
}
```

## Performance Optimizations

- **Debounced Search**: Reduces API calls
- **Result Caching**: React Query for data caching
- **Code Splitting**: Automatic with Next.js
- **Image Optimization**: Next.js built-in optimization
- **Bundle Analysis**: Webpack Bundle Analyzer

## Responsive Design

- Mobile-first approach
- Breakpoints: sm (640px), md (768px), lg (1024px), xl (1280px)
- Flexible grid layouts
- Touch-friendly interfaces

## Browser Support

- Chrome 90+
- Firefox 90+
- Safari 14+
- Edge 90+

## Development Guidelines

### Code Style
- Use TypeScript strict mode
- Follow ESLint and Prettier rules
- Use functional components with hooks
- Implement proper error boundaries

### Testing
- Unit tests with Jest and React Testing Library
- Integration tests for API interactions
- E2E tests with Playwright (future)

### Performance
- Use React.memo for expensive components
- Implement proper loading states
- Optimize re-renders with useCallback/useMemo
- Monitor Core Web Vitals

## Deployment

### Build for Production

```bash
npm run build
npm run start
```

### Docker Deployment

```dockerfile
FROM node:18-alpine

WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production

COPY . .
RUN npm run build

EXPOSE 3000
CMD ["npm", "start"]
```

### Environment Variables

Production environment variables:
- `NEXT_PUBLIC_API_URL` - Backend API URL
- `NODE_ENV=production` - Production mode

## Troubleshooting

### Common Issues

1. **API Connection Failed**
   - Check backend is running on port 8000
   - Verify CORS configuration
   - Check environment variables

2. **Build Errors**
   - Clear `.next` directory
   - Update dependencies
   - Check TypeScript errors

3. **Styling Issues**
   - Restart development server
   - Check Tailwind configuration
   - Verify CSS import order

## Contributing

1. Follow the existing code style
2. Add TypeScript types for all new features
3. Include proper error handling
4. Test on multiple devices/browsers
5. Update documentation as needed

## License

This project is part of the User Stories Search System and follows the same license terms.
