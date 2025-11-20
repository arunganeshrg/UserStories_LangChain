'use client';

import React from 'react';
import { Clock, Star, AlertTriangle, Folder, TrendingUp } from 'lucide-react';
import { useSearch } from './Providers';
import { formatScore, formatDate, getPriorityColor, getRiskColor, highlightText, truncateText } from '../lib/utils';

export default function SearchResults() {
  const { state } = useSearch();

  if (state.isLoading) {
    return <SearchLoadingSkeleton />;
  }

  if (state.results.length === 0 && state.query) {
    return <EmptyResults query={state.query} />;
  }

  if (state.results.length === 0) {
    return null;
  }

  return (
    <div className="w-full max-w-4xl mx-auto space-y-6">
      {/* LLM Analysis */}
      {state.llmAnalysis && (
        <div className="card">
          <h3 className="text-lg font-semibold mb-3 flex items-center gap-2">
            <TrendingUp className="h-5 w-5 text-primary-600" />
            AI Analysis
          </h3>
          <div className="space-y-3">
            <div>
              <h4 className="font-medium text-sm text-gray-600 mb-1">Summary</h4>
              <p className="text-gray-700">{state.llmAnalysis.summary}</p>
            </div>
            {state.llmAnalysis.relatedConcepts.length > 0 && (
              <div>
                <h4 className="font-medium text-sm text-gray-600 mb-2">Related Concepts</h4>
                <div className="flex flex-wrap gap-2">
                  {state.llmAnalysis.relatedConcepts.map((concept, index) => (
                    <span
                      key={index}
                      className="badge-primary"
                    >
                      {concept}
                    </span>
                  ))}
                </div>
              </div>
            )}
            {state.llmAnalysis.suggestedStories.length > 0 && (
              <div>
                <h4 className="font-medium text-sm text-gray-600 mb-2">Suggested Stories</h4>
                <div className="space-y-1">
                  {state.llmAnalysis.suggestedStories.map((story, index) => (
                    <div key={index} className="text-sm text-blue-600">
                      {story}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Results */}
      <div className="space-y-4">
        {state.results.map((result, index) => (
          <SearchResultCard
            key={`${result.story.id}-${index}`}
            result={result}
            query={state.query}
            rank={index + 1}
          />
        ))}
      </div>
    </div>
  );
}

interface SearchResultCardProps {
  result: any;
  query: string;
  rank: number;
}

function SearchResultCard({ result, query, rank }: SearchResultCardProps) {
  const { story, score, searchType, metadata } = result;

  return (
    <div className="card hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-3">
          <div className="flex-shrink-0 w-8 h-8 bg-primary-100 text-primary-600 rounded-full flex items-center justify-center text-sm font-semibold">
            {rank}
          </div>
          <div>
            <h3 className="font-semibold text-lg text-gray-900">
              {story.storyId}
            </h3>
            <p className="text-sm text-gray-500 flex items-center gap-1">
              <Folder className="h-4 w-4" />
              {story.projectName}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <div className="text-right">
            <div className="text-sm font-semibold text-primary-600">
              {formatScore(score)}
            </div>
            <div className="text-xs text-gray-500 capitalize">
              {searchType} match
            </div>
          </div>
        </div>
      </div>

      <div className="mb-4">
        <div
          className="text-gray-700 leading-relaxed"
          dangerouslySetInnerHTML={{
            __html: highlightText(truncateText(story.text, 300), query)
          }}
        />
      </div>

      {story.summary && (
        <div className="mb-4 p-3 bg-blue-50 border-l-4 border-blue-400 rounded-r-lg">
          <div className="text-sm font-medium text-blue-800 mb-1">Summary</div>
          <div className="text-sm text-blue-700">{story.summary}</div>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-3 text-sm">
        <div className={`badge border ${getPriorityColor(story.priority)}`}>
          <Star className="h-3 w-3 mr-1" />
          {story.priority} Priority
        </div>
        <div className={`badge border ${getRiskColor(story.risk)}`}>
          <AlertTriangle className="h-3 w-3 mr-1" />
          {story.risk} Risk
        </div>
        {story.domain && (
          <div className="badge badge-secondary">
            {story.domain}
          </div>
        )}
        <div className="text-gray-500 flex items-center gap-1 ml-auto">
          <Clock className="h-3 w-3" />
          {formatDate(story.updatedAt)}
        </div>
      </div>

      {/* Detailed Scores */}
      {metadata && (searchType === 'hybrid') && (
        <div className="mt-4 pt-4 border-t border-gray-100">
          <div className="text-xs text-gray-600 mb-2">Detailed Scores</div>
          <div className="grid grid-cols-2 gap-3 text-xs">
            {metadata.vectorScore !== undefined && (
              <div className="flex justify-between">
                <span>Semantic:</span>
                <span className="font-medium">{formatScore(metadata.vectorScore)}</span>
              </div>
            )}
            {metadata.bm25Score !== undefined && (
              <div className="flex justify-between">
                <span>Keyword:</span>
                <span className="font-medium">{formatScore(metadata.bm25Score)}</span>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function SearchLoadingSkeleton() {
  return (
    <div className="w-full max-w-4xl mx-auto space-y-4">
      {[...Array(5)].map((_, i) => (
        <div key={i} className="card">
          <div className="flex items-start justify-between mb-3">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 bg-gray-200 rounded-full animate-pulse" />
              <div className="space-y-2">
                <div className="h-5 bg-gray-200 rounded animate-pulse w-24" />
                <div className="h-4 bg-gray-200 rounded animate-pulse w-32" />
              </div>
            </div>
            <div className="h-8 bg-gray-200 rounded animate-pulse w-16" />
          </div>
          <div className="space-y-2 mb-4">
            <div className="h-4 bg-gray-200 rounded animate-pulse w-full" />
            <div className="h-4 bg-gray-200 rounded animate-pulse w-4/5" />
            <div className="h-4 bg-gray-200 rounded animate-pulse w-3/5" />
          </div>
          <div className="flex gap-2">
            <div className="h-6 bg-gray-200 rounded-full animate-pulse w-20" />
            <div className="h-6 bg-gray-200 rounded-full animate-pulse w-16" />
            <div className="h-6 bg-gray-200 rounded-full animate-pulse w-24" />
          </div>
        </div>
      ))}
    </div>
  );
}

function EmptyResults({ query }: { query: string }) {
  return (
    <div className="w-full max-w-4xl mx-auto text-center py-12">
      <div className="text-gray-400 mb-4">
        <svg className="mx-auto h-16 w-16" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
        </svg>
      </div>
      <h3 className="text-lg font-semibold text-gray-900 mb-2">No results found</h3>
      <p className="text-gray-500 mb-4">
        We couldn't find any user stories matching "{query}". Try:
      </p>
      <ul className="text-sm text-gray-500 text-left inline-block">
        <li>• Checking your spelling</li>
        <li>• Using different keywords</li>
        <li>• Trying a different search type</li>
        <li>• Using more general terms</li>
      </ul>
    </div>
  );
}
