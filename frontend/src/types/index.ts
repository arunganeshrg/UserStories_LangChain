export interface UserStory {
    id?: string;  // Optional as it might not be in API response
    text: string;
    storyId: string;
    summary?: string;
    analysisSummary?: string;
    projectName?: string;
    priority?: 'Low' | 'Medium' | 'High' | 'Critical';
    risk?: 'Low' | 'Medium' | 'High';
    domain?: string;
    createdAt?: string;
    updatedAt?: string;
}

export interface SearchResult {
    story: UserStory;
    score: number;
    searchType: SearchType;
    metadata?: {
        vectorScore?: number;
        bm25Score?: number;
        hybridScore?: number;
        explanation?: string;
    };
}

export type SearchType = 'vector' | 'bm25' | 'hybrid';

export interface SearchRequest {
    query: string;
    searchType: SearchType;
    limit?: number;
    threshold?: number;
    priorityFilter?: string[];
    riskFilter?: string[];
    projectFilter?: string[];
    domainFilter?: string[];
}

export interface FilterOptions {
    priorities: string[];
    risks: string[];
    projects: string[];
    domains: string[];
}

export interface SearchResponse {
    results: SearchResult[];
    totalCount: number;
    queryTime: number;
    searchType: SearchType;
    analysis?: string; // Overall LLM analysis as string
}

export interface LLMAnalysis {
    summary: string;
    relatedConcepts: string[];
    suggestedStories: string[];
    riskAssessment?: string;
    priorityRecommendation?: string;
}

export interface SearchFilters {
    priority?: string[];
    risk?: string[];
    projectName?: string[];
    domain?: string[];
    dateRange?: {
        start: string;
        end: string;
    };
}

export interface ApiError {
    message: string;
    code?: string;
    details?: any;
}

export interface SearchStats {
    totalStories: number;
    averageScore: number;
    searchTime: number;
    resultsCount: number;
}
