"use client";

import { useState, useEffect } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { api } from "@/lib/api";
import toast from "react-hot-toast";
import { MailCheck, Mail, Loader2, AlertCircle, CheckCircle } from "lucide-react";

export default function VerifyEmailPage() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const [status, setStatus] = useState<"loading" | "success" | "error" | "idle">("loading");
  const [message, setMessage] = useState("");
  const [email, setEmail] = useState("");

  useEffect(() => {
    const token = searchParams.get("token");
    if (token) {
      verifyEmail(token);
    } else {
      setStatus("idle");
      setMessage("No verification token provided.");
    }
  }, [searchParams]);

  const verifyEmail = async (token: string) => {
    setStatus("loading");
    try {
      const response = await api.post("/auth/verify-email", { token });
      setStatus("success");
      setMessage(response.data.message || "Email verified successfully!");
      setEmail("your email");
    } catch (error: unknown) {
      setStatus("error");
      setMessage(error instanceof Error ? error.message : "Verification failed. The link may be invalid or expired.");
    }
  };

  const resendVerification = async () => {
    setStatus("loading");
    try {
      await api.post("/auth/resend-verification");
      toast.success("Verification email sent!");
    } catch (error: unknown) {
      toast.error(error instanceof Error ? error.message : "Failed to send verification email");
      setStatus("error");
    }
  };

  const getStatusIcon = () => {
    switch (status) {
      case "loading":
        return <Loader2 className="h-12 w-12 text-primary-600 animate-spin" />;
      case "success":
        return <CheckCircle className="h-12 w-12 text-green-600" />;
      case "error":
        return <AlertCircle className="h-12 w-12 text-red-600" />;
      default:
        return <Mail className="h-12 w-12 text-gray-400" />;
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-900 px-4 py-12">
      <Card className="w-full max-w-md text-center">
        <CardHeader>
          <div className="mx-auto mb-4">{getStatusIcon()}</div>
          <CardTitle className="text-2xl font-bold">
            {status === "loading" ? "Verifying..." : status === "success" ? "Email Verified!" : "Verification Failed"}
          </CardTitle>
          <CardDescription>{message}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {status === "success" && (
            <div className="space-y-3">
              <p className="text-sm text-gray-600 dark:text-gray-400">
                You can now sign in to your account.
              </p>
              <Button onClick={() => router.push("/login")} className="w-full">
                Continue to Login
              </Button>
            </div>
          )}

          {status === "error" && (
            <div className="space-y-3">
              <p className="text-sm text-gray-600 dark:text-gray-400">
                The verification link may have expired or already been used.
              </p>
              <Button variant="outline" onClick={resendVerification} className="w-full">
                Resend Verification Email
              </Button>
              <Link href="/register" className="text-sm text-primary-600 hover:underline">
                Create a new account
              </Link>
            </div>
          )}

          {status === "idle" && (
            <div className="space-y-3">
              <p className="text-sm text-gray-600 dark:text-gray-400">
                Please check your email for a verification link, or request a new one.
              </p>
              <Button variant="outline" onClick={resendVerification} className="w-full">
                Resend Verification Email
              </Button>
            </div>
          )}
        </CardContent>
        <CardFooter className="flex justify-center">
          <Link href="/login" className="text-sm text-primary-600 hover:underline">
            Back to login
          </Link>
        </CardFooter>
      </Card>
    </div>
  );
}