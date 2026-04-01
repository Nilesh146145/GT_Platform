"use client";

import { AlertCircle, CheckCircle2, Info } from "lucide-react";

type AuthNoticeTone = "error" | "success" | "info";

const TONE_STYLES: Record<AuthNoticeTone, string> = {
  error: "bg-red-50 border-red-200 text-red-700",
  success: "bg-teal-50 border-teal-200 text-teal-700",
  info: "bg-beige-50 border-beige-200 text-beige-700",
};

const TONE_ICONS = {
  error: AlertCircle,
  success: CheckCircle2,
  info: Info,
} satisfies Record<AuthNoticeTone, typeof AlertCircle>;

type AuthNoticeProps = {
  tone: AuthNoticeTone;
  message: string;
  className?: string;
};

export function AuthNotice({ tone, message, className = "" }: AuthNoticeProps) {
  const Icon = TONE_ICONS[tone];

  return (
    <div
      className={`flex items-start gap-2.5 rounded-xl border px-4 py-3 text-sm ${TONE_STYLES[tone]} ${className}`.trim()}
      role={tone === "error" ? "alert" : "status"}
    >
      <Icon className="mt-0.5 h-4 w-4 shrink-0" />
      <span className="leading-relaxed">{message}</span>
    </div>
  );
}
