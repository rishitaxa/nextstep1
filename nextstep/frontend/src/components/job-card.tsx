"use client";

import { Card, CardContent, CardFooter } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DropdownMenu, DropdownMenuItem, DropdownMenuSeparator } from "@/components/ui/dropdown-menu";
import { formatRelativeTime, getMatchColor, getRemoteTypeLabel, getEmploymentTypeLabel, cn } from "@/lib/utils";
import { ExternalLink, MapPin, Briefcase, Clock, Save, EyeOff, Share2 } from "lucide-react";
import { JobDetailResponse } from "@/types/api";

interface JobCardProps {
  job: JobDetailResponse;
  onSave?: (jobId: string) => void;
  onHide?: (jobId: string) => void;
  onApply?: (jobId: string) => void;
}

export function JobCard({ job, onSave, onHide, onApply }: JobCardProps) {
  const matchScore = job.match_score || 0;
  const isSaved = false; // Would come from feedback state
  const isHidden = false;

  return (
    <Card className="overflow-hidden transition-shadow hover:shadow-md">
      <CardContent className="p-4 sm:p-5">
        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
          <div className="flex-1 min-w-0">
            <div className="flex items-start gap-2">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-gray-100 truncate">
                {job.title}
              </h3>
              {job.match_score !== undefined && (
                <Badge className={cn("flex-shrink-0", getMatchColor(job.match_score))}>
                  {job.match_score}% Match
                </Badge>
              )}
            </div>
            <p className="mt-1 text-sm font-medium text-primary-600 dark:text-primary-400">{job.company}</p>

            <div className="mt-2 flex flex-wrap items-center gap-3 text-sm text-gray-500 dark:text-gray-400">
              {job.city && (
                <span className="flex items-center gap-1">
                  <MapPin className="h-3.5 w-3.5" />
                  {job.city}{job.country && `, ${job.country}`}
                </span>
              )}
              <span className="flex items-center gap-1">
                <Briefcase className="h-3.5 w-3.5" />
                {getEmploymentTypeLabel(job.employment_type)}
              </span>
              <span className="flex items-center gap-1">
                <Clock className="h-3.5 w-3.5" />
                {getRemoteTypeLabel(job.remote_type)}
              </span>
              {job.salary_min && job.salary_max && (
                <span className="font-medium text-gray-700 dark:text-gray-300">
                  ${(job.salary_min / 1000).toFixed(0)}k - ${(job.salary_max / 1000).toFixed(0)}k
                </span>
              )}
            </div>

            {job.reason && (
              <p className="mt-3 text-sm text-gray-600 dark:text-gray-300 line-clamp-2">{job.reason}</p>
            )}

            {job.missing_skills && job.missing_skills.length > 0 && (
              <div className="mt-3 flex flex-wrap gap-1.5">
                {job.missing_skills.slice(0, 5).map((skill) => (
                  <Badge key={skill} variant="outline" className="text-xs">
                    Missing: {skill}
                  </Badge>
                ))}
                {job.missing_skills.length > 5 && (
                  <Badge variant="outline" className="text-xs">
                    +{job.missing_skills.length - 5} more
                  </Badge>
                )}
              </div>
            )}
          </div>

          <DropdownMenu
            trigger={<Button variant="ghost" size="icon" className="h-8 w-8"><Share2 className="h-4 w-4" /></Button>}
            content={
              <>
                <DropdownMenuItem onClick={() => onApply?.(job.id)}>
                  <ExternalLink className="mr-2 h-4 w-4" />
                  Apply
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => onSave?.(job.id)}>
                  <Save className="mr-2 h-4 w-4" />
                  Save
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => onHide?.(job.id)} className="text-red-600">
                  <EyeOff className="mr-2 h-4 w-4" />
                  Hide
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuLabel>Share via</DropdownMenuLabel>
                <DropdownMenuItem>Copy Link</DropdownMenuItem>
              </>
            }
            align="end"
          />
        </div>
      </CardContent>

      <CardFooter className="px-4 pb-4 flex items-center justify-between border-t border-gray-100 dark:border-gray-800">
        <span className="text-xs text-gray-500 dark:text-gray-400">
          Posted {formatRelativeTime(job.posted_at || job.first_seen_at)}
        </span>
        <Button
          size="sm"
          onClick={() => onApply?.(job.id)}
          className="w-full sm:w-auto"
        >
          <ExternalLink className="mr-1.5 h-3.5 w-3.5" />
          Apply
        </Button>
      </CardFooter>
    </Card>
  );
}