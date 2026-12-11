"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import { useInView } from "react-intersection-observer";
import { JobCard } from "@/components/job-card";
import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { useQuery, useInfiniteQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { JobDetailResponse, JobSearchParams, CursorPage } from "@/types/api";
import { Search, Filter, X, Loader2, Briefcase, MapPin, Clock, Globe } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { formatRelativeTime, getRemoteTypeLabel, getEmploymentTypeLabel, cn } from "@/lib/utils";

const EMPLOYMENT_TYPES = [
  { value: "full_time", label: "Full-time" },
  { value: "internship", label: "Internship" },
  { value: "contract", label: "Contract" },
  { value: "part_time", label: "Part-time" },
];

const REMOTE_TYPES = [
  { value: "remote", label: "Remote" },
  { value: "hybrid", label: "Hybrid" },
  { value: "onsite", label: "On-site" },
];

const SENIORITIES = [
  { value: "intern", label: "Intern" },
  { value: "junior", label: "Junior" },
  { value: "mid", label: "Mid-level" },
  { value: "senior", label: "Senior" },
  { value: "lead", label: "Lead" },
  { value: "principal", label: "Principal" },
  { value: "staff", label: "Staff" },
];

export default function FeedPage() {
  const { user, profile } = useAuth();
  const queryClient = useQueryClient();
  const [filters, setFilters] = useState<JobSearchParams>({
    q: "",
    location: "",
    remote_type: undefined,
    employment_type: undefined,
    seniority: undefined,
    skills: undefined,
    company: undefined,
    min_match_score: profile?.min_match_score,
    limit: 20,
  });
  const [showFilters, setShowFilters] = useState(false);
  const { ref: loadMoreRef, inView } = useInView();

  const fetchFeed = async ({ pageParam }: { pageParam?: string }) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== "") {
        if (Array.isArray(value)) {
          value.forEach((v) => params.append(key, v));
        } else {
          params.set(key, String(value));
        }
      }
    });
    if (pageParam) params.set("cursor", pageParam);

    const response = await api.get<CursorPage<JobDetailResponse>>(`/jobs?${params.toString()}`);
    return response.data;
  };

  const { data, fetchNextPage, hasNextPage, isFetchingNextPage, isLoading, error, refetch } = useInfiniteQuery({
    queryKey: ["feed", filters],
    queryFn: fetchFeed,
    getNextPageParam: (lastPage) => lastPage.next_cursor,
    initialPageParam: undefined,
    enabled: !!user,
  });

  const jobs = data?.pages.flatMap((page) => page.items) || [];

  const feedbackMutation = useMutation({
    mutationFn: ({ jobId, action }: { jobId: string; action: "saved" | "hidden" | "applied" | "clicked" }) =>
      api.post(`/jobs/${jobId}/feedback`, { action }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["feed"] });
    },
  });

  const handleSave = (jobId: string) => feedbackMutation.mutate({ jobId, action: "saved" });
  const handleHide = (jobId: string) => feedbackMutation.mutate({ jobId, action: "hidden" });
  const handleApply = (jobId: string) => {
    feedbackMutation.mutate({ jobId, action: "applied" });
    const job = jobs.find((j) => j.id === jobId);
    if (job?.apply_url) window.open(job.apply_url, "_blank", "noopener,noreferrer");
  };

  const clearFilters = () => {
    setFilters({
      q: "",
      location: "",
      remote_type: undefined,
      employment_type: undefined,
      seniority: undefined,
      skills: undefined,
      company: undefined,
      min_match_score: profile?.min_match_score,
      limit: 20,
    });
  };

  const hasActiveFilters = Object.entries(filters).some(([key, value]) => {
    if (key === "limit" || key === "min_match_score") return false;
    return value !== undefined && value !== null && value !== "";
  });

  useEffect(() => {
    if (inView && hasNextPage && !isFetchingNextPage) {
      fetchNextPage();
    }
  }, [inView, hasNextPage, isFetchingNextPage, fetchNextPage]);

  if (isLoading) {
    return (
      <div className="space-y-4 p-4">
        {[...Array(5)].map((_, i) => (
          <div key={i} className="space-y-3 p-4">
            <Skeleton className="h-6 w-3/4" />
            <Skeleton className="h-4 w-1/2" />
            <Skeleton className="h-4 w-1/3" />
            <Skeleton className="h-4 w-1/4" />
            <div className="flex gap-2">
              <Skeleton className="h-6 w-20" />
              <Skeleton className="h-6 w-24" />
              <Skeleton className="h-6 w-20" />
            </div>
          </div>
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-12">
        <p className="text-red-600 dark:text-red-400 mb-4">Failed to load jobs</p>
        <Button onClick={() => refetch()}>Retry</Button>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      <header className="sticky top-0 z-40 bg-white/80 dark:bg-gray-900/80 backdrop-blur-sm border-b border-gray-200 dark:border-gray-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 py-4">
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">Your Feed</h1>
              {profile && (
                <Badge variant="secondary" className="hidden sm:inline-flex">
                  Min Score: {profile.min_match_score}%
                </Badge>
              )}
            </div>

            <div className="flex flex-col sm:flex-row gap-3 w-full sm:w-auto">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
                <input
                  type="text"
                  placeholder="Search jobs..."
                  value={filters.q || ""}
                  onChange={(e) => setFilters((prev) => ({ ...prev, q: e.target.value }))}
                  className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg bg-white dark:border-gray-600 dark:bg-gray-800 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-primary-500"
                />
              </div>

              <Button
                variant={showFilters ? "default" : "outline"}
                onClick={() => setShowFilters(!showFilters)}
                className="whitespace-nowrap"
              >
                <Filter className="mr-2 h-4 w-4" />
                Filters
                {hasActiveFilters && (
                  <Badge variant="destructive" className="ml-2">
                    {Object.entries(filters).filter(([k, v]) => k !== "limit" && k !== "min_match_score" && v).length}
                  </Badge>
                )}
              </Button>
            </div>
          </div>

          {showFilters && (
            <div className="flex flex-col sm:flex-row gap-3 pb-4 border-t border-gray-200 dark:border-gray-800 pt-4">
              <Input
                placeholder="Location"
                value={filters.location || ""}
                onChange={(e) => setFilters((prev) => ({ ...prev, location: e.target.value }))}
                className="sm:w-64"
              />
              <Select
                options={[{ value: "", label: "Remote Type" }, ...REMOTE_TYPES.map((r) => ({ value: r.value, label: r.label }))]}
                value={filters.remote_type || ""}
                onChange={(e) => setFilters((prev) => ({ ...prev, remote_type: e.target.value || undefined }))}
                className="sm:w-48"
              />
              <Select
                options={[{ value: "", label: "Employment" }, ...EMPLOYMENT_TYPES.map((e) => ({ value: e.value, label: e.label }))]}
                value={filters.employment_type || ""}
                onChange={(e) => setFilters((prev) => ({ ...prev, employment_type: e.target.value || undefined }))}
                className="sm:w-48"
              />
              <Select
                options={[{ value: "", label: "Seniority" }, ...SENIORITIES.map((s) => ({ value: s.value, label: s.label }))]}
                value={filters.seniority || ""}
                onChange={(e) => setFilters((prev) => ({ ...prev, seniority: e.target.value || undefined }))}
                className="sm:w-48"
              />
              <Input
                placeholder="Company"
                value={filters.company || ""}
                onChange={(e) => setFilters((prev) => ({ ...prev, company: e.target.value }))}
                className="sm:w-48"
              />
              {hasActiveFilters && (
                <Button variant="ghost" size="sm" onClick={clearFilters}>
                  <X className="mr-1.5 h-3.5 w-3.5" />
                  Clear
                </Button>
              )}
            </div>
          )}
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {jobs.length === 0 ? (
          <div className="text-center py-16">
            <Briefcase className="mx-auto h-12 w-12 text-gray-300 dark:text-gray-600 mb-4" />
            <h2 className="text-xl font-semibold text-gray-900 dark:text-gray-100 mb-2">No jobs found</h2>
            <p className="text-gray-500 dark:text-gray-400 mb-6">
              Try adjusting your filters or check back later for new matches.
            </p>
            <Button onClick={clearFilters} variant="outline">
              Clear all filters
            </Button>
          </div>
        ) : (
          <>
            <div className="space-y-4" role="feed" aria-label="Job listings">
              {jobs.map((job) => (
                <JobCard
                  key={job.id}
                  job={job}
                  onSave={handleSave}
                  onHide={handleHide}
                  onApply={handleApply}
                />
              ))}
            </div>

            {hasNextPage && (
              <div ref={loadMoreRef} className="flex justify-center py-4">
                {isFetchingNextPage ? (
                  <Button disabled className="w-48">
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Loading...
                  </Button>
                ) : (
                  <Button variant="outline" onClick={() => fetchNextPage()}>
                    Load more
                  </Button>
                )}
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}