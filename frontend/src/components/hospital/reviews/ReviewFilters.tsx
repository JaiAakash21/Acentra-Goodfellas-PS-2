'use client';

import React from 'react';
import { Search, SlidersHorizontal } from 'lucide-react';
import { ReviewPriority, TaskCategory } from '@/types/hospital';

export type FilterCategory =
  | 'ALL'
  | 'CRITICAL'
  | 'HIGH_PRIORITY'
  | 'MEDICATION'
  | 'APPOINTMENT'
  | 'WARNING'
  | 'LOW_CONFIDENCE'
  | 'RESOLVED';

export type SortOption = 'priority' | 'confidence' | 'created' | 'patient';

interface ReviewFiltersProps {
  activeFilter: FilterCategory;
  onFilterChange: (filter: FilterCategory) => void;
  searchQuery: string;
  onSearchChange: (query: string) => void;
  sortBy: SortOption;
  onSortChange: (sort: SortOption) => void;
}

export const ReviewFilters: React.FC<ReviewFiltersProps> = ({
  activeFilter,
  onFilterChange,
  searchQuery,
  onSearchChange,
  sortBy,
  onSortChange,
}) => {
  const filters: { id: FilterCategory; label: string }[] = [
    { id: 'ALL', label: 'All' },
    { id: 'CRITICAL', label: 'Critical' },
    { id: 'HIGH_PRIORITY', label: 'High Priority' },
    { id: 'MEDICATION', label: 'Medication' },
    { id: 'APPOINTMENT', label: 'Appointment' },
    { id: 'WARNING', label: 'Warning' },
    { id: 'LOW_CONFIDENCE', label: 'Low Confidence' },
    { id: 'RESOLVED', label: 'Resolved' },
  ];

  return (
    <div className="bg-white rounded-2xl p-4 shadow-sm border border-slate-200 space-y-4 select-none">
      {/* Top Search & Sort Row */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-3">
        {/* Search Input */}
        <div className="relative w-full sm:w-80">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search by patient name / patient ID..."
            className="w-full pl-10 pr-4 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-cyan-500/40 focus:border-cyan-500"
          />
        </div>

        {/* Sort Select */}
        <div className="flex items-center gap-2 self-end sm:self-auto shrink-0">
          <SlidersHorizontal className="w-4 h-4 text-slate-400" />
          <span className="text-xs font-bold text-slate-500">Sort by:</span>
          <select
            value={sortBy}
            onChange={(e) => onSortChange(e.target.value as SortOption)}
            className="bg-slate-50 border border-slate-200 rounded-xl px-3 py-1.5 text-xs font-extrabold text-slate-800 focus:outline-none focus:ring-2 focus:ring-cyan-500/40"
          >
            <option value="priority">Priority</option>
            <option value="confidence">Confidence</option>
            <option value="created">Created Time</option>
            <option value="patient">Patient Name</option>
          </select>
        </div>
      </div>

      {/* Filter Pills */}
      <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar pt-1 border-t border-slate-100">
        {filters.map((f) => {
          const isActive = activeFilter === f.id;
          return (
            <button
              key={f.id}
              onClick={() => onFilterChange(f.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-extrabold transition-all whitespace-nowrap ${
                isActive
                  ? 'bg-slate-900 text-white shadow-xs'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200 hover:text-slate-900'
              }`}
            >
              {f.label}
            </button>
          );
        })}
      </div>
    </div>
  );
};
