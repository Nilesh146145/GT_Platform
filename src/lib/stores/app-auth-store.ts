"use client";

import { create } from "zustand";
import { persist } from "zustand/middleware";

type AppAuthRole = "contributor" | "enterprise" | "mentor" | "analytics" | "platform_admin" | "";

interface AppAuthUser {
  id: string;
  email: string;
  name: string;
  role: AppAuthRole;
}

interface AppSessionTokens {
  accessToken: string;
  refreshToken: string;
  sessionToken: string;
}

interface AppAuthState {
  user: AppAuthUser | null;
  tokens: AppSessionTokens | null;
  setUser: (user: AppAuthUser | null) => void;
  setTokens: (tokens: AppSessionTokens | null) => void;
  setSession: (payload: { user: AppAuthUser; tokens: AppSessionTokens }) => void;
  clearUser: () => void;
}

export const useAppAuthStore = create<AppAuthState>()(
  persist(
    (set) => ({
      user: null,
      tokens: null,
      setUser: (user) => set({ user }),
      setTokens: (tokens) => set({ tokens }),
      setSession: ({ user, tokens }) => set({ user, tokens }),
      clearUser: () => set({ user: null, tokens: null }),
    }),
    { name: "gt-app-auth" }
  )
);
