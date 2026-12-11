"use client";

import { Fragment, ReactNode, useRef, useState, useEffect } from "react";
import { cn } from "@/lib/utils";
import { ChevronDown, Check } from "lucide-react";

interface DropdownMenuProps {
  trigger: ReactNode;
  content: ReactNode;
  align?: "start" | "end" | "center";
}

export function DropdownMenu({ trigger, content, align = "end" }: DropdownMenuProps) {
  const [open, setOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        if (triggerRef.current && !triggerRef.current.contains(event.target as Node)) {
          setOpen(false);
        }
      }
    }

    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  return (
    <Fragment>
      <div ref={dropdownRef} className="relative inline-block">
        <button
          ref={triggerRef}
          onClick={() => setOpen(!open)}
          className="inline-flex items-center gap-1"
          aria-expanded={open}
          aria-haspopup="true"
        >
          {trigger}
        </button>

        {open && (
          <div
            className={cn(
              "fixed z-50 min-w-[8rem] origin-top-right rounded-md border border-gray-200 bg-white py-1 shadow-lg dark:border-gray-700 dark:bg-gray-800",
              align === "end" && "right-0",
              align === "start" && "left-0",
              align === "center" && "left-1/2 -translate-x-1/2"
            )}
            role="menu"
            aria-orientation="vertical"
          >
            {content}
          </div>
        )}
      </div>
    </Fragment>
  );
}

export function DropdownMenuItem({
  children,
  onClick,
  className,
  checked,
  ...props
}: {
  children: ReactNode;
  onClick?: () => void;
  className?: string;
  checked?: boolean;
} & React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      onClick={() => {
        onClick?.();
      }}
      className={cn(
        "relative flex w-full cursor-pointer select-none items-center rounded-sm px-2 py-1.5 text-sm outline-none transition-colors focus:bg-gray-100 focus:text-gray-900 data-[disabled]:pointer-events-none data-[disabled]:opacity-50 dark:focus:bg-gray-700 dark:focus:text-gray-100",
        className
      )}
      role="menuitem"
      {...props}
    >
      {checked && <Check className="mr-2 h-4 w-4 text-primary-600" />}
      {children}
    </button>
  );
}

export function DropdownMenuLabel({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={cn("px-2 py-1.5 text-sm font-semibold text-gray-900 dark:text-gray-100", className)}>
      {children}
    </div>
  );
}

export function DropdownMenuSeparator({ className }: { className?: string }) {
  return <div className={cn("-mx-1 my-1 h-px bg-gray-100 dark:bg-gray-700", className)} />;
}