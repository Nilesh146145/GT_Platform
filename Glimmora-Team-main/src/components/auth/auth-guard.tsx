"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";

import { useAppAuthStore } from "@/lib/stores/app-auth-store";

type AppAuthRole = "contributor" | "enterprise" | "mentor" | "analytics" | "platform_admin";

function getRoleHome(role: AppAuthRole): string {
  switch (role) {
    case "contributor":
      return "/contributor/dashboard";
    case "enterprise":
      return "/enterprise/dashboard";
    case "mentor":
      return "/mentor/dashboard";
    case "analytics":
      return "/analytics";
    case "platform_admin":
      return "/";
  }
}

export function AuthGuard({
  allowedRoles,
  children,
}: {
  allowedRoles: AppAuthRole[];
  children: React.ReactNode;
}) {
  const router = useRouter();
  const pathname = usePathname();
  const user = useAppAuthStore((s) => s.user);
  const [hydrated, setHydrated] = useState(false);

  useEffect(() => {
    setHydrated(true);
  }, []);

  useEffect(() => {
    if (!hydrated) {
      return;
    }

    if (!user) {
      const callbackUrl = pathname || "/";
      router.replace(`/auth/login?callbackUrl=${encodeURIComponent(callbackUrl)}`);
      return;
    }

    if (!allowedRoles.includes(user.role as AppAuthRole)) {
      if (user.role) {
        router.replace(getRoleHome(user.role as AppAuthRole));
        return;
      }
      router.replace("/auth/login");
    }
  }, [allowedRoles, hydrated, pathname, router, user]);

  if (!hydrated || !user || !allowedRoles.includes(user.role as AppAuthRole)) {
    return null;
  }

  return <>{children}</>;
}
