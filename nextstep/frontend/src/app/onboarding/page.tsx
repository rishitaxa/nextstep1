"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Checkbox } from "@/components/ui/checkbox";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import toast from "react-hot-toast";
import { ChevronLeft, ChevronRight, Check, Upload, X, Brain, Briefcase, GraduationCap, MapPin, Globe, Clock, Save } from "lucide-react";
import { DropzoneArea } from "react-dropzone";
import { cn } from "@/lib/utils";

const STEPS = [
  { id: "roles", title: "Desired Roles", icon: Briefcase },
  { id: "skills", title: "Skills", icon: Brain },
  { id: "experience", title: "Experience", icon: GraduationCap },
  { id: "preferences", title: "Preferences", icon: MapPin },
  { id: "notifications", title: "Notifications", icon: Globe },
  { id: "resume", title: "Resume (Optional)", icon: Upload },
];

const onboardingSchema = z.object({
  desired_roles: z.array(z.string()).min(1, "Select at least one role"),
  skills: z.array(z.string()),
  graduation_year: z.number().min(1990).max(2030).nullable().optional(),
  years_experience: z.number().min(0).max(50).nullable().optional(),
  employment_types: z.array(z.string()).min(1, "Select at least one type"),
  preferred_locations: z.array(z.string()),
  remote_ok: z.boolean().default(true),
  notify_email: z.boolean().default(true),
  notify_frequency: z.enum(["instant", "daily", "weekly"]).default("daily"),
  timezone: z.string().default("UTC"),
  min_match_score: z.number().min(0).max(100).default(60),
  resume_text: z.string().optional(),
});

type OnboardingForm = z.infer<typeof onboardingSchema>;

const COMMON_ROLES = [
  "Software Engineer",
  "Backend Engineer",
  "Frontend Engineer",
  "Full Stack Engineer",
  "Data Scientist",
  "Machine Learning Engineer",
  "DevOps Engineer",
  "Mobile Engineer",
  "Security Engineer",
  "QA Engineer",
  "Engineering Manager",
  "Product Manager",
  "Designer",
  "Data Analyst",
  "Systems Engineer",
];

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

