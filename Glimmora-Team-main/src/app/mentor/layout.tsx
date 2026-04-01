"use client";

import { AuthGuard } from "@/components/auth/auth-guard";
import { AppShell } from "@/components/layout";
import { mentorNav } from "@/lib/config/navigation";

export default function MentorLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <AuthGuard allowedRoles={["mentor"]}>
      <AppShell config={mentorNav}>{children}</AppShell>
    </AuthGuard>
  );
}
