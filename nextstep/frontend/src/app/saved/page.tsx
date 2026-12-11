"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { FeedbackResponse } from "@/types/api";
import { JobCard } from "@/components/job-card";
import { useAuth } from "@/lib/auth";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import toast from "react-hot-toast";
import { Bookmark, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { formatRelativeTime, cn } from "@/lib/utils";

export default function SavedPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();

  const { data: savedJobs, isLoading, error } = useQuery({
    queryKey: ["saved-jobs"],
    queryFn: () => api.get<FeedbackResponse[]>("/jobs/saved").then((res) => res.data),
    enabled: !!user,
  });

  const feedbackMutation = useMutation({
    mutationFn: ({ jobId, action }: { jobId: string; action: "saved" | "hidden" | "applied" | "clicked" }) =>
      api.post(`/jobs/${jobId}/feedback`, { action }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["saved-jobs"] });
      queryClient.invalidateQueries({ queryKey: ["feed"] });
    },
  });

  const handleUnsave = (jobId: string) => feedbackMutation.mutate({ jobId, action: "hidden" });
  const handleApply = (jobId: string) => {
    feedbackMutation.mutate({ jobId, action: "applied" });
    const job = savedJobs?.find((f) => f.job?.id === jobId);
    if (job?.job?.apply_url) window.open(job.job.apply_url, "_blank", "noopener,noreferrer");
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900 px-4 py-8">
        <div className="max-w-7xl mx-auto space-y-4">
          <div className="flex items-center gap-2">
            <Bookmark className="h-6 w-6 text-primary-600" />
            <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">Saved Jobs</h1>
          </div>
          {[...Array(5)].map((_, i) => (
            <div key={i} className="space-y-3 p-4">
              <Skeleton className="h-6 w-3/4" />
              <Skeleton className="h-4 w-1/2" />
              <div className="flex gap-2">
                <Skeleton className="h-6 w-20" />
                <Skeleton className="h-6 w-24" />
                <Skeleton className="h-6 w-20" />
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-900">
        <div className="text-center">
          <p className="text-red-600 dark:text-red-400 mb-4">Failed to load saved jobs</p>
          <Button onClick={() => window.location.reload()}>Retry</Button>
        </div>
      </div>
    );
  }

  const jobs = savedJobs?.map((f) => f.job).filter(Boolean) as JobDetailResponse[] || [];

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900 px-4 py-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-2">
            <Bookmark className="h-6 w-6 text-primary-600" />
            <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">Saved Jobs</h1>
            <span className="bg-primary-100 text-primary-700 dark:bg-primary-900/30 dark:text-primary-300 px-3 py-1 rounded-full text-sm font-medium">
              {jobs.length}
            </span>
          </div>
        </div>

        {jobs.length === 0 ? (
          <div className="text-center py-16">
            <Bookmark className="mx-auto h-12 w-12 text-gray-300 dark:text-gray-600 mb-4" />
            <h2 className="text-xl font-semibold text-gray-900 dark:text-gray-100 mb-2">No saved jobs yet</h2>
            <p className="text-gray-500 dark:text-gray-400 mb-6">
              Save jobs from your feed to review them later.
            </p>
            <Button onClick={() => window.location.href = "/feed"}>
              Browse Jobs
            </Button>
          </div>
        ) : (
          <div className="space-y-4" role="feed" aria-label="Saved jobs">
            {jobs.map((job) => (
              <JobCard
                key={job.id}
                job={job}
                onSave={() => {}}
                onHide={handleUnsave}
                onApply={handleApply}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}