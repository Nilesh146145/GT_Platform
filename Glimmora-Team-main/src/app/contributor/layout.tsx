"use client";

import { AuthGuard } from "@/components/auth/auth-guard";
import { AppShell } from "@/components/layout";
import { contributorNav } from "@/lib/config/navigation";

export default function ContributorLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <AuthGuard allowedRoles={["contributor"]}>
      <AppShell config={contributorNav}>{children}</AppShell>
    </AuthGuard>
  );
}
