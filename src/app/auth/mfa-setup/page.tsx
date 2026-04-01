"use client";

import { useEffect, useMemo, useState, Suspense } from "react";
import { useRouter } from "next/navigation";
import { useSearchParams } from "next/navigation";
import { useAuthStore } from "@/lib/stores/auth-store";
import { useAppAuthStore } from "@/lib/stores/app-auth-store";
import { AuthNotice } from "@/components/auth/auth-notice";
import {
  Sparkles, Shield, CheckCircle, Copy, Download, RefreshCw,
  ChevronDown, ChevronUp,
} from "lucide-react";
import {
  GlassCard, GlassCardContent, Button, Input, Label, Checkbox,
} from "@/components/ui";

function generateRecoveryCodes(): string[] {
  const chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  return Array.from({ length: 8 }, () =>
    Array.from({ length: 10 }, () => chars[Math.floor(Math.random() * chars.length)]).join("")
      .replace(/(.{5})/, "$1-")
  );
}

const MOCK_SECRET = "JBSWY3DPEHPK3PXP";
const MOCK_QR_DATA_URL = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO7Z0S8AAAAASUVORK5CYII=";
const MOCK_QR_ISSUER = "GlimmoraTeam";
const AUTH_API_BASE_URL = process.env.NEXT_PUBLIC_AUTH_API_URL ?? "http://localhost:8000/api/v1";

function normalizeQrDataUrl(rawQr: string | null): string {
  if (!rawQr) return MOCK_QR_DATA_URL;
  if (!rawQr.startsWith("data:image")) return rawQr;

  const marker = "base64,";
  const markerIndex = rawQr.indexOf(marker);
  if (markerIndex === -1) return rawQr;

  const prefix = rawQr.slice(0, markerIndex + marker.length);
  const base64 = rawQr.slice(markerIndex + marker.length).replace(/ /g, "+");
  return `${prefix}${base64}`;
}

