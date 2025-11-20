'use client';

import React, { useState } from 'react';
import { Search, Loader2, AlertCircle, Activity, Brain, Clock, Star, AlertTriangle } from 'lucide-react';
import { searchAPI } from '../lib/api';
import { SearchType, SearchResult } from '../types';

export default function SearchInterface() {
  const [query, setQuery] = useState('');
  const [searchType, setSearchType] = useState<SearchType>('hybrid');
  const [limit, setLimit] = useState(10);
  const [vectorWeight, setVectorWeight] = useState(0.7);
  const [results, setResults] = useState<SearchResult[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searchMetadata, setSearchMetadata] = useState<any>(null);
  const [analysis, setAnalysis] = useState<string | null>(null);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!query.trim()) {
      setResults([]);
      return;
    }

    setIsLoading(true);
    setError(null);
    setAnalysis(null);

    try {
      const searchData = {
        query: query.trim(),
        searchType,
        limit,
        vectorWeight: searchType === 'hybrid' ? vectorWeight : undefined,
        bm25Weight: searchType === 'hybrid' ? (1 - vectorWeight) : undefined,
        includeAnalysis: true, // Enable analysis to show in UI
      };

      const response = await searchAPI.search(searchData);
      
      setResults(response.results);
      setAnalysis(response.analysis || null);
      setSearchMetadata({
        resultsCount: response.results.length,
        executionTime: response.queryTime || 0,
        searchType: searchType.toUpperCase(),
        timestamp: new Date().toLocaleTimeString(),
      });
    } catch (error: any) {
      setError(error.message);
      setResults([]);
      setAnalysis(null);
    } finally {
      setIsLoading(false);
    }
  };

  const getScoreColor = (score: number) => {
    if (score >= 0.8) return 'text-green-600';
    if (score >= 0.6) return 'text-yellow-600';
    return 'text-red-600';
  };

  const getPriorityBadge = (priority: string) => {
    if (!priority) return null;
    
    const badgeClass = {
      low: 'bg-green-100 text-green-800',
      medium: 'bg-yellow-100 text-yellow-800',
      high: 'bg-red-100 text-red-800',
      critical: 'bg-red-100 text-red-800',
    }[priority.toLowerCase()] || 'bg-gray-100 text-gray-800';

    return (
      <span className={`px-2 py-1 text-xs font-medium rounded-full ${badgeClass}`}>
        {priority}
      </span>
    );
  };

  const truncateText = (text: string, maxLength: number) => {
    if (!text || text.length <= maxLength) return text || '';
    return text.substring(0, maxLength) + '...';
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center">
              <h1 className="text-2xl font-bold text-gray-900">User Stories Search</h1>
              <span className="hidden md:block ml-6 text-sm text-gray-600">
                Vector • BM25 • Hybrid Search
              </span>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Search Section */}
        <div className="bg-gradient-to-r from-blue-600 to-indigo-700 rounded-lg p-8 mb-8">
          <div className="max-w-4xl mx-auto">
            <h2 className="text-3xl font-bold text-white mb-2">Search User Stories</h2>
            <p className="text-blue-100 mb-8">
              Find related user stories using semantic similarity, keyword matching, or hybrid search
            </p>
            
            {/* Search Form */}
            <div className="bg-white rounded-lg p-6 shadow-lg">
              <form onSubmit={handleSearch}>
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mb-4">
                  {/* Search Type */}
                  <div>
                    <label htmlFor="searchType" className="block text-sm font-medium text-gray-700 mb-2">
                      Search Type
                    </label>
                    <select
                      id="searchType"
                      value={searchType}
                      onChange={(e) => setSearchType(e.target.value as SearchType)}
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                    >
                      <option value="hybrid">Hybrid (Vector + BM25)</option>
                      <option value="vector">Vector (Semantic)</option>
                      <option value="bm25">BM25 (Keyword)</option>
                    </select>
                  </div>

                  {/* Results Limit */}
                  <div>
                    <label htmlFor="limit" className="block text-sm font-medium text-gray-700 mb-2">
                      Results
                    </label>
                    <select
                      id="limit"
                      value={limit}
                      onChange={(e) => setLimit(Number(e.target.value))}
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                    >
                      <option value="5">5 results</option>
                      <option value="10">10 results</option>
                      <option value="20">20 results</option>
                      <option value="50">50 results</option>
                    </select>
                  </div>

                  {/* Vector Weight (for hybrid search) */}
                  {searchType === 'hybrid' && (
                    <div>
                      <label htmlFor="vectorWeight" className="block text-sm font-medium text-gray-700 mb-2">
                        Vector Weight
                      </label>
                      <select
                        id="vectorWeight"
                        value={vectorWeight}
                        onChange={(e) => setVectorWeight(Number(e.target.value))}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                      >
                        <option value="0.3">30%</option>
                        <option value="0.5">50%</option>
                        <option value="0.7">70%</option>
                        <option value="0.9">90%</option>
                      </select>
                    </div>
                  )}
                </div>

                {/* Query Input */}
                <div className="mb-4">
                  <label htmlFor="query" className="block text-sm font-medium text-gray-700 mb-2">
                    Search Query
                  </label>
                  <textarea
                    id="query"
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    rows={3}
                    placeholder="Enter your user story or search query here..."
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500 resize-vertical"
                    required
                  />
                </div>

                {/* Filters - Temporarily Disabled */}
                {/* TODO: Re-enable filters
                <div className="mb-4">
                  <SearchFilters
                    onFiltersChange={handleFiltersChange}
                    isVisible={showFilters}
                    onToggle={() => setShowFilters(!showFilters)}
                  />
                </div>
                */}

                {/* Submit Button */}
                <div className="flex justify-end">
                  <button
                    type="submit"
                    disabled={isLoading || !query.trim()}
                    className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white px-6 py-3 rounded-lg flex items-center gap-2 transition-colors"
                  >
                    {isLoading ? (
                      <>
                        <Loader2 className="w-4 h-4 animate-spin" />
                        Searching...
                      </>
                    ) : (
                      <>
                        <Search className="w-4 h-4" />
                        Search
                      </>
                    )}
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>

        {/* Loading State */}
        {isLoading && (
          <div className="text-center py-8">
            <Loader2 className="w-8 h-8 mx-auto mb-4 animate-spin text-blue-600" />
            <p className="text-gray-600">Searching...</p>
          </div>
        )}

        {/* Error State */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-6 mb-8">
            <div className="flex">
              <AlertCircle className="w-5 h-5 text-red-400 flex-shrink-0" />
              <div className="ml-3">
                <h3 className="text-sm font-medium text-red-800">Search Error</h3>
                <div className="mt-2 text-sm text-red-700">{error}</div>
              </div>
            </div>
          </div>
        )}

        {/* Results Section */}
        {results.length > 0 && (
          <div>
            {/* Search Metadata */}
            {searchMetadata && (
              <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4 mb-6">
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4 text-center">
                  <div className="metric-card">
                    <div className="text-2xl font-bold text-blue-600">{searchMetadata.resultsCount}</div>
                    <div className="text-sm text-gray-600">Results</div>
                  </div>
                  <div className="metric-card">
                    <div className="text-2xl font-bold text-green-600">{searchMetadata.executionTime}ms</div>
                    <div className="text-sm text-gray-600">Execution Time</div>
                  </div>
                  <div className="metric-card">
                    <div className="text-2xl font-bold text-purple-600">{searchMetadata.searchType}</div>
                    <div className="text-sm text-gray-600">Search Type</div>
                  </div>
                  <div className="metric-card">
                    <div className="text-2xl font-bold text-orange-600">{searchMetadata.timestamp}</div>
                    <div className="text-sm text-gray-600">Timestamp</div>
                  </div>
                </div>
              </div>
            )}

            {/* Search Results */}
            <div className="space-y-4">
              {results.map((result, index) => {
                const storyId = (result.story as any).story_id || result.story.storyId || `USR-${(index + 1).toString().padStart(3, '0')}`;
                const scoreColor = getScoreColor(result.score);
                
                return (
                  <div key={storyId} className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
                    <div className="flex justify-between items-start mb-3">
                      <div className="flex-1">
                        <h3 className="font-semibold text-gray-900 mb-1">
                          {storyId}
                        </h3>
                        <p className="text-sm text-gray-600 mb-2">
                          {(result.story as any).project_name || result.story.projectName || 'Unknown Project'}
                        </p>
                      </div>
                      <div className="flex items-center space-x-2">
                        {result.story.priority && getPriorityBadge(result.story.priority)}
                        <span className="px-2 py-1 text-xs font-medium rounded-full bg-blue-100 text-blue-800">
                          Score: {(result.score || 0).toFixed(3)}
                        </span>
                      </div>
                    </div>

                    {result.story.summary && (
                      <div className="mb-3">
                        <h4 className="text-sm font-medium text-gray-700 mb-1">Summary</h4>
                        <p className="text-sm text-gray-600">{truncateText(result.story.summary, 150)}</p>
                      </div>
                    )}

                    {result.story.analysisSummary && (
                      <div className="mb-3">
                        <h4 className="text-sm font-medium text-gray-700 mb-1">Analysis Summary</h4>
                        <p className="text-sm text-gray-600">{truncateText(result.story.analysisSummary, 150)}</p>
                      </div>
                    )}

                    <div className="mb-3">
                      <h4 className="text-sm font-medium text-gray-700 mb-1">Details</h4>
                      <p className="text-sm text-gray-600">{truncateText(result.story.text, 300)}</p>
                    </div>

                    <div className="mt-3 pt-3 border-t border-gray-200 flex justify-between items-center text-xs text-gray-500">
                      <span>Search Type: {result.searchType || searchType}</span>
                      <span>Result #{index + 1}</span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Analysis Section */}
        {analysis && results.length > 0 && (
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 mt-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Search Analysis</h2>
            <div className="prose max-w-none">
              <div className="bg-gray-50 rounded-lg p-4 border border-gray-200">
                <div className="whitespace-pre-wrap text-sm text-gray-800 leading-relaxed font-mono">
                  {analysis}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* No Results */}
        {query && !isLoading && results.length === 0 && !error && (
          <div className="text-center py-12">
            <Search className="w-12 h-12 mx-auto mb-4 text-gray-400" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No results found</h3>
            <p className="text-gray-600">Try adjusting your search query or using a different search type.</p>
          </div>
        )}
      </main>
    </div>
  );
}
