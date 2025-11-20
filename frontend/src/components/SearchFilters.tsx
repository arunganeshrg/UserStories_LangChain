'use client';

import React, { useState, useEffect } from 'react';
import { Filter, X, ChevronDown } from 'lucide-react';
import { FilterOptions } from '../types';
import { searchAPI } from '../lib/api';

interface SearchFiltersProps {
  onFiltersChange: (filters: {
    priorityFilter?: string[];
    riskFilter?: string[];
    projectFilter?: string[];
    domainFilter?: string[];
  }) => void;
  isVisible: boolean;
  onToggle: () => void;
}

export default function SearchFilters({ onFiltersChange, isVisible, onToggle }: SearchFiltersProps) {
  const [filterOptions, setFilterOptions] = useState<FilterOptions>({
    priorities: [],
    risks: [],
    projects: [],
    domains: []
  });
  const [selectedFilters, setSelectedFilters] = useState({
    priorityFilter: [] as string[],
    riskFilter: [] as string[],
    projectFilter: [] as string[],
    domainFilter: [] as string[]
  });
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    loadFilterOptions();
  }, []);

  const loadFilterOptions = async () => {
    try {
      setIsLoading(true);
      const options = await searchAPI.getFilterOptions();
      setFilterOptions(options);
    } catch (error) {
      console.error('Failed to load filter options:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleFilterChange = (filterType: keyof typeof selectedFilters, value: string) => {
    const newFilters = { ...selectedFilters };
    
    if (newFilters[filterType].includes(value)) {
      newFilters[filterType] = newFilters[filterType].filter(v => v !== value);
    } else {
      newFilters[filterType] = [...newFilters[filterType], value];
    }
    
    setSelectedFilters(newFilters);
    onFiltersChange(newFilters);
  };

  const clearAllFilters = () => {
    const emptyFilters = {
      priorityFilter: [],
      riskFilter: [],
      projectFilter: [],
      domainFilter: []
    };
    setSelectedFilters(emptyFilters);
    onFiltersChange(emptyFilters);
  };

  const getActiveFilterCount = () => {
    return Object.values(selectedFilters).reduce((count, filter) => count + filter.length, 0);
  };

  const FilterSection = ({ 
    title, 
    options, 
    filterType, 
    selectedValues 
  }: { 
    title: string; 
    options: string[]; 
    filterType: keyof typeof selectedFilters; 
    selectedValues: string[] 
  }) => (
    <div className="mb-4">
      <h4 className="font-medium text-gray-700 mb-2">{title}</h4>
      <div className="space-y-2 max-h-32 overflow-y-auto">
        {options.map(option => (
          <label key={option} className="flex items-center space-x-2 cursor-pointer">
            <input
              type="checkbox"
              checked={selectedValues.includes(option)}
              onChange={() => handleFilterChange(filterType, option)}
              className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
            />
            <span className="text-sm text-gray-600">{option}</span>
          </label>
        ))}
      </div>
    </div>
  );

  return (
    <div className="relative">
      {/* Filter Toggle Button */}
      <button
        onClick={onToggle}
        className="flex items-center space-x-2 px-3 py-2 bg-white border border-gray-300 rounded-md hover:bg-gray-50 transition-colors"
      >
        <Filter className="h-4 w-4 text-gray-500" />
        <span className="text-sm font-medium text-gray-700">Filters</span>
        {getActiveFilterCount() > 0 && (
          <span className="bg-blue-500 text-white text-xs rounded-full px-2 py-0.5">
            {getActiveFilterCount()}
          </span>
        )}
        <ChevronDown className={`h-4 w-4 text-gray-500 transition-transform ${isVisible ? 'rotate-180' : ''}`} />
      </button>

      {/* Filter Panel */}
      {isVisible && (
        <div className="absolute top-full left-0 mt-2 w-80 bg-white border border-gray-200 rounded-lg shadow-lg z-50">
          <div className="p-4">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-gray-900">Filter Results</h3>
              <button
                onClick={onToggle}
                className="text-gray-400 hover:text-gray-600"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {isLoading ? (
              <div className="text-center py-4">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500 mx-auto"></div>
                <p className="text-sm text-gray-500 mt-2">Loading filter options...</p>
              </div>
            ) : (
              <div className="space-y-4">
                <FilterSection
                  title="Priority"
                  options={filterOptions.priorities}
                  filterType="priorityFilter"
                  selectedValues={selectedFilters.priorityFilter}
                />

                <FilterSection
                  title="Risk Level"
                  options={filterOptions.risks}
                  filterType="riskFilter"
                  selectedValues={selectedFilters.riskFilter}
                />

                <FilterSection
                  title="Project"
                  options={filterOptions.projects}
                  filterType="projectFilter"
                  selectedValues={selectedFilters.projectFilter}
                />

                <FilterSection
                  title="Domain"
                  options={filterOptions.domains}
                  filterType="domainFilter"
                  selectedValues={selectedFilters.domainFilter}
                />

                {getActiveFilterCount() > 0 && (
                  <div className="pt-4 border-t border-gray-200">
                    <button
                      onClick={clearAllFilters}
                      className="w-full px-4 py-2 text-sm font-medium text-red-600 bg-red-50 border border-red-200 rounded-md hover:bg-red-100 transition-colors"
                    >
                      Clear All Filters
                    </button>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
