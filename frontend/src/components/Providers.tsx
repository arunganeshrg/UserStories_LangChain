'use client';

import React, { createContext, useContext, useReducer, ReactNode } from 'react';
import { SearchResult, SearchType, SearchFilters, LLMAnalysis } from '../types';

// Simple Query Client placeholder for now
const queryClient = {
  // Placeholder - we'll implement proper query client later
};

// Search Context
interface SearchState {
  query: string;
  searchType: SearchType;
  results: SearchResult[];
  isLoading: boolean;
  error: string | null;
  filters: SearchFilters;
  llmAnalysis: LLMAnalysis | null;
  totalCount: number;
  queryTime: number;
}

type SearchAction =
  | { type: 'SET_QUERY'; payload: string }
  | { type: 'SET_SEARCH_TYPE'; payload: SearchType }
  | { type: 'SET_LOADING'; payload: boolean }
  | { type: 'SET_RESULTS'; payload: { results: SearchResult[]; totalCount: number; queryTime: number; llmAnalysis?: LLMAnalysis } }
  | { type: 'SET_ERROR'; payload: string | null }
  | { type: 'SET_FILTERS'; payload: SearchFilters }
  | { type: 'CLEAR_RESULTS' };

const initialState: SearchState = {
  query: '',
  searchType: 'hybrid',
  results: [],
  isLoading: false,
  error: null,
  filters: {},
  llmAnalysis: null,
  totalCount: 0,
  queryTime: 0,
};

function searchReducer(state: SearchState, action: SearchAction): SearchState {
  switch (action.type) {
    case 'SET_QUERY':
      return { ...state, query: action.payload };
    case 'SET_SEARCH_TYPE':
      return { ...state, searchType: action.payload };
    case 'SET_LOADING':
      return { ...state, isLoading: action.payload };
    case 'SET_RESULTS':
      return {
        ...state,
        results: action.payload.results,
        totalCount: action.payload.totalCount,
        queryTime: action.payload.queryTime,
        llmAnalysis: action.payload.llmAnalysis || null,
        isLoading: false,
        error: null,
      };
    case 'SET_ERROR':
      return { ...state, error: action.payload, isLoading: false };
    case 'SET_FILTERS':
      return { ...state, filters: action.payload };
    case 'CLEAR_RESULTS':
      return { ...state, results: [], totalCount: 0, queryTime: 0, llmAnalysis: null, error: null };
    default:
      return state;
  }
}

const SearchContext = createContext<{
  state: SearchState;
  dispatch: React.Dispatch<SearchAction>;
} | null>(null);

export function useSearch() {
  const context = useContext(SearchContext);
  if (!context) {
    throw new Error('useSearch must be used within a SearchProvider');
  }
  return context;
}

function SearchProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(searchReducer, initialState);

  return (
    <SearchContext.Provider value={{ state, dispatch }}>
      {children}
    </SearchContext.Provider>
  );
}

// Main Providers Component
export function Providers({ children }: { children: ReactNode }) {
  return (
    <SearchProvider>
      {children}
    </SearchProvider>
  );
}
