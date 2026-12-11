"use client";

import { useState, useEffect } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { api } from "@/lib/api";
import toast from "react-hot-toast";
import { MailX, CheckCircle, Loader2, AlertCircle } from "lucide-react";

export default function UnsubscribePage() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const [status, setStatus] = useState<"loading" | "success" | "error" | "idle">("loading");
  const [message, setMessage] = useState("");
  const [unsubscribing, setUnsubscribing] = useState(false);

  useEffect(() => {
    const token = searchParams.get("token");
    if (token) {
      // Verify token validity (in real app, call API to verify)
      setStatus("idle");
    } else {
      setStatus("error");
      setMessage("Invalid or missing unsubscribe token.");
    }
  }, [searchParams]);

  const handleUnsubscribe = async () => {
    const token = searchParams.get("token");
    if (!token) return;

    setUnsubscribing(true);
    try {
      // In real app, call API with token
      // await api.post("/auth/unsubscribe", { token });
      // For now, simulate success
      await new Promise((resolve) => setTimeout(resolve, 1000));
      setStatus("success");
      setMessage("You have been unsubscribed from all job alerts.");
    } catch (error: unknown) {
      setStatus("error");
      setMessage(error instanceof Error ? error.message : "Failed to unsubscribe. Please try again.");
    } finally {
      setUnsubscribing(false);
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
        return <MailX className="h-12 w-12 text-gray-400" />;
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-900 px-4 py-12">
      <Card className="w-full max-w-md text-center">
        <CardHeader>
          <div className="mx-auto mb-4">{getStatusIcon()}</div>
          <CardTitle className="text-2xl font-bold">
            {status === "loading" ? "Unsubscribing..." : status === "success" ? "Unsubscribed" : "Unsubscribe from Alerts"}
          </CardTitle>
          <CardDescription>{message || "Click the button below to unsubscribe from all job alert emails."}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {status === "idle" && (
            <Button variant="destructive" onClick={handleUnsubscribe} loading={unsubscribing} className="w-full">
              Unsubscribe from all emails
            </Button>
          )}

          {status === "success" && (
            <div className="space-y-3">
              <p className="text-sm text-gray-600 dark:text-gray-400">
                You will no longer receive job alert emails from NextStep.
              </p>
              <Button variant="outline" onClick={() => router.push("/login")} className="w-full">
                Back to Login
              </Button>
            </div>
          )}

          {status === "error" && (
            <div className="space-y-3">
              <Button variant="outline" onClick={handleUnsubscribe} loading={unsubscribing} className="w-full">
                Try Again
              </Button>
              <Button variant="ghost" onClick={() => router.push("/settings")} className="w-full">
                Manage Preferences Instead
              </Button>
            </div>
          )}
        </CardContent>
        <CardFooter className="flex justify-center">
          <p className="text-sm text-gray-500 dark:text-gray-400">
            You can also manage your preferences in{" "}
            <Button variant="ghost" className="p-0 h-auto" onClick={() => router.push("/settings")}>
              Settings
            </Button>
          </p>
        </CardFooter>
      </Card>
    </div>
  );
}