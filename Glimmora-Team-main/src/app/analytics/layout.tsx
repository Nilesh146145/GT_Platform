"use client";

import { AuthGuard } from "@/components/auth/auth-guard";
import { AppShell } from "@/components/layout";
import { analyticsNav } from "@/lib/config/navigation";

export default function AnalyticsLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <AuthGuard allowedRoles={["analytics", "platform_admin"]}>
      <AppShell config={analyticsNav}>{children}</AppShell>
    </AuthGuard>
  );
}
