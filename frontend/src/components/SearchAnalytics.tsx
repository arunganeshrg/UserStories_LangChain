'use client';

import React from 'react';
import { Bar, Doughnut } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';
import { BarChart3, PieChart, TrendingUp, Clock } from 'lucide-react';
import { useSearch } from './Providers';
import { formatTime } from '../lib/utils';

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  ArcElement,
  Title,
  Tooltip,
  Legend
);

export default function SearchAnalytics() {
  const { state } = useSearch();

  if (!state.results.length) {
    return null;
  }

  const scoreData = {
    labels: state.results.slice(0, 10).map((_, index) => `Result ${index + 1}`),
    datasets: [
      {
        label: 'Relevance Score',
        data: state.results.slice(0, 10).map(result => result.score * 100),
        backgroundColor: 'rgba(59, 130, 246, 0.6)',
        borderColor: 'rgba(59, 130, 246, 1)',
        borderWidth: 1,
      },
    ],
  };

  const priorityData = state.results.reduce((acc, result) => {
    const priority = result.story.priority;
    acc[priority] = (acc[priority] || 0) + 1;
    return acc;
  }, {} as Record<string, number>);

  const priorityChartData = {
    labels: Object.keys(priorityData),
    datasets: [
      {
        data: Object.values(priorityData),
        backgroundColor: [
          '#EF4444', // Critical - Red
          '#F59E0B', // High - Orange  
          '#FDE047', // Medium - Yellow
          '#10B981', // Low - Green
        ],
        borderWidth: 0,
      },
    ],
  };

  const riskData = state.results.reduce((acc, result) => {
    const risk = result.story.risk;
    acc[risk] = (acc[risk] || 0) + 1;
    return acc;
  }, {} as Record<string, number>);

  const riskChartData = {
    labels: Object.keys(riskData),
    datasets: [
      {
        data: Object.values(riskData),
        backgroundColor: [
          '#EF4444', // High - Red
          '#F59E0B', // Medium - Orange
          '#10B981', // Low - Green
        ],
        borderWidth: 0,
      },
    ],
  };

  const avgScore = state.results.length > 0 
    ? state.results.reduce((sum, result) => sum + result.score, 0) / state.results.length 
    : 0;

  return (
    <div className="w-full max-w-6xl mx-auto mt-8">
      <div className="card">
        <div className="mb-6">
          <h3 className="text-lg font-semibold flex items-center gap-2 mb-2">
            <BarChart3 className="h-5 w-5 text-primary-600" />
            Search Analytics
          </h3>
          <p className="text-sm text-gray-600">
            Insights and statistics from your search results
          </p>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <div className="bg-blue-50 p-4 rounded-lg">
            <div className="flex items-center gap-2 mb-1">
              <TrendingUp className="h-4 w-4 text-blue-600" />
              <span className="text-sm font-medium text-blue-800">Results Found</span>
            </div>
            <div className="text-2xl font-bold text-blue-900">{state.totalCount}</div>
          </div>
          
          <div className="bg-green-50 p-4 rounded-lg">
            <div className="flex items-center gap-2 mb-1">
              <BarChart3 className="h-4 w-4 text-green-600" />
              <span className="text-sm font-medium text-green-800">Avg. Score</span>
            </div>
            <div className="text-2xl font-bold text-green-900">
              {(avgScore * 100).toFixed(1)}%
            </div>
          </div>
          
          <div className="bg-purple-50 p-4 rounded-lg">
            <div className="flex items-center gap-2 mb-1">
              <Clock className="h-4 w-4 text-purple-600" />
              <span className="text-sm font-medium text-purple-800">Search Time</span>
            </div>
            <div className="text-2xl font-bold text-purple-900">
              {formatTime(state.queryTime)}
            </div>
          </div>
          
          <div className="bg-orange-50 p-4 rounded-lg">
            <div className="flex items-center gap-2 mb-1">
              <PieChart className="h-4 w-4 text-orange-600" />
              <span className="text-sm font-medium text-orange-800">Search Type</span>
            </div>
            <div className="text-lg font-bold text-orange-900 capitalize">
              {state.searchType}
            </div>
          </div>
        </div>

        {/* Charts Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Score Distribution */}
          <div className="lg:col-span-2">
            <h4 className="font-semibold mb-3">Top 10 Results - Relevance Scores</h4>
            <div className="h-64">
              <Bar
                data={scoreData}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: {
                    legend: {
                      display: false,
                    },
                  },
                  scales: {
                    y: {
                      beginAtZero: true,
                      max: 100,
                      ticks: {
                        callback: function(value) {
                          return value + '%';
                        },
                      },
                    },
                  },
                }}
              />
            </div>
          </div>

          {/* Priority Distribution */}
          <div>
            <h4 className="font-semibold mb-3">Priority Distribution</h4>
            <div className="h-64">
              <Doughnut
                data={priorityChartData}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: {
                    legend: {
                      position: 'bottom' as const,
                    },
                  },
                }}
              />
            </div>
          </div>
        </div>

        {/* Risk Distribution */}
        {Object.keys(riskData).length > 0 && (
          <div className="mt-6">
            <h4 className="font-semibold mb-3">Risk Distribution</h4>
            <div className="w-64 mx-auto h-48">
              <Doughnut
                data={riskChartData}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: {
                    legend: {
                      position: 'bottom' as const,
                    },
                  },
                }}
              />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