export default function OnboardingPage() {
  const router = useRouter();
  const { refreshProfile } = useAuth();
  const queryClient = useQueryClient();
  const [currentStep, setCurrentStep] = useState(0);
  const [extractedSkills, setExtractedSkills] = useState<string[]>([]);
  const [resumeUploading, setResumeUploading] = useState(false);

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors },
  } = useForm<OnboardingForm>({
    resolver: zodResolver(onboardingSchema),
    defaultValues: {
      desired_roles: [],
      skills: [],
      employment_types: ["full_time"],
      preferred_locations: [],
      remote_ok: true,
      notify_email: true,
      notify_frequency: "daily",
      timezone: "UTC",
      min_match_score: 60,
    },
  });

  const updateProfileMutation = useMutation({
    mutationFn: (data: Partial<OnboardingForm>) => api.put("/profile", data),
    onSuccess: async () => {
      await refreshProfile();
      queryClient.invalidateQueries({ queryKey: ["feed"] });
      toast.success("Profile saved!");
      router.push("/feed");
    },
    onError: (error: unknown) => {
      toast.error(error instanceof Error ? error.message : "Failed to save profile");
    },
  });

  const uploadResumeMutation = useMutation({
    mutationFn: (file: File) => {
      const formData = new FormData();
      formData.append("file", file);
      return api.post("/profile/resume", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
    },
    onSuccess: (response) => {
      setExtractedSkills(response.data.extracted_skills);
      toast.success("Resume processed! Review extracted skills below.");
    },
    onError: (error: unknown) => {
      toast.error(error instanceof Error ? error.message : "Failed to process resume");
    },
    onSettled: () => setResumeUploading(false),
  });

  const onSubmit = (data: OnboardingForm) => {
    updateProfileMutation.mutate(data);
  };

  const handleNext = () => {
    if (currentStep < STEPS.length - 1) {
      setCurrentStep((prev) => prev + 1);
    }
  };

  const handleBack = () => {
    if (currentStep > 0) {
      setCurrentStep((prev) => prev - 1);
    }
  };

  const handleSkillAdd = (skill: string) => {
    const skills = watch("skills") || [];
    if (!skills.includes(skill)) {
      setValue("skills", [...skills, skill], { shouldValidate: true });
    }
  };

  const handleSkillRemove = (skill: string) => {
    const skills = watch("skills") || [];
    setValue("skills", skills.filter((s) => s !== skill), { shouldValidate: true });
  };

  const handleRoleAdd = (role: string) => {
    const roles = watch("desired_roles") || [];
    if (!roles.includes(role)) {
      setValue("desired_roles", [...roles, role], { shouldValidate: true });
    }
  };

  const handleRoleRemove = (role: string) => {
    const roles = watch("desired_roles") || [];
    setValue("desired_roles", roles.filter((r) => r !== role), { shouldValidate: true });
  };

  const handleLocationAdd = (location: string) => {
    const locations = watch("preferred_locations") || [];
    if (!locations.includes(location)) {
      setValue("preferred_locations", [...locations, location], { shouldValidate: true });
    }
  };

  const handleLocationRemove = (location: string) => {
    const locations = watch("preferred_locations") || [];
    setValue("preferred_locations", locations.filter((l) => l !== location), { shouldValidate: true });
  };

  const handleDropzoneFiles = (files: File[]) => {
    if (files.length > 0) {
      setResumeUploading(true);
      uploadResumeMutation.mutate(files[0]);
    }
  };

  const step = STEPS[currentStep];
  const progress = ((currentStep + 1) / STEPS.length) * 100;

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      <div className="max-w-3xl mx-auto px-4 py-8">
        {/* Progress Header */}
        <div className="mb-8">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">Complete Your Profile</h1>
              <p className="text-gray-600 dark:text-gray-400">Help us find your perfect job matches</p>
            </div>
          </div>

          {/* Progress Bar */}
          <div className="relative h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
            <div
              className="h-full bg-primary-600 transition-all duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>

          {/* Step Indicators */}
          <div className="flex justify-between mt-4">
            {STEPS.map((s, i) => (
              <div key={s.id} className="flex flex-col items-center">
                <div
                  className={cn(
                    "w-10 h-10 rounded-full flex items-center justify-center text-sm font-medium transition-all",
                    i < currentStep
                      ? "bg-green-500 text-white"
                      : i === currentStep
                      ? "bg-primary-600 text-white"
                      : "bg-gray-200 dark:bg-gray-700 text-gray-500 dark:text-gray-400"
                  )}
                >
                  {i < currentStep ? <Check className="h-5 w-5" /> : <span>{i + 1}</span>}
                </div>
                <span className={cn("mt-1 text-xs text-center", i <= currentStep ? "font-medium text-gray-900 dark:text-gray-100" : "text-gray-500 dark:text-gray-400")}>
                  {s.title}
                </span>
              </div>
            ))}
          </div>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              {STEPS.map((s, i) => (
                <span key={s.id} className={cn("flex items-center gap-1", i === currentStep && "text-primary-600")}>
                  <s.icon className="h-5 w-5" />
                  {s.title}
                </span>
              ))}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
              {/* Step Content */}
              <div className="space-y-6">
                {/* Roles Step */}
                {currentStep === 0 && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                      What roles are you looking for? (Select at least one)
                    </label>
                    <div className="flex flex-wrap gap-2">
                      {COMMON_ROLES.map((role) => {
                        const selected = watch("desired_roles")?.includes(role);
                        return (
                          <Badge
                            key={role}
                            variant={selected ? "default" : "outline"}
                            className="cursor-pointer px-3 py-1.5"
                            onClick={() => selected ? handleRoleRemove(role) : handleRoleAdd(role)}
                          >
                            {role}
                          </Badge>
                        );
                      })}
                    </div>
                    <Input
                      placeholder="Add custom role..."
                      onKeyDown={(e) => {
                        if (e.key === "Enter" && e.currentTarget.value.trim()) {
                          e.preventDefault();
                          handleRoleAdd(e.currentTarget.value.trim());
                          e.currentTarget.value = "";
                        }
                      }}
                    />
                    {errors.desired_roles && (
                      <p className="text-sm text-red-600 dark:text-red-400">{errors.desired_roles.message}</p>
                    )}
                  </div>
                )}

                {/* Skills Step */}
                {currentStep === 1 && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                      Your skills (Add as many as relevant)
                    </label>
                    <div className="flex flex-wrap gap-2 mb-4">
                      {(watch("skills") || []).map((skill) => (
                        <Badge key={skill} variant="default" className="gap-1" onClick={() => handleSkillRemove(skill)}>
                          {skill}
                          <X className="h-3 w-3 cursor-pointer" />
                        </Badge>
                      ))}
                    </div>
                    <Input
                      placeholder="Type a skill and press Enter..."
                      onKeyDown={(e) => {
                        if (e.key === "Enter" && e.currentTarget.value.trim()) {
                          e.preventDefault();
                          handleSkillAdd(e.currentTarget.value.trim());
                          e.currentTarget.value = "";
                        }
                      }}
                    />
                    {extractedSkills.length > 0 && (
                      <div className="mt-4 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg border border-blue-200 dark:border-blue-800">
                        <p className="text-sm font-medium text-blue-800 dark:text-blue-200 mb-2">Extracted from resume:</p>
                        <div className="flex flex-wrap gap-2">
                          {extractedSkills.map((skill) => (
                            <Badge
                              key={skill}
                              variant="outline"
                              className="cursor-pointer"
                              onClick={() => handleSkillAdd(skill)}
                            >
                              + {skill}
                            </Badge>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {/* Experience Step */}
                {currentStep === 2 && (
                  <div className="grid gap-4 sm:grid-cols-2">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                        Graduation Year
                      </label>
                      <Select
                        options={[
                          { value: "", label: "Select year" },
                          ...Array.from({ length: 15 }, (_, i) => 2025 + i).map((y) => ({ value: String(y), label: String(y) })),
                        ]}
                        value={watch("graduation_year")?.toString() || ""}
                        onChange={(e) => setValue("graduation_year", e.target.value ? parseInt(e.target.value) : null)}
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
                        placeholder="0"
                        {...register("years_experience", { valueAsNumber: true })}
                      />
                    </div>
                  </div>
                )}

                {/* Preferences Step */}
                {currentStep === 3 && (
                  <div className="space-y-6">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                        Employment Types (Select at least one)
                      </label>
                      <div className="flex flex-wrap gap-2">
                        {EMPLOYMENT_TYPES.map((type) => {
                          const selected = watch("employment_types")?.includes(type.value);
                          return (
                            <Badge
                              key={type.value}
                              variant={selected ? "default" : "outline"}
                              className="cursor-pointer"
                              onClick={() => {
                                const types = watch("employment_types") || [];
                                if (selected) {
                                  setValue("employment_types", types.filter((t) => t !== type.value));
                                } else {
                                  setValue("employment_types", [...types, type.value]);
                                }
                              }}
                            >
                              {type.label}
                            </Badge>
                          );
                        })}
                      </div>
                      {errors.employment_types && (
                        <p className="text-sm text-red-600 dark:text-red-400">{errors.employment_types.message}</p>
                      )}
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                        Preferred Locations
                      </label>
                      <div className="flex flex-wrap gap-2 mb-2">
                        {(watch("preferred_locations") || []).map((loc) => (
                          <Badge key={loc} variant="secondary" className="gap-1" onClick={() => handleLocationRemove(loc)}>
                            {loc}
                            <X className="h-3 w-3 cursor-pointer" />
                          </Badge>
                        ))}
                      </div>
                      <Input
                        placeholder="Add city, country..."
                        onKeyDown={(e) => {
                          if (e.key === "Enter" && e.currentTarget.value.trim()) {
                            e.preventDefault();
                            handleLocationAdd(e.currentTarget.value.trim());
                            e.currentTarget.value = "";
                          }
                        }}
                      />
                    </div>

                    <Checkbox
                      {...register("remote_ok")}
                      label="Open to remote work"
                    />
                  </div>
                )}

                {/* Notifications Step */}
                {currentStep === 4 && (
                  <div className="space-y-6">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                        Email Notifications
                      </label>
                      <Checkbox
                        {...register("notify_email")}
                        label="Receive job alerts via email"
                      />
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                        Notification Frequency
                      </label>
                      <Select
                        options={[
                          { value: "instant", label: "Instant (batched, max 1/hour)" },
                          { value: "daily", label: "Daily digest (8 AM your time)" },
                          { value: "weekly", label: "Weekly digest (Monday 8 AM)" },
                        ]}
                        value={watch("notify_frequency") || "daily"}
                        onChange={(e) => setValue("notify_frequency", e.target.value as "instant" | "daily" | "weekly")}
                      />
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                        Timezone
                      </label>
                      <Select
                        options={TIMEZONES.map((tz) => ({ value: tz, label: tz }))}
                        value={watch("timezone") || "UTC"}
                        onChange={(e) => setValue("timezone", e.target.value)}
                      />
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                        Minimum Match Score: {watch("min_match_score")}%
                      </label>
                      <input
                        type="range"
                        min={0}
                        max={100}
                        step={5}
                        {...register("min_match_score", { valueAsNumber: true })}
                        className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer dark:bg-gray-700"
                      />
                      <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
                        Only show jobs with match score above this threshold
                      </p>
                    </div>
                  </div>
                )}

                {/* Resume Step */}
                {currentStep === 5 && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-4">
                      Upload your resume (PDF, DOCX, or TXT - max 5MB)
                    </label>
                    <DropzoneArea
                      onChange={handleDropzoneFiles}
                      disabled={resumeUploading}
                      showFileNames
                      maxFileSize={5 * 1024 * 1024}
                      acceptedFiles={["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "text/plain"]}
                      className="border-2 border-dashed border-gray-300 dark:border-gray-600 rounded-lg p-8 text-center hover:border-primary-500 transition-colors"
                    >
                      <Upload className="mx-auto h-12 w-12 text-gray-400 mb-4" />
                      <p className="text-gray-600 dark:text-gray-400">
                        Drag & drop your resume here, or click to browse
                      </p>
                      <p className="text-sm text-gray-500 dark:text-gray-500 mt-1">
                        PDF, DOCX, or TXT • Max 5MB
                      </p>
                    </DropzoneArea>

                    {resumeUploading && (
                      <div className="mt-4 text-center">
                        <div className="inline-flex items-center gap-2 text-primary-600 dark:text-primary-400">
                          <div className="animate-spin rounded-full h-5 w-5 border-2 border-primary-500 border-t-transparent" />
                          Processing resume...
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>

              {/* Navigation */}
              <div className="flex justify-between pt-4 border-t border-gray-200 dark:border-gray-700">
                <Button
                  type="button"
                  variant="outline"
                  onClick={handleBack}
                  disabled={currentStep === 0}
                >
                  <ChevronLeft className="mr-2 h-4 w-4" />
                  Back
                </Button>
                <div className="flex gap-3">
                  {currentStep < STEPS.length - 1 ? (
                    <Button type="button" onClick={handleNext}>
                      Next
                      <ChevronRight className="ml-2 h-4 w-4" />
                    </Button>
                  ) : (
                    <Button type="submit" loading={updateProfileMutation.isPending}>
                      <Save className="mr-2 h-4 w-4" />
                      Complete Profile
                    </Button>
                  )}
                </div>
              </div>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}