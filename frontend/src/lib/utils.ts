import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(date: string | Date): string {
  return new Date(date).toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

export function formatRelativeTime(date: string | Date): string {
  const now = new Date();
  const then = new Date(date);
  const diffMs = now.getTime() - then.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMs / 3600000);
  const diffDays = Math.floor(diffMs / 86400000);

  if (diffMins < 1) return "just now";
  if (diffMins < 60) return `${diffMins}m ago`;
  if (diffHours < 24) return `${diffHours}h ago`;
  if (diffDays < 7) return `${diffDays}d ago`;
  return formatDate(date);
}

export function getMatchColor(score: number): string {
  if (score >= 80) return "text-green-600 bg-green-100 dark:text-green-400 dark:bg-green-900/30";
  if (score >= 60) return "text-yellow-600 bg-yellow-100 dark:text-yellow-400 dark:bg-yellow-900/30";
  return "text-gray-600 bg-gray-100 dark:text-gray-400 dark:bg-gray-900/30";
}

export function getRemoteTypeLabel(type: string): string {
  switch (type) {
    case "remote":
      return "Remote";
    case "hybrid":
      return "Hybrid";
    case "onsite":
      return "On-site";
    default:
      return type;
  }
}

export function getEmploymentTypeLabel(type: string): string {
  switch (type) {
    case "full_time":
      return "Full-time";
    case "internship":
      return "Internship";
    case "contract":
      return "Contract";
    case "part_time":
      return "Part-time";
    default:
      return type;
  }
}

export function getSeniorityLabel(type: string | null): string {
  if (!type) return "Not specified";
  const labels: Record<string, string> = {
    intern: "Intern",
    junior: "Junior",
    mid: "Mid-level",
    senior: "Senior",
    lead: "Lead",
    principal: "Principal",
    staff: "Staff",
  };
  return labels[type] || type;
}

export function debounce<T extends (...args: unknown[]) => unknown>(
  func: T,
  wait: number
): (...args: Parameters<T>) => void {
  let timeout: NodeJS.Timeout | null = null;
  return (...args: Parameters<T>) => {
    if (timeout) clearTimeout(timeout);
    timeout = setTimeout(() => func(...args), wait);
  };
}