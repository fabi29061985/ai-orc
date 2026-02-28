import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(dateStr: string): string {
  return new Date(dateStr).toLocaleString("de-DE", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function statusColor(status: string): string {
  const map: Record<string, string> = {
    active: "bg-green-100 text-green-800",
    running: "bg-blue-100 text-blue-800",
    pending: "bg-yellow-100 text-yellow-800",
    assigned: "bg-purple-100 text-purple-800",
    completed: "bg-green-100 text-green-800",
    failed: "bg-red-100 text-red-800",
    cancelled: "bg-gray-100 text-gray-800",
    paused: "bg-orange-100 text-orange-800",
    idle: "bg-gray-100 text-gray-800",
    busy: "bg-blue-100 text-blue-800",
    error: "bg-red-100 text-red-800",
    terminated: "bg-gray-300 text-gray-700",
  };
  return map[status] || "bg-gray-100 text-gray-800";
}

export function priorityLabel(priority: number): string {
  if (priority <= 2) return "Critical";
  if (priority <= 4) return "High";
  if (priority <= 6) return "Medium";
  if (priority <= 8) return "Low";
  return "Background";
}
