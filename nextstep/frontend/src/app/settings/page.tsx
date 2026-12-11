"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import toast from "react-hot-toast";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Checkbox } from "@/components/ui/checkbox";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Separator } from "@/components/ui/separator";
import { User, Bell, Shield, Trash2, Save, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

const profileSchema = z.object({
  desired_roles: z.array(z.string()),
  skills: z.array(z.string()),
  graduation_year: z.number().min(1990).max(2030).nullable().optional(),
  years_experience: z.number().min(0).max(50).nullable().optional(),
  employment_types: z.array(z.string()).min(1),
  preferred_locations: z.array(z.string()),
  remote_ok: z.boolean(),
  notify_email: z.boolean(),
  notify_frequency: z.enum(["instant", "daily", "weekly"]),
  timezone: z.string(),
  min_match_score: z.number().min(0).max(100),
});

const passwordSchema = z.object({
  current_password: z.string().min(1, "Current password required"),
  new_password: z
    .string()
    .min(8, "At least 8 characters")
    .regex(/[A-Z]/, "Uppercase required")
    .regex(/[a-z]/, "Lowercase required")
    .regex(/[0-9]/, "Number required")
    .regex(/[^A-Za-z0-9]/, "Special character required"),
  confirm_password: z.string(),
}).refine((data) => data.new_password === data.confirm_password, {
  message: "Passwords don't match",
  path: ["confirm_password"],
});

const EMPLOYMENT_TYPES = [
  { value: "full_time", label: "Full-time" },
  { value: "internship", label: "Internship" },
  { value: "contract", label: "Contract" },
  { value: "part_time", label: "Part-time" },
];

const TIMEZONES = [
  "UTC",
  "America/Los_Angeles",
  "America/Denver",
  "America/Chicago",
  "America/New_York",
  "Europe/London",
  "Europe/Paris",
  "Europe/Berlin",
  "Asia/Tokyo",
  "Asia/Shanghai",
  "Asia/Singapore",
  "Australia/Sydney",
];

export default function SettingsPage() {
  const { profile, refreshProfile, user } = useAuth();
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState("profile");

  const profileForm = useForm<z.infer<typeof profileSchema>>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      desired_roles: profile?.desired_roles || [],
      skills: profile?.skills || [],
      graduation_year: profile?.graduation_year || null,
      years_experience: profile?.years_experience || null,
      employment_types: profile?.employment_types || ["full_time"],
      preferred_locations: profile?.preferred_locations || [],
      remote_ok: profile?.remote_ok ?? true,
      notify_email: profile?.notify_email ?? true,
      notify_frequency: profile?.notify_frequency || "daily",
      timezone: profile?.timezone || "UTC",
      min_match_score: profile?.min_match_score || 60,
    },
  });

  const passwordForm = useForm<z.infer<typeof passwordSchema>>({
    resolver: zodResolver(passwordSchema),
  });

  const updateProfileMutation = useMutation({
    mutationFn: (data: z.infer<typeof profileSchema>) => api.put("/profile", data),
    onSuccess: async () => {
      await refreshProfile();
      queryClient.invalidateQueries({ queryKey: ["feed"] });
      toast.success("Profile updated!");
    },
    onError: (error: unknown) => {
      toast.error(error instanceof Error ? error.message : "Failed to update profile");
    },
  });

  const updatePasswordMutation = useMutation({
    mutationFn: (data: z.infer<typeof passwordSchema>) =>
      api.post("/auth/reset-password", {
        token: "", // This would need a different endpoint
        password: data.new_password,
      }),
    onSuccess: () => {
      toast.success("Password updated!");
      passwordForm.reset();
    },
    onError: (error: unknown) => {
      toast.error(error instanceof Error ? error.message : "Failed to update password");
    },
  });

  const deleteAccountMutation = useMutation({
    mutationFn: () => api.delete("/users/me"),
    onSuccess: () => {
      toast.success("Account deleted");
      window.location.href = "/login";
    },
    onError: (error: unknown) => {
      toast.error(error instanceof Error ? error.message : "Failed to delete account");
    },
  });

  const handleRoleToggle = (role: string) => {
    const roles = profileForm.watch("desired_roles") || [];
    if (roles.includes(role)) {
      profileForm.setValue("desired_roles", roles.filter((r) => r !== role));
    } else {
      profileForm.setValue("desired_roles", [...roles, role]);
    }
  };

  const handleSkillToggle = (skill: string) => {
    const skills = profileForm.watch("skills") || [];
    if (skills.includes(skill)) {
      profileForm.setValue("skills", skills.filter((s) => s !== skill));
    } else {
      profileForm.setValue("skills", [...skills, skill]);
    }
  };

  const handleLocationToggle = (location: string) => {
    const locations = profileForm.watch("preferred_locations") || [];
    if (locations.includes(location)) {
      profileForm.setValue("preferred_locations", locations.filter((l) => l !== location));
    } else {
      profileForm.setValue("preferred_locations", [...locations, location]);
    }
  };

  const handleEmpTypeToggle = (type: string) => {
    const types = profileForm.watch("employment_types") || [];
    if (types.includes(type)) {
      profileForm.setValue("employment_types", types.filter((t) => t !== type));
    } else {
      profileForm.setValue("employment_types", [...types, type]);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900 px-4 py-8">
      <div className="max-w-3xl mx-auto space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">Settings</h1>
          <p className="text-gray-600 dark:text-gray-400">Manage your profile and preferences</p>
        </div>

        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="profile"><User className="mr-2 h-4 w-4" /> Profile</TabsTrigger>
            <TabsTrigger value="notifications"><Bell className="mr-2 h-4 w-4" /> Notifications</TabsTrigger>
            <TabsTrigger value="account"><Shield className="mr-2 h-4 w-4" /> Account</TabsTrigger>
          </TabsList>

          {/* Profile Tab */}
          <TabsContent value="profile" className="mt-4">
            <form onSubmit={profileForm.handleSubmit((data) => updateProfileMutation.mutate(data))} className="space-y-6">
              <Card>
                <CardHeader>
                  <CardTitle>Desired Roles</CardTitle>
                  <CardDescription>Select the roles you're interested in</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="flex flex-wrap gap-2">
                    {["Software Engineer", "Backend Engineer", "Frontend Engineer", "Full Stack Engineer", "Data Scientist", "ML Engineer", "DevOps Engineer", "Mobile Engineer"].map((role) => (
                      <Badge
                        key={role}
                        variant={profileForm.watch("desired_roles")?.includes(role) ? "default" : "outline"}
                        className="cursor-pointer"
                        onClick={() => handleRoleToggle(role)}
                      >
                        {role}
                      </Badge>
                    ))}
                  </div>
                  <Input
                    placeholder="Add custom role..."
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && e.currentTarget.value.trim()) {
                        e.preventDefault();
                        handleRoleToggle(e.currentTarget.value.trim());
                        e.currentTarget.value = "";
                      }
                    }}
                  />
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Skills</CardTitle>
                  <CardDescription>Your technical and functional skills</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="flex flex-wrap gap-2 mb-3">
                    {(profileForm.watch("skills") || []).map((skill) => (
                      <Badge key={skill} variant="default" className="gap-1" onClick={() => handleSkillToggle(skill)}>
                        {skill}
                        <span className="cursor-pointer" onClick={() => handleSkillToggle(skill)}>×</span>
                      </Badge>
                    ))}
                  </div>
                  <Input
                    placeholder="Add skill..."
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && e.currentTarget.value.trim()) {
                        e.preventDefault();
                        handleSkillToggle(e.currentTarget.value.trim());
                        e.currentTarget.value = "";
                      }
                    }}
                  />
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Experience</CardTitle>
                </CardHeader>
                <CardContent className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                      Graduation Year
                    </label>
                    <Select
                      options={[
                        { value: "", label: "Select year" },
                        ...Array.from({ length: 15 }, (_, i) => 2025 + i).map((y) => ({ value: String(y), label: String(y) })),
                      ]}
                      {...profileForm.register("graduation_year", { valueAsNumber: true })}
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                      Years of Experience
                    </label>
                    <Input
                      type="number"
                      min={0}
                      max={50}
                      step={0.5}
                      {...profileForm.register("years_experience", { valueAsNumber: true })}
                    />
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Employment Types</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex flex-wrap gap-2">
                    {EMPLOYMENT_TYPES.map((type) => (
                      <Badge
                        key={type.value}
                        variant={profileForm.watch("employment_types")?.includes(type.value) ? "default" : "outline"}
                        className="cursor-pointer"
                        onClick={() => handleEmpTypeToggle(type.value)}
                      >
                        {type.label}
                      </Badge>
                    ))}
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Preferred Locations</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex flex-wrap gap-2 mb-3">
                    {(profileForm.watch("preferred_locations") || []).map((loc) => (
                      <Badge key={loc} variant="secondary" className="gap-1" onClick={() => handleLocationToggle(loc)}>
                        {loc}
                        <span className="cursor-pointer" onClick={() => handleLocationToggle(loc)}>×</span>
                      </Badge>
                    ))}
                  </div>
                  <Input
                    placeholder="Add city, country..."
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && e.currentTarget.value.trim()) {
                        e.preventDefault();
                        handleLocationToggle(e.currentTarget.value.trim());
                        e.currentTarget.value = "";
                      }
                    }}
                  />
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Remote Work</CardTitle>
                </CardHeader>
                <CardContent>
                  <Checkbox
                    {...profileForm.register("remote_ok")}
                    label="Open to remote positions"
                  />
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Minimum Match Score</CardTitle>
                </CardHeader>
                <CardContent>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                    Only show jobs with match score above: {profileForm.watch("min_match_score")}%
                  </label>
                  <input
                    type="range"
                    min={0}
                    max={100}
                    step={5}
                    {...profileForm.register("min_match_score", { valueAsNumber: true })}
                    className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer dark:bg-gray-700"
                  />
                </CardContent>
              </Card>

              <Button type="submit" className="w-full sm:w-auto" loading={updateProfileMutation.isPending}>
                <Save className="mr-2 h-4 w-4" />
                Save Profile
              </Button>
            </form>
          </TabsContent>

          {/* Notifications Tab */}
          <TabsContent value="notifications" className="mt-4">
            <form onSubmit={profileForm.handleSubmit((data) => updateProfileMutation.mutate(data))} className="space-y-6">
              <Card>
                <CardHeader>
                  <CardTitle>Email Notifications</CardTitle>
                  <CardDescription>Receive job alerts via email</CardDescription>
                </CardHeader>
                <CardContent>
                  <Checkbox
                    {...profileForm.register("notify_email")}
                    label="Enable email notifications"
                  />
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Frequency</CardTitle>
                </CardHeader>
                <CardContent>
                  <Select
                    options={[
                      { value: "instant", label: "Instant (batched, max 1/hour)" },
                      { value: "daily", label: "Daily digest (8 AM your time)" },
                      { value: "weekly", label: "Weekly digest (Monday 8 AM)" },
                    ]}
                    {...profileForm.register("notify_frequency")}
                    disabled={!profileForm.watch("notify_email")}
                  />
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Timezone</CardTitle>
                </CardHeader>
                <CardContent>
                  <Select
                    options={TIMEZONES.map((tz) => ({ value: tz, label: tz }))}
                    {...profileForm.register("timezone")}
                    disabled={!profileForm.watch("notify_email")}
                  />
                </CardContent>
              </Card>

              <Button type="submit" className="w-full sm:w-auto" loading={updateProfileMutation.isPending} disabled={!profileForm.watch("notify_email")}>
                <Save className="mr-2 h-4 w-4" />
                Save Notification Settings
              </Button>
            </form>
          </TabsContent>

          {/* Account Tab */}
          <TabsContent value="account" className="mt-4">
            <Card>
              <CardHeader>
                <CardTitle>Account Information</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center justify-between p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
                  <div>
                    <p className="text-sm text-gray-500 dark:text-gray-400">Email</p>
                    <p className="font-medium">{user?.email}</p>
                  </div>
                  {user?.email_verified ? (
                    <Badge variant="success">Verified</Badge>
                  ) : (
                    <Badge variant="warning">Unverified</Badge>
                  )}
                </div>
                <div className="flex items-center justify-between p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
                  <div>
                    <p className="text-sm text-gray-500 dark:text-gray-400">Member since</p>
                    <p className="font-medium">{user?.created_at ? new Date(user.created_at).toLocaleDateString() : "N/A"}</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="border-red-200 dark:border-red-800">
              <CardHeader>
                <CardTitle className="text-red-600 dark:text-red-400 flex items-center gap-2">
                  <Trash2 className="h-5 w-5" />
                  Danger Zone
                </CardTitle>
                <CardDescription>Irreversible actions</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="flex items-center justify-between p-4 bg-red-50 dark:bg-red-900/20 rounded-lg border border-red-200 dark:border-red-800">
                  <div>
                    <p className="font-medium text-red-600 dark:text-red-400">Delete Account</p>
                    <p className="text-sm text-gray-600 dark:text-gray-400">Permanently delete your account and all data</p>
                  </div>
                  <Button
                    variant="destructive"
                    onClick={() => {
                      if (confirm("Are you sure you want to permanently delete your account? This cannot be undone.")) {
                        deleteAccountMutation.mutate();
                      }
                    }}
                    loading={deleteAccountMutation.isPending}
                  >
                    Delete Account
                  </Button>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}

import { Separator } from "@/components/ui/separator";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";