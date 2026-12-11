import { Metadata } from "next";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export const metadata: Metadata = {
  title: "Privacy Policy - NextStep",
  description: "NextStep's privacy policy explaining how we collect, use, and protect your data.",
};

export default function PrivacyPage() {
  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900 px-4 py-12">
      <div className="max-w-3xl mx-auto space-y-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-gray-100 mb-2">Privacy Policy</h1>
          <p className="text-gray-600 dark:text-gray-400">Last updated: December 2024</p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>1. Information We Collect</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>We collect information you provide directly to us:</p>
            <ul className="list-disc list-inside space-y-2">
              <li>Account information: email, password (hashed)</li>
              <li>Profile data: desired roles, skills, experience, location preferences</li>
              <li>Resume text (if uploaded) - we extract skills and discard the file</li>
              <li>Usage data: job views, applications, feedback (save/hide/apply)</li>
              <li>Communication preferences: notification frequency, timezone</li>
            </ul>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>2. How We Use Your Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <ul className="list-disc list-inside space-y-2">
              <li>Match you with relevant job opportunities using AI</li>
              <li>Send personalized job alerts via email and in-app</li>
              <li>Improve our matching algorithms</li>
              <li>Provide customer support</li>
              <li>Comply with legal obligations</li>
            </ul>
            <p>We do NOT sell your data to third parties.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>3. Data Sharing</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>We may share your data with:</p>
            <ul className="list-disc list-inside space-y-2">
              <li>Job boards and ATS providers (Greenhouse, Lever, etc.) - only to fetch public job postings</li>
              <li>AI providers (Anthropic) - for job understanding and match explanations (only structured data, no PII)</li>
              <li>Email provider (SendGrid) - for sending notifications</li>
              <li>Cloud providers (AWS/GCP) - for hosting</li>
            </ul>
            <p>All processors are bound by data processing agreements.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>4. Data Retention</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <ul className="list-disc list-inside space-y-2">
              <li>Account data: Retained while account is active</li>
              <li>Job match data: Retained for 2 years</li>
              <li>Notification logs: Retained for 1 year</li>
              <li>Ingestion logs: Retained for 90 days</li>
              <li>Deleted accounts: All data purged within 30 days</li>
            </ul>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>5. Your Rights</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>Under GDPR/CCPA, you have the right to:</p>
            <ul className="list-disc list-inside space-y-2">
              <li>Access your data</li>
              <li>Rectify inaccurate data</li>
              <li>Erase your data (delete account)</li>
              <li>Restrict processing</li>
              <li>Data portability</li>
              <li>Object to processing</li>
            </ul>
            <p>Exercise these rights via Settings → Danger Zone → Delete Account, or contact us.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>6. Security</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <ul className="list-disc list-inside space-y-2">
              <li>Passwords hashed with Argon2</li>
              <li>JWT tokens in HttpOnly, Secure, SameSite=Lax cookies</li>
              <li>HTTPS enforced via Caddy with HSTS</li>
              <li>Rate limiting on auth endpoints</li>
              <li>Regular security updates</li>
            </ul>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>7. Cookies</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>We use only essential cookies:</p>
            <ul className="list-disc list-inside space-y-2">
              <li>access_token (15 min) - authentication</li>
              <li>refresh_token (7 days) - session persistence</li>
              <li>csrf_token - CSRF protection</li>
            </ul>
            <p>No tracking or analytics cookies.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>8. Children's Privacy</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>Our service is intended for users 16+. We do not knowingly collect data from children under 16.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>9. Changes to This Policy</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>We may update this policy. Changes will be posted here with updated date. Continued use constitutes acceptance.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>10. Contact Us</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>Questions about this policy?</p>
            <p>Email: privacy@nextstep.example.com</p>
          </CardContent>
        </Card>

        <div className="text-center pt-4">
          <Button variant="outline" onClick={() => window.history.back()}>
            Back to Settings
          </Button>
        </div>
      </div>
    </div>
  );
}