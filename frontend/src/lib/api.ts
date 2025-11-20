import axios from 'axios';
import { SearchRequest, SearchResponse, UserStory, ApiError, FilterOptions } from '../types';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const apiClient = axios.create({
    baseURL: API_BASE_URL,
    timeout: 30000,
    headers: {
        'Content-Type': 'application/json',
    },
});

// Request interceptor
apiClient.interceptors.request.use(
    (config) => {
        // Add any auth tokens here if needed
        return config;
    },
    (error) => {
        return Promise.reject(error);
    }
);

// Response interceptor
apiClient.interceptors.response.use(
    (response) => {
        return response;
    },
    (error) => {
        const apiError: ApiError = {
            message: error.response?.data?.message || error.message || 'An unexpected error occurred',
            code: error.response?.status?.toString(),
            details: error.response?.data,
        };
        return Promise.reject(apiError);
    }
);

export const searchAPI = {
    search: async (request: SearchRequest): Promise<SearchResponse> => {
        const response = await apiClient.post('/api/search', request);
        return response.data;
    },

    getFilterOptions: async (): Promise<FilterOptions> => {
        const response = await apiClient.get('/api/search/filters');
        return response.data;
    },

    getStory: async (id: string): Promise<UserStory> => {
        const response = await apiClient.get(`/api/stories/${id}`);
        return response.data;
    },

    getAllStories: async (): Promise<UserStory[]> => {
        const response = await apiClient.get('/api/stories');
        return response.data;
    },

    getStats: async () => {
        const response = await apiClient.get('/api/stats');
        return response.data;
    },

    healthCheck: async () => {
        const response = await apiClient.get('/health');
        return response.data;
    },
};

export default apiClient;