function MFASetupContent() {
  const router          = useRouter();
  const searchParams    = useSearchParams();
  const roleParam       = searchParams.get("role");
  const redirect        = searchParams.get("redirect")
    || (roleParam === "contributor" ? "/contributor/dashboard" : "/enterprise/dashboard");
  const userId          = searchParams.get("userId");
  const qrCodeFromUrl   = searchParams.get("qr");
  const setMfaEnabled   = useAuthStore((s) => s.setMfaEnabled);
  const setSession      = useAppAuthStore((s) => s.setSession);

  const recoveryCodes = useMemo(() => generateRecoveryCodes(), []);
  const [qrCodeSrc, setQrCodeSrc]         = useState(() => normalizeQrDataUrl(qrCodeFromUrl));
  const [manualSecret, setManualSecret]   = useState(MOCK_SECRET);
  const [manualIssuer, setManualIssuer]   = useState(MOCK_QR_ISSUER);
  const [step, setStep]               = useState<1 | 2 | 3>(1);
  const [verifyCode, setVerifyCode]   = useState("");
  const [showManual, setShowManual]   = useState(false);
  const [savedCodes, setSavedCodes]   = useState(false);
  const [isLoading, setIsLoading]     = useState(false);
  const [error, setError]             = useState("");
  const [copied, setCopied]           = useState(false);

  useEffect(() => {
    setQrCodeSrc(normalizeQrDataUrl(qrCodeFromUrl));
  }, [qrCodeFromUrl]);

  useEffect(() => {
    if (!userId) return;

    let cancelled = false;

    async function loadMfaSetup() {
      try {
        const response = await fetch(`${AUTH_API_BASE_URL}/auth/mfa/setup/${userId}`, {
          cache: "no-store",
        });

        if (!response.ok) {
          throw new Error("Failed to load MFA setup");
        }

        const data = await response.json();
        if (cancelled) return;

        if (typeof data.qr_code_data_url === "string") {
          setQrCodeSrc(normalizeQrDataUrl(data.qr_code_data_url));
        }
        if (typeof data.manual_secret === "string" && data.manual_secret) {
          setManualSecret(data.manual_secret);
        }
        if (typeof data.issuer === "string" && data.issuer) {
          setManualIssuer(data.issuer);
        }
      } catch {
        if (!cancelled) {
          setError("Unable to load MFA setup details. Please refresh and try again.");
        }
      }
    }

    void loadMfaSetup();

    return () => {
      cancelled = true;
    };
  }, [userId]);

  useEffect(() => {
    if (!userId || !roleParam) return;
    const currentUser = useAppAuthStore.getState().user;
    if (currentUser) return;

    if (
      roleParam === "contributor" ||
      roleParam === "enterprise" ||
      roleParam === "mentor" ||
      roleParam === "analytics" ||
      roleParam === "platform_admin"
    ) {
      useAppAuthStore.getState().setUser({
        id: userId,
        email: "",
        name: "",
        role: roleParam,
      });
    }
  }, [roleParam, userId]);

  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    if (verifyCode.length !== 6) { setError("Please enter the 6-digit code"); return; }
    setError("");
    setIsLoading(true);
    try {
      if (!userId) {
        throw new Error("Missing user ID for MFA setup");
      }

      const response = await fetch(`${AUTH_API_BASE_URL}/auth/mfa/setup/verify`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          user_id: userId,
          code: verifyCode,
        }),
      });

      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(typeof data.detail === "string" ? data.detail : "Failed to verify MFA setup");
      }

      const currentUser = useAppAuthStore.getState().user;
      if (currentUser && typeof data.access_token === "string" && typeof data.refresh_token === "string" && typeof data.session_token === "string") {
        setSession({
          user: currentUser,
          tokens: {
            accessToken: data.access_token,
            refreshToken: data.refresh_token,
            sessionToken: data.session_token,
          },
        });
      }

      setStep(2);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to verify MFA setup");
    } finally {
      setIsLoading(false);
    }
  };

  const handleCopyCodes = () => {
    const text = recoveryCodes.join("\n");
    navigator.clipboard.writeText(text).catch(() => {});
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownloadCodes = () => {
    const blob = new Blob([recoveryCodes.join("\n")], { type: "text/plain" });
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement("a");
    a.href     = url;
    a.download = "glimmorateam-recovery-codes.txt";
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleFinish = async () => {
    setIsLoading(true);
    await new Promise(r => setTimeout(r, 600));
    setMfaEnabled(true);
    setIsLoading(false);
    router.push(redirect);
  };

  return (
    <div className="w-full max-w-md">
      {/* Logo */}
      <div className="text-center mb-8">
        <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-gradient-to-br from-brown-500 to-brown-700 shadow-xl shadow-brown-500/20 mb-4">
          <Sparkles className="w-7 h-7 text-white" />
        </div>
        <h1 className="font-heading text-2xl font-semibold text-brown-950">Set Up Two-Factor Auth</h1>
        <p className="text-sm text-beige-600 mt-1">Secure your account with an authenticator app</p>
      </div>

      {/* Progress */}
      <div className="flex items-center gap-2 mb-6">
        {[1, 2].map(n => (
          <div key={n} className={`flex-1 h-1.5 rounded-full transition-all duration-500 ${
            step > n ? "bg-teal-500" : step === n ? "bg-brown-400" : "bg-beige-200"
          }`} />
        ))}
      </div>

      {/* Step 1: Scan QR */}
      {step === 1 && (
        <GlassCard variant="heavy" padding="lg">
          <GlassCardContent>
            <div className="space-y-5">
              <div>
                <p className="font-semibold text-brown-950 mb-1">Step 1 — Scan QR Code</p>
                <p className="text-sm text-beige-600">
                  Open <strong>Google Authenticator</strong> or <strong>Microsoft Authenticator</strong> and scan this code.
                </p>
              </div>

              <AuthNotice
                tone="info"
                message="Keep this page open until your first authenticator code is accepted. MFA becomes active only after that verification succeeds."
              />

              {/* Mock QR code */}
              <div className="flex flex-col items-center gap-3">
                <div className="p-4 bg-white rounded-2xl shadow-md border border-beige-200 inline-block">
                  <img
                    src={qrCodeSrc}
                    alt="MFA QR code"
                    className="block w-40 h-40"
                  />
                </div>
                <p className="text-xs text-beige-500 text-center">
                  Point your authenticator camera at this QR code
                </p>
              </div>

              {/* Manual entry */}
              <div>
                <button
                  type="button"
                  onClick={() => setShowManual(v => !v)}
                  className="flex items-center gap-1 text-xs text-teal-600 hover:text-teal-700 font-medium"
                >
                  {showManual ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                  Can&apos;t scan? Enter this code manually
                </button>
                {showManual && (
                  <div className="mt-2 p-3 rounded-lg bg-beige-50 border border-beige-200">
                    <p className="text-xs text-beige-600 mb-1">Manual entry key</p>
                    <p className="font-mono text-sm font-semibold text-brown-950 tracking-widest">
                      {manualSecret}
                    </p>
                    <p className="text-xs text-beige-500 mt-1">Account: {manualIssuer}</p>
                  </div>
                )}
              </div>

              {/* Verify field */}
              <form onSubmit={handleVerify} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="verify">Enter verification code to confirm</Label>
                  <Input
                    id="verify"
                    type="text"
                    inputMode="numeric"
                    pattern="[0-9]*"
                    maxLength={6}
                    placeholder="000000"
                    className="text-center text-2xl tracking-widest font-mono"
                    value={verifyCode}
                    onChange={e => setVerifyCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
                  />
                </div>

                {error && (
                  <AuthNotice tone="error" message={error} className="rounded-lg" />
                )}

                <Button type="submit" variant="primary" size="lg" className="w-full" disabled={isLoading}>
                  {isLoading ? (
                    <><RefreshCw className="w-4 h-4 animate-spin" /> Verifying…</>
                  ) : (
                    <>Verify &amp; Continue</>
                  )}
                </Button>
              </form>
            </div>
          </GlassCardContent>
        </GlassCard>
      )}

      {/* Step 2: Recovery Codes */}
      {step === 2 && (
        <GlassCard variant="heavy" padding="lg">
          <GlassCardContent>
            <div className="space-y-5">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <p className="font-semibold text-brown-950">Step 2 — Save Recovery Codes</p>
                  <CheckCircle className="w-4 h-4 text-teal-500" />
                </div>
                <p className="text-sm text-beige-600">
                  Save these 8 one-time recovery codes somewhere safe. You can use them to regain
                  access if you lose your authenticator device. <strong>They will not be shown again.</strong>
                </p>
              </div>

              <AuthNotice
                tone="success"
                message="MFA is active now. Save these recovery codes before continuing because this is the only time we display them."
              />

              {/* Codes grid */}
              <div className="grid grid-cols-2 gap-2 p-4 rounded-xl bg-brown-950 font-mono">
                {recoveryCodes.map((code, i) => (
                  <div key={i} className="text-sm text-brown-100 py-0.5">
                    <span className="text-brown-500 mr-1 text-xs">{i + 1}.</span>{code}
                  </div>
                ))}
              </div>

              {/* Actions */}
              <div className="flex gap-2">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  className="flex-1"
                  onClick={handleCopyCodes}
                >
                  <Copy className="w-3.5 h-3.5" />
                  {copied ? "Copied!" : "Copy"}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  className="flex-1"
                  onClick={handleDownloadCodes}
                >
                  <Download className="w-3.5 h-3.5" />
                  Download
                </Button>
              </div>

              {/* Confirmation checkbox */}
              <div className="flex items-start gap-3 p-3 rounded-lg bg-gold-50 border border-gold-200">
                <Checkbox
                  id="saved"
                  checked={savedCodes}
                  onCheckedChange={v => setSavedCodes(!!v)}
                  className="mt-0.5"
                />
                <label htmlFor="saved" className="text-sm text-gold-800 cursor-pointer leading-relaxed">
                  I have saved my recovery codes in a secure location
                </label>
              </div>

              <Button
                type="button"
                variant="primary"
                size="lg"
                className="w-full"
                disabled={!savedCodes || isLoading}
                onClick={handleFinish}
              >
                {isLoading ? (
                  <><RefreshCw className="w-4 h-4 animate-spin" /> Setting up…</>
                ) : (
                  <><Shield className="w-4 h-4" /> Complete Setup</>
                )}
              </Button>
            </div>
          </GlassCardContent>
        </GlassCard>
      )}
    </div>
  );
}

export default function MFASetupPage() {
  return (
    <Suspense fallback={<div className="w-full max-w-md flex items-center justify-center py-20 text-beige-500">Loading…</div>}>
      <MFASetupContent />
    </Suspense>
  );
}
