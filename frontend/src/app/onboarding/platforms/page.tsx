"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { ArrowRight, Instagram } from "lucide-react";

const PLATFORMS = [
  { id: "instagram", name: "Instagram", icon: Instagram },
  { id: "tiktok", name: "TikTok", icon: null },
  { id: "linkedin", name: "LinkedIn", icon: null },
  { id: "threads", name: "Threads", icon: null },
  { id: "twitter", name: "Twitter / X", icon: null },
  { id: "youtube", name: "YouTube", icon: null },
];

export default function PlatformsPage() {
  const router = useRouter();
  const [selectedPlatforms, setSelectedPlatforms] = useState<string[]>(["instagram"]);
  const [feedInfo, setFeedInfo] = useState<{ feed_title: string } | null>(null);

  useEffect(() => {
    // Get discovered feed info from session storage
    const stored = sessionStorage.getItem("discoveredFeed");
    if (stored) {
      setFeedInfo(JSON.parse(stored));
    } else {
      // No feed info, redirect back to home
      router.push("/");
    }
  }, [router]);

  const togglePlatform = (platformId: string) => {
    setSelectedPlatforms((prev) =>
      prev.includes(platformId)
        ? prev.filter((id) => id !== platformId)
        : [...prev, platformId]
    );
  };

  const handleContinue = () => {
    // Store selected platforms
    sessionStorage.setItem("selectedPlatforms", JSON.stringify(selectedPlatforms));
    router.push("/dashboard");
  };

  const handleSkip = () => {
    // Skip platform selection
    sessionStorage.setItem("selectedPlatforms", JSON.stringify([]));
    router.push("/dashboard");
  };

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* Header */}
      <header className="border-b border-border/40">
        <div className="container mx-auto px-4 py-4">
          <span className="font-semibold text-lg">Postscriptor</span>
        </div>
      </header>

      {/* Main - Centered */}
      <main className="flex-1 flex items-center justify-center p-6">
        <div className="w-full max-w-md space-y-6">
          <div className="text-center space-y-2">
            <h1 className="text-3xl font-bold tracking-tight">
              Connect your platforms
            </h1>
            <p className="text-muted-foreground">
              Select where you want to publish your carousels
            </p>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">
                {feedInfo?.feed_title || "Your Newsletter"}
              </CardTitle>
              <CardDescription>
                Select the platforms you want to post to
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-3">
                {PLATFORMS.map((platform) => (
                  <label
                    key={platform.id}
                    className={`flex items-center gap-3 p-3 rounded-lg border cursor-pointer transition-colors ${
                      selectedPlatforms.includes(platform.id)
                        ? "border-primary bg-primary/5"
                        : "border-border hover:border-primary/50"
                    }`}
                  >
                    <Checkbox
                      checked={selectedPlatforms.includes(platform.id)}
                      onCheckedChange={() => togglePlatform(platform.id)}
                    />
                    <span className="text-sm font-medium">{platform.name}</span>
                  </label>
                ))}
              </div>

              <div className="pt-4 space-y-3">
                <Button
                  onClick={handleContinue}
                  className="w-full"
                  size="lg"
                >
                  Continue
                  <ArrowRight className="ml-2 h-4 w-4" />
                </Button>
                <Button
                  onClick={handleSkip}
                  variant="ghost"
                  className="w-full"
                >
                  Skip for now
                </Button>
              </div>
            </CardContent>
          </Card>

          <p className="text-xs text-muted-foreground text-center">
            You can always connect more platforms later in settings
          </p>
        </div>
      </main>
    </div>
  );
}
