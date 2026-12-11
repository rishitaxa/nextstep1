import { Metadata } from "next";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export const metadata: Metadata = {
  title: "Terms of Service - NextStep",
  description: "NextStep's terms of service governing the use of our job discovery platform.",
};

export default function TermsPage() {
  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900 px-4 py-12">
      <div className="max-w-3xl mx-auto space-y-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-gray-100 mb-2">Terms of Service</h1>
          <p className="text-gray-600 dark:text-gray-400">Last updated: December 2024</p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>1. Acceptance of Terms</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>By accessing or using NextStep ("the Service"), you agree to be bound by these Terms of Service ("Terms"). If you disagree with any part, you may not use the Service.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>2. Description of Service</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>NextStep is a job discovery, matching, and alert platform for students. We:</p>
            <ul className="list-disc list-inside space-y-2">
              <li>Aggregate job postings from public company career pages and feeds</li>
              <li>Structure job data using AI</li>
              <li>Match jobs to your profile</li>
              <li>Send personalized alerts via email and in-app</li>
            </ul>
            <p><strong>We do NOT:</strong> auto-apply to jobs, scrape LinkedIn, or guarantee job placement.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>3. User Accounts</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <ul className="list-disc list-inside space-y-2">
              <li>You must be 16+ to create an account</li>
              <li>Provide accurate information</li>
              <li>Keep credentials secure</li>
              <li>Notify us of unauthorized access</li>
              <li>One account per person</li>
            </ul>
            <p>We may suspend accounts violating these Terms.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>4. Job Data and Sources</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>Job postings are sourced from:</p>
            <ul className="list-disc list-inside space-y-2">
              <li>Public company career pages (Greenhouse, Lever, Ashby, SmartRecruiters, Workday)</li>
              <li>Public RSS/Atom/JSON feeds</li>
              <li>Partner APIs (with agreements)</li>
            </ul>
            <p>We respect robots.txt and ToS. We do NOT scrape LinkedIn (prohibited by their User Agreement).</p>
            <p>Job data is for informational purposes only. Verify details on the employer's site before applying.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>5. AI Processing</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>We use AI (Anthropic Claude) to:</p>
            <ul className="list-disc list-inside space-y-2">
              <li>Extract structured data from job postings</li>
              <li>Generate match explanations</li>
              <li>Extract skills from resumes</li>
            </ul>
            <p>No PII is sent to AI providers. Only structured, anonymized data is processed.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>6. Email Communications</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>By creating an account, you agree to receive:</p>
            <ul className="list-disc list-inside space-y-2">
              <li>Job alert emails (instant/daily/weekly per your settings)</li>
              <li>Account-related emails (verification, password reset)</li>
              <li>Important service announcements</li>
            </ul>
            <p>Unsubscribe anytime via Settings or the link in emails.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>7. Prohibited Uses</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>You may not:</p>
            <ul className="list-disc list-inside space-y-2">
              <li>Reverse engineer our matching algorithms</li>
              <li>Scrape or bulk download job data</li>
              <li>Use the Service for spam or recruitment</li>
              <li>Impersonate others</li>
              <li>Violate any laws or third-party rights</li>
            </ul>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>8. Intellectual Property</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>The Service and its original content are owned by NextStep. Job postings belong to their respective employers.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>9. Disclaimer of Warranties</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>THE SERVICE IS PROVIDED "AS IS" WITHOUT WARRANTIES OF ANY KIND. We do not warrant that:</p>
            <ul className="list-disc list-inside space-y-2">
              <li>The Service will be uninterrupted or error-free</li>
              <li>Job data is accurate, complete, or current</li>
              <li>Matches will result in interviews or offers</li>
              <li>The Service meets your requirements</li>
            </ul>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>10. Limitation of Liability</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>TO THE MAXIMUM EXTENT PERMITTED BY LAW, NEXTSTEP SHALL NOT BE LIABLE FOR ANY INDIRECT, INCIDENTAL, SPECIAL, CONSEQUENTIAL, OR PUNITIVE DAMAGES, OR LOSS OF PROFITS, DATA, OR OPPORTUNITIES.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>11. Termination</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>We may terminate your account for violating these Terms. You may delete your account anytime in Settings.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>12. Governing Law</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>These Terms are governed by the laws of Delaware, USA, without regard to conflict of law principles.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>13. Changes to Terms</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>We may modify these Terms. Continued use after changes constitutes acceptance. Material changes will be communicated via email.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>14. Contact</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-gray-700 dark:text-gray-300">
            <p>Questions about these Terms?</p>
            <p>Email: legal@nextstep.example.com</p>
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