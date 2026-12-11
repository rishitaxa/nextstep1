"use client";

import { forwardRef, ImgHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

export interface AvatarProps extends ImgHTMLAttributes<HTMLImageElement> {
  alt?: string;
  fallback?: string;
  size?: "sm" | "md" | "lg" | "xl";
}

const sizeClasses = {
  sm: "h-8 w-8 text-xs",
  md: "h-10 w-10 text-sm",
  lg: "h-12 w-12 text-base",
  xl: "h-16 w-16 text-lg",
};

export const Avatar = forwardRef<HTMLImageElement, AvatarProps>(
  ({ className, alt = "", fallback, size = "md", src, onError, ...props }, ref) => {
    const [imageError, setImageError] = useState(false);

    const handleError = (e: React.SyntheticEvent<HTMLImageElement>) => {
      setImageError(true);
      onError?.(e);
    };

    const initials = fallback
      ? fallback
          .split(" ")
          .map((n) => n[0])
          .join("")
          .toUpperCase()
          .slice(0, 2)
      : "?";

    if (imageError || !src) {
      return (
        <div
          ref={ref}
          className={cn(
            "inline-flex items-center justify-center rounded-full bg-primary-100 text-primary-700 font-medium dark:bg-primary-900/30 dark:text-primary-300",
            sizeClasses[size],
            className
          )}
          aria-label={alt || fallback || "Avatar"}
        >
          {initials}
        </div>
      );
    }

    return (
      <img
        ref={ref}
        src={src}
        alt={alt}
        onError={handleError}
        className={cn("inline-block rounded-full object-cover", sizeClasses[size], className)}
        {...props}
      />
    );
  }
);

Avatar.displayName = "Avatar";

import { useState } from "react";

export { Avatar };