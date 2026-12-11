"use client";

import { HTMLAttributes, forwardRef } from "react";
import { cn } from "@/lib/utils";

export interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: "default" | "secondary" | "destructive" | "outline" | "success" | "warning";
}

const Badge = forwardRef<HTMLSpanElement, BadgeProps>(
  ({ className, variant = "default", ...props }, ref) => {
    const variants = {
      default: "bg-primary-100 text-primary-700 dark:bg-primary-900/30 dark:text-primary-300",
      secondary: "bg-gray-100 text-gray-700 dark:bg-gray-700 dark:text-gray-300",
      destructive: "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-300",
      outline: "text-gray-700 border border-gray-300 dark:text-gray-300 dark:border-gray-600",
      success: "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-300",
      warning: "bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-300",
    };

    return (
      <span
        ref={ref}
        className={cn(
          "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium transition-colors",
          variants[variant],
          className
        )}
        {...props}
      />
    );
  }
);

Badge.displayName = "Badge";

export { Badge };