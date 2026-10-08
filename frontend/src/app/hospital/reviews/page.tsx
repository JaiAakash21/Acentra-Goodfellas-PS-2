'use client';

import React, { useState, useEffect, Suspense } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { HospitalHeader, HospitalTab } from '@/components/hospital/HospitalHeader';
import { ReviewQueueHeader } from '@/components/hospital/reviews/ReviewQueueHeader';
import { ReviewFilters, FilterCategory, SortOption } from '@/components/hospital/reviews/ReviewFilters';
import { ReviewCard } from '@/components/hospital/reviews/ReviewCard';
import { ReviewDetailView } from '@/components/hospital/reviews/ReviewDetailView';
import { hospitalService } from '@/services/hospitalService';
import { mockReviews } from '@/data/mockReviews';
import { ReviewItem, ModifiedTaskPayload } from '@/types/hospital';

function ReviewsContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const reviewIdParam = searchParams.get('id');

  const [reviews, setReviews] = useState<ReviewItem[]>(mockReviews);
  const [selectedReviewId, setSelectedReviewId] = useState<string | null>(reviewIdParam);

  // Filter & Search State
  const [activeFilter, setActiveFilter] = useState<FilterCategory>('ALL');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [sortBy, setSortBy] = useState<SortOption>('priority');

  useEffect(() => {
    loadReviews();
  }, []);

  useEffect(() => {
    if (reviewIdParam) {
      setSelectedReviewId(reviewIdParam);
    }
  }, [reviewIdParam]);

  const loadReviews = async () => {
    const fetched = await hospitalService.getReviews();
    if (fetched && fetched.length > 0) {
      setReviews(fetched);
    }
  };

  const handleHeaderTabChange = (tab: HospitalTab) => {
    if (tab === 'review-queue') {
      setSelectedReviewId(null);
    } else {
      router.push(`/hospital`);
    }
  };

  // Filtering & Searching Logic
  const filteredReviews = reviews.filter((r) => {
    // Search query match
    const matchesSearch =
      r.patientName.toLowerCase().includes(searchQuery.toLowerCase()) ||
      r.patientId.toLowerCase().includes(searchQuery.toLowerCase()) ||
      r.field.toLowerCase().includes(searchQuery.toLowerCase());

    if (!matchesSearch) return false;

    // Filter pill match
    switch (activeFilter) {
      case 'CRITICAL':
        return r.priority === 'CRITICAL';
      case 'HIGH_PRIORITY':
        return r.priority === 'HIGH' || r.priority === 'CRITICAL';
      case 'MEDICATION':
        return r.taskType === 'MEDICATION';
      case 'APPOINTMENT':
        return r.taskType === 'APPOINTMENT';
      case 'WARNING':
        return r.taskType === 'WARNING';
      case 'LOW_CONFIDENCE':
        return r.aiConfidence < 70;
      case 'RESOLVED':
        return r.status === 'APPROVED' || r.status === 'EDITED' || r.status === 'REJECTED';
      default:
        return true;
    }
  });

  // Sorting Logic
  const sortedReviews = [...filteredReviews].sort((a, b) => {
    if (sortBy === 'confidence') return a.aiConfidence - b.aiConfidence;
    if (sortBy === 'patient') return a.patientName.localeCompare(b.patientName);
    if (sortBy === 'created') return b.extractionTimestamp.localeCompare(a.extractionTimestamp);
    // Priority default order: CRITICAL > HIGH > MEDIUM > LOW
    const pWeight = { CRITICAL: 4, HIGH: 3, MEDIUM: 2, LOW: 1 };
    return pWeight[b.priority] - pWeight[a.priority];
  });

  // Metrics
  const needsReviewCount = reviews.filter((r) => r.status === 'NEEDS_REVIEW' || r.status === 'PENDING').length;
  const highPriorityCount = reviews.filter((r) => r.priority === 'HIGH').length;
  const criticalCount = reviews.filter((r) => r.priority === 'CRITICAL').length;
  const resolvedTodayCount = reviews.filter((r) => r.status === 'APPROVED' || r.status === 'EDITED').length;

  const currentDetailIndex = sortedReviews.findIndex((r) => r.id === selectedReviewId);
  const selectedReview = reviews.find((r) => r.id === selectedReviewId);

  // Reviewer Action Handlers
  const handleApprove = async (reviewerNotes?: string) => {
    if (!selectedReviewId) return;
    await hospitalService.approveReview(selectedReviewId, reviewerNotes);
    await loadReviews();
  };

  const handleEditAndApprove = async (modifiedPayload: ModifiedTaskPayload, reviewerNotes?: string) => {
    if (!selectedReviewId) return;
    await hospitalService.editAndApproveReview(selectedReviewId, modifiedPayload, reviewerNotes);
    await loadReviews();
  };

  const handleReject = async (rejectionReason: string, reviewerNotes?: string) => {
    if (!selectedReviewId) return;
    await hospitalService.rejectReview(selectedReviewId, rejectionReason, reviewerNotes);
    await loadReviews();
  };

  return (
    <div className="min-h-screen bg-[#f8fafc] text-slate-900 font-sans flex flex-col">
      {/* Header Shell */}
      <HospitalHeader
        activeTab="review-queue"
        onTabChange={handleHeaderTabChange}
        pendingReviewCount={needsReviewCount}
      />

      {/* Main Body */}
      <main className="max-w-7xl mx-auto px-4 sm:px-8 py-8 flex-1 w-full space-y-6">
        {selectedReview ? (
          /* Split-Screen Review Detail View */
          <ReviewDetailView
            review={selectedReview}
            totalReviews={sortedReviews.length}
            currentIndex={currentDetailIndex >= 0 ? currentDetailIndex : 0}
            onNavigatePrev={() => {
              if (currentDetailIndex > 0) {
                setSelectedReviewId(sortedReviews[currentDetailIndex - 1].id);
              }
            }}
            onNavigateNext={() => {
              if (currentDetailIndex < sortedReviews.length - 1) {
                setSelectedReviewId(sortedReviews[currentDetailIndex + 1].id);
              }
            }}
            onBackToQueue={() => setSelectedReviewId(null)}
            onApprove={handleApprove}
            onEditAndApprove={handleEditAndApprove}
            onReject={handleReject}
          />
        ) : (
          /* Review Queue List View */
          <>
            <ReviewQueueHeader
              needsReviewCount={needsReviewCount}
              highPriorityCount={highPriorityCount}
              criticalCount={criticalCount}
              resolvedTodayCount={resolvedTodayCount}
            />

            <ReviewFilters
              activeFilter={activeFilter}
              onFilterChange={setActiveFilter}
              searchQuery={searchQuery}
              onSearchChange={setSearchQuery}
              sortBy={sortBy}
              onSortChange={setSortBy}
            />

            {/* Review Cards Grid */}
            {sortedReviews.length === 0 ? (
              <div className="bg-white rounded-2xl p-12 text-center text-slate-400 border border-slate-200">
                No review items match your selected filter or search query.
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                {sortedReviews.map((r) => (
                  <ReviewCard
                    key={r.id}
                    review={r}
                    onOpenReview={(id) => setSelectedReviewId(id)}
                  />
                ))}
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}

export default function HospitalReviewsPage() {
  return (
    <Suspense fallback={<div className="p-8 text-center text-slate-400">Loading Review Queue...</div>}>
      <ReviewsContent />
    </Suspense>
  );
}
