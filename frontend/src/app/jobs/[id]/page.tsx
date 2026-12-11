"use client";

import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { JobDetailResponse } from "@/types/api";
import { JobCard } from "@/components/job-card";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/lib/auth";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import toast from "react-hot-toast";
import { ExternalLink, MapPin, Briefcase, Clock, Globe, Save, EyeOff, Share2, BarChart, AlertCircle } from "lucide-react";
import { formatRelativeTime, getRemoteTypeLabel, getEmploymentTypeLabel, getSeniorityLabel, getMatchColor, cn } from "@/lib/utils";
import { DropdownMenu, DropdownMenuItem, DropdownMenuSeparator } from "@/components/ui/dropdown-menu";

export default function JobDetailPage() {
  const params = useParams();
  const jobId = params.id as string;
  const { user } = useAuth();
  const queryClient = useQueryClient();

  const { data: job, isLoading, error } = useQuery({
    queryKey: ["job", jobId],
    queryFn: () => api.get<JobDetailResponse>(`/jobs/${jobId}`).then((res) => res.data),
    enabled: !!jobId,
  });

  const feedbackMutation = useMutation({
    mutationFn: (action: "saved" | "hidden" | "applied" | "clicked") =>
      api.post(`/jobs/${jobId}/feedback`, { action }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["job", jobId] });
      queryClient.invalidateQueries({ queryKey: ["feed"] });
    },
  });

  const handleApply = () => {
    feedbackMutation.mutate("applied");
    if (job?.apply_url) {
      window.open(job.apply_url, "_blank", "noopener,noreferrer");
    }
  };

  const handleSave = () => feedbackMutation.mutate("saved");
  const handleHide = () => feedbackMutation.mutate("hidden");

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900 px-4 py-8">
        <div className="max-w-3xl mx-auto space-y-4">
          <Skeleton className="h-8 w-3/4" />
          <Skeleton className="h-4 w-1/2" />
          <div className="flex gap-4">
            <Skeleton className="h-8 w-24" />
            <Skeleton className="h-8 w-20" />
            <Skeleton className="h-8 w-24" />
          </div>
          <Skeleton className="h-40 w-full" />
        </div>
      </div>
    );
  }

  if (error || !job) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-900">
        <div className="text-center">
          <AlertCircle className="mx-auto h-12 w-12 text-gray-300 dark:text-gray-600 mb-4" />
          <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100 mb-2">Job not found</h1>
          <p className="text-gray-500 dark:text-gray-400 mb-6">This job may have been removed or expired.</p>
          <Button onClick={() => window.history.back()}>Go back</Button>
        </div>
      </div>
    );
  }

  const matchScore = job.match_score || 0;

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900 px-4 py-8">
      <div className="max-w-3xl mx-auto space-y-6">
        {/* Header with back button */}
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" onClick={() => window.history.back()}>
            <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
            </svg>
          </Button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">{job.title}</h1>
            <p className="text-lg text-primary-600 dark:text-primary-400">{job.company}</p>
          </div>
        </div>

        {/* Main Job Card */}
        <Card>
          <CardContent className="p-6">
            {/* Match Score */}
            {job.match_score !== undefined && (
              <div className="mb-6 p-4 bg-primary-50 dark:bg-primary-900/20 rounded-lg border border-primary-200 dark:border-primary-800">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className={cn("w-16 h-16 rounded-full flex items-center justify-center text-2xl font-bold", getMatchColor(matchScore))}>
                      {matchScore}%
                    </div>
                    <div>
                      <p className="text-sm font-medium text-gray-700 dark:text-gray-300">Match Score</p>
                      <p className="text-xs text-gray-500 dark:text-gray-400">Based on your profile and preferences</p>
                    </div>
                  </div>
                  {job.reason && (
                    <div className="text-right max-w-xs">
                      <p className="text-sm text-gray-700 dark:text-gray-300">{job.reason}</p>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Meta Info */}
            <div className="flex flex-wrap items-center gap-4 mb-6 text-sm text-gray-600 dark:text-gray-400">
              {job.city && (
                <span className="flex items-center gap-1">
                  <MapPin className="h-4 w-4" />
                  {job.city}{job.country && `, ${job.country}`}
                </span>
              )}
              <span className="flex items-center gap-1">
                <Briefcase className="h-4 w-4" />
                {getEmploymentTypeLabel(job.employment_type)}
              </span>
              <span className="flex items-center gap-1">
                <Clock className="h-4 w-4" />
                {getRemoteTypeLabel(job.remote_type)}
              </span>
              {job.seniority && (
                <span className="flex items-center gap-1">
                  <BarChart className="h-4 w-4" />
                  {getSeniorityLabel(job.seniority)}
                </span>
              )}
              {job.salary_min && job.salary_max && (
                <span className="font-medium text-gray-900 dark:text-gray-100">
                  ${(job.salary_min / 1000).toFixed(0)}k - ${(job.salary_max / 1000).toFixed(0)}k / yr
                </span>
              )}
              <span className="flex items-center gap-1">
                <Globe className="h-4 w-4" />
                Posted {formatRelativeTime(job.posted_at || job.first_seen_at)}
              </span>
            </div>

            {/* Description */}
            <div className="prose prose-gray dark:prose-invert max-w-none mb-6">
              <h2 className="text-xl font-semibold mb-3">Job Description</h2>
              <div className="whitespace-pre-wrap text-gray-700 dark:text-gray-300">{job.description}</div>
            </div>

            {/* Skills */}
            {(job.required_skills.length > 0 || job.preferred_skills.length > 0) && (
              <div className="mb-6">
                {job.required_skills.length > 0 && (
                  <div className="mb-3">
                    <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Required Skills</h3>
                    <div className="flex flex-wrap gap-2">
                      {job.required_skills.map((skill) => (
                        <Badge key={skill} variant="default">{skill}</Badge>
                      ))}
                    </div>
                  </div>
                )}
                {job.preferred_skills.length > 0 && (
                  <div>
                    <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Preferred Skills</h3>
                    <div className="flex flex-wrap gap-2">
                      {job.preferred_skills.map((skill) => (
                        <Badge key={skill} variant="secondary">{skill}</Badge>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Missing Skills */}
            {job.missing_skills && job.missing_skills.length > 0 && (
              <div className="mb-6 p-4 bg-yellow-50 dark:bg-yellow-900/20 rounded-lg border border-yellow-200 dark:border-yellow-800">
                <h3 className="text-sm font-medium text-yellow-800 dark:text-yellow-200 mb-2 flex items-center gap-1">
                  <AlertCircle className="h-4 w-4" />
                  Skills to develop
                </h3>
                <div className="flex flex-wrap gap-2">
                  {job.missing_skills.map((skill) => (
                    <Badge key={skill} variant="outline" className="text-yellow-700 dark:text-yellow-300 border-yellow-300 dark:border-yellow-700">
                      {skill}
                    </Badge>
                  ))}
                </div>
              </div>
            )}

            {/* Score Breakdown */}
            {job.breakdown && Object.keys(job.breakdown).length > 0 && (
              <div className="mb-6">
                <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-3">Match Breakdown</h3>
                <div className="space-y-2">
                  {Object.entries(job.breakdown).map(([key, value]) => (
                    <div key={key} className="flex items-center gap-3">
                      <span className="w-36 text-sm text-gray-600 dark:text-gray-400 capitalize">
                        {key.replace(/_/g, " ")}
                      </span>
                      <div className="flex-1 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                        <div
                          className="h-full bg-primary-600 rounded-full transition-all duration-500"
                          style={{ width: `${Math.round(value * 100)}%` }}
                        />
                      </div>
                      <span className="w-10 text-sm text-gray-500 dark:text-gray-400 text-right">
                        {Math.round(value * 100)}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Actions */}
            <div className="flex flex-col sm:flex-row gap-3 pt-4 border-t border-gray-200 dark:border-gray-800">
              <DropdownMenu
                trigger={<Button variant="outline"><Share2 className="mr-2 h-4 w-4" /> Share</Button>}
                content={
                  <>
                    <DropdownMenuItem onClick={() => navigator.clipboard.writeText(window.location.href)}>Copy Link</DropdownMenuItem>
                    <DropdownMenuItem onClick={() => window.open(`https://twitter.com/intent/tweet?text=${encodeURIComponent(job.title)}&url=${encodeURIComponent(job.apply_url)}`)}>Share on Twitter</DropdownMenuItem>
                    <DropdownMenuItem onClick={() => window.open(`https://www.linkedin.com/sharing/share-offsite/?url=${encodeURIComponent(job.apply_url)}`)}>Share on LinkedIn</DropdownMenuItem>
                  </>
                }
                align="end"
              />
              <div className="flex-1 sm:flex sm:justify-end gap-3">
                <Button variant="outline" onClick={handleSave}>
                  <Save className="mr-2 h-4 w-4" />
                  Save
                </Button>
                <Button variant="outline" onClick={handleHide} className="text-red-600 hover:bg-red-50 dark:hover:bg-red-900/20">
                  <EyeOff className="mr-2 h-4 w-4" />
                  Hide
                </Button>
                <Button onClick={handleApply} className="w-full sm:w-auto">
                  <ExternalLink className="mr-2 h-4 w-4" />
                  Apply Now
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Company Info */}
        <Card>
          <CardHeader>
            <CardTitle>About {job.company}</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-gray-600 dark:text-gray-400">
              This job is posted directly from {job.company}'s career page. Click "Apply Now" to be redirected to their application portal.
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

import { Skeleton } from "@/components/ui/skeleton";