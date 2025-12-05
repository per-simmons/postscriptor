"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { ChevronLeft, ChevronRight, Copy, Check, Loader2, Home, FileText, ChevronRight as ArrowRight, LogOut } from "lucide-react";
import { api, Pivot5Post, Pivot5Slide, SocialPost, VideoJobStatusResponse, HistoryPost } from "@/lib/api";
import { useAuth } from "@/contexts/auth-context";
import { useRouter } from "next/navigation";

// Platform icons as SVG components
const XIcon = () => (
  <svg viewBox="0 0 24 24" className="w-8 h-8" fill="currentColor">
    <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
  </svg>
);

const FacebookIcon = () => (
  <svg viewBox="0 0 24 24" className="w-8 h-8" fill="#1877F2">
    <path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z" />
  </svg>
);

const LinkedInIcon = () => (
  <svg viewBox="0 0 24 24" className="w-8 h-8" fill="#0A66C2">
    <path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z" />
  </svg>
);

const InstagramIcon = ({ size = "w-8 h-8" }: { size?: string }) => (
  <svg viewBox="0 0 24 24" className={size}>
    <defs>
      <linearGradient id="instagram-gradient" x1="0%" y1="100%" x2="100%" y2="0%">
        <stop offset="0%" stopColor="#FFDC80" />
        <stop offset="25%" stopColor="#F77737" />
        <stop offset="50%" stopColor="#E1306C" />
        <stop offset="75%" stopColor="#C13584" />
        <stop offset="100%" stopColor="#833AB4" />
      </linearGradient>
    </defs>
    <path fill="url(#instagram-gradient)" d="M12 0C8.74 0 8.333.015 7.053.072 5.775.132 4.905.333 4.14.63c-.789.306-1.459.717-2.126 1.384S.935 3.35.63 4.14C.333 4.905.131 5.775.072 7.053.012 8.333 0 8.74 0 12s.015 3.667.072 4.947c.06 1.277.261 2.148.558 2.913.306.788.717 1.459 1.384 2.126.667.666 1.336 1.079 2.126 1.384.766.296 1.636.499 2.913.558C8.333 23.988 8.74 24 12 24s3.667-.015 4.947-.072c1.277-.06 2.148-.262 2.913-.558.788-.306 1.459-.718 2.126-1.384.666-.667 1.079-1.335 1.384-2.126.296-.765.499-1.636.558-2.913.06-1.28.072-1.687.072-4.947s-.015-3.667-.072-4.947c-.06-1.277-.262-2.149-.558-2.913-.306-.789-.718-1.459-1.384-2.126C21.319 1.347 20.651.935 19.86.63c-.765-.297-1.636-.499-2.913-.558C15.667.012 15.26 0 12 0zm0 2.16c3.203 0 3.585.016 4.85.071 1.17.055 1.805.249 2.227.415.562.217.96.477 1.382.896.419.42.679.819.896 1.381.164.422.36 1.057.413 2.227.057 1.266.07 1.646.07 4.85s-.015 3.585-.074 4.85c-.061 1.17-.256 1.805-.421 2.227-.224.562-.479.96-.899 1.382-.419.419-.824.679-1.38.896-.42.164-1.065.36-2.235.413-1.274.057-1.649.07-4.859.07-3.211 0-3.586-.015-4.859-.074-1.171-.061-1.816-.256-2.236-.421-.569-.224-.96-.479-1.379-.899-.421-.419-.69-.824-.9-1.38-.165-.42-.359-1.065-.42-2.235-.045-1.26-.061-1.649-.061-4.844 0-3.196.016-3.586.061-4.861.061-1.17.255-1.814.42-2.234.21-.57.479-.96.9-1.381.419-.419.81-.689 1.379-.898.42-.166 1.051-.361 2.221-.421 1.275-.045 1.65-.06 4.859-.06l.045.03zm0 3.678c-3.405 0-6.162 2.76-6.162 6.162 0 3.405 2.76 6.162 6.162 6.162 3.405 0 6.162-2.76 6.162-6.162 0-3.405-2.76-6.162-6.162-6.162zM12 16c-2.21 0-4-1.79-4-4s1.79-4 4-4 4 1.79 4 4-1.79 4-4 4zm7.846-10.405c0 .795-.646 1.44-1.44 1.44-.795 0-1.44-.646-1.44-1.44 0-.794.646-1.439 1.44-1.439.793-.001 1.44.645 1.44 1.439z" />
  </svg>
);

// Small icon versions for Recent Posts
const FacebookIconSmall = () => (
  <svg viewBox="0 0 24 24" className="w-4 h-4" fill="#1877F2">
    <path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z" />
  </svg>
);

const LinkedInIconSmall = () => (
  <svg viewBox="0 0 24 24" className="w-4 h-4" fill="#0A66C2">
    <path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z" />
  </svg>
);

const InstagramIconSmall = () => (
  <svg viewBox="0 0 24 24" className="w-4 h-4">
    <defs>
      <linearGradient id="instagram-gradient-small" x1="0%" y1="100%" x2="100%" y2="0%">
        <stop offset="0%" stopColor="#FFDC80" />
        <stop offset="25%" stopColor="#F77737" />
        <stop offset="50%" stopColor="#E1306C" />
        <stop offset="75%" stopColor="#C13584" />
        <stop offset="100%" stopColor="#833AB4" />
      </linearGradient>
    </defs>
    <path fill="url(#instagram-gradient-small)" d="M12 0C8.74 0 8.333.015 7.053.072 5.775.132 4.905.333 4.14.63c-.789.306-1.459.717-2.126 1.384S.935 3.35.63 4.14C.333 4.905.131 5.775.072 7.053.012 8.333 0 8.74 0 12s.015 3.667.072 4.947c.06 1.277.261 2.148.558 2.913.306.788.717 1.459 1.384 2.126.667.666 1.336 1.079 2.126 1.384.766.296 1.636.499 2.913.558C8.333 23.988 8.74 24 12 24s3.667-.015 4.947-.072c1.277-.06 2.148-.262 2.913-.558.788-.306 1.459-.718 2.126-1.384.666-.667 1.079-1.335 1.384-2.126.296-.765.499-1.636.558-2.913.06-1.28.072-1.687.072-4.947s-.015-3.667-.072-4.947c-.06-1.277-.262-2.149-.558-2.913-.306-.789-.718-1.459-1.384-2.126C21.319 1.347 20.651.935 19.86.63c-.765-.297-1.636-.499-2.913-.558C15.667.012 15.26 0 12 0zm0 2.16c3.203 0 3.585.016 4.85.071 1.17.055 1.805.249 2.227.415.562.217.96.477 1.382.896.419.42.679.819.896 1.381.164.422.36 1.057.413 2.227.057 1.266.07 1.646.07 4.85s-.015 3.585-.074 4.85c-.061 1.17-.256 1.805-.421 2.227-.224.562-.479.96-.899 1.382-.419.419-.824.679-1.38.896-.42.164-1.065.36-2.235.413-1.274.057-1.649.07-4.859.07-3.211 0-3.586-.015-4.859-.074-1.171-.061-1.816-.256-2.236-.421-.569-.224-.96-.479-1.379-.899-.421-.419-.69-.824-.9-1.38-.165-.42-.359-1.065-.42-2.235-.045-1.26-.061-1.649-.061-4.844 0-3.196.016-3.586.061-4.861.061-1.17.255-1.814.42-2.234.21-.57.479-.96.9-1.381.419-.419.81-.689 1.379-.898.42-.166 1.051-.361 2.221-.421 1.275-.045 1.65-.06 4.859-.06l.045.03zm0 3.678c-3.405 0-6.162 2.76-6.162 6.162 0 3.405 2.76 6.162 6.162 6.162 3.405 0 6.162-2.76 6.162-6.162 0-3.405-2.76-6.162-6.162-6.162zM12 16c-2.21 0-4-1.79-4-4s1.79-4 4-4 4 1.79 4 4-1.79 4-4 4zm7.846-10.405c0 .795-.646 1.44-1.44 1.44-.795 0-1.44-.646-1.44-1.44 0-.794.646-1.439 1.44-1.439.793-.001 1.44.645 1.44 1.439z" />
  </svg>
);

// Twitter/X small icon
const XIconSmall = () => (
  <svg viewBox="0 0 24 24" className="w-4 h-4" fill="currentColor">
    <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
  </svg>
);

// TikTok small icon
const TikTokIconSmall = () => (
  <svg viewBox="0 0 24 24" className="w-4 h-4" fill="currentColor">
    <path d="M19.59 6.69a4.83 4.83 0 0 1-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 0 1-5.2 1.74 2.89 2.89 0 0 1 2.31-4.64 2.93 2.93 0 0 1 .88.13V9.4a6.84 6.84 0 0 0-1-.05A6.33 6.33 0 0 0 5 20.1a6.34 6.34 0 0 0 10.86-4.43v-7a8.16 8.16 0 0 0 4.77 1.52v-3.4a4.85 4.85 0 0 1-1-.1z" />
  </svg>
);

// YouTube small icon
const YouTubeIconSmall = () => (
  <svg viewBox="0 0 24 24" className="w-4 h-4" fill="#FF0000">
    <path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z" />
  </svg>
);

// Combined Instagram + Facebook icon for platform card
const InstagramFacebookIcon = () => (
  <div className="flex items-center gap-1">
    <InstagramIcon size="w-6 h-6" />
    <span className="text-muted-foreground text-lg">+</span>
    <svg viewBox="0 0 24 24" className="w-6 h-6" fill="#1877F2">
      <path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z" />
    </svg>
  </div>
);

// TikTok icon
const TikTokIcon = ({ size = "w-6 h-6" }: { size?: string }) => (
  <svg viewBox="0 0 24 24" className={size} fill="currentColor">
    <path d="M19.59 6.69a4.83 4.83 0 0 1-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 0 1-5.2 1.74 2.89 2.89 0 0 1 2.31-4.64 2.93 2.93 0 0 1 .88.13V9.4a6.84 6.84 0 0 0-1-.05A6.33 6.33 0 0 0 5 20.1a6.34 6.34 0 0 0 10.86-4.43v-7a8.16 8.16 0 0 0 4.77 1.52v-3.4a4.85 4.85 0 0 1-1-.1z" />
  </svg>
);

// YouTube icon
const YouTubeIcon = ({ size = "w-6 h-6" }: { size?: string }) => (
  <svg viewBox="0 0 24 24" className={size} fill="#FF0000">
    <path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z" />
  </svg>
);

// Video platforms combined icon
const VideoPlatformsIcon = () => (
  <div className="flex items-center gap-2">
    <TikTokIcon size="w-5 h-5" />
    <InstagramIcon size="w-5 h-5" />
    <YouTubeIcon size="w-5 h-5" />
  </div>
);

// Status messages for Pivot 5 carousel generation (takes 60-90 seconds)
const STATUS_MESSAGES = [
  { threshold: 0, message: "Fetching stories from Airtable..." },
  { threshold: 15, message: "Resizing images with Gemini..." },
  { threshold: 35, message: "Generating title slide..." },
  { threshold: 50, message: "Creating story slides (1/5)..." },
  { threshold: 60, message: "Creating story slides (3/5)..." },
  { threshold: 75, message: "Creating story slides (5/5)..." },
  { threshold: 85, message: "Generating caption..." },
  { threshold: 95, message: "Finalizing carousel..." },
  { threshold: 100, message: "Your carousel is ready!" },
];

// Twitter/X thread generation status messages (takes 60-90 seconds with rate limiting)
const TWITTER_STATUS_MESSAGES = [
  { threshold: 0, message: "Fetching stories from Airtable..." },
  { threshold: 10, message: "Generating infographic (1/5)..." },
  { threshold: 25, message: "Generating infographic (2/5)..." },
  { threshold: 40, message: "Generating infographic (3/5)..." },
  { threshold: 55, message: "Generating infographic (4/5)..." },
  { threshold: 70, message: "Generating infographic (5/5)..." },
  { threshold: 80, message: "Creating engagement questions..." },
  { threshold: 90, message: "Building 5-tweet threads..." },
  { threshold: 95, message: "Finalizing threads..." },
  { threshold: 100, message: "Your Twitter threads are ready!" },
];

// Video generation status messages (takes 15-20 minutes)
const VIDEO_STATUS_MESSAGES: Record<string, string> = {
  "pending": "Starting video generation...",
  "fetching_stories": "Fetching stories from Airtable...",
  "generating_cover": "Generating cover SVG...",
  "processing_images": "Processing story images with Gemini...",
  "animating_clips": "Animating clips with Kling 2.5...",
  "stitching_videos": "Stitching videos together...",
  "adding_music": "Adding background music...",
  "completed": "Video ready!",
  "failed": "Generation failed",
};

type Tab = "home" | "logs";
type GenerationState = "idle" | "generating" | "complete" | "viewing";

interface PlatformConfig {
  id: string;
  name: string;
  icon: React.ReactNode;
  description: string;
}

const PLATFORMS: PlatformConfig[] = [
  { id: "instagram", name: "Instagram + Facebook", icon: <InstagramFacebookIcon />, description: "Carousel post (both platforms)" },
  { id: "linkedin", name: "LinkedIn", icon: <LinkedInIcon />, description: "Professional carousel" },
  { id: "twitter", name: "Twitter/X", icon: <XIcon />, description: "Thread-style post" },
];

interface LogEntry {
  timestamp: string;
  level: "INFO" | "SUCCESS" | "ERROR" | "WARNING";
  message: string;
  platform?: string;
}

export default function Pivot5Page() {
  const { tenant, logout } = useAuth();
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<Tab>("home");
  const [generatingPlatform, setGeneratingPlatform] = useState<string | null>(null);
  const [generationState, setGenerationState] = useState<GenerationState>("idle");
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [post, setPost] = useState<Pivot5Post | null>(null);
  const [recentPosts, setRecentPosts] = useState<HistoryPost[]>([]);
  const [copied, setCopied] = useState(false);
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const progressIntervalRef = useRef<NodeJS.Timeout | null>(null);

  const handleSignOut = () => {
    logout();
    router.push("/login");
  };

  // Video generation state
  const [isVideoGenerating, setIsVideoGenerating] = useState(false);
  const [videoJobId, setVideoJobId] = useState<string | null>(null);
  const [videoJobStatus, setVideoJobStatus] = useState<VideoJobStatusResponse | null>(null);
  const [videoError, setVideoError] = useState<string | null>(null);

  // Load recent posts from Ayrshare history
  const loadRecentPosts = useCallback(async () => {
    try {
      const result = await api.getPostHistory(3);
      setRecentPosts(result.posts || []);
    } catch (err) {
      console.error("Failed to load post history:", err);
    }
  }, []);

  useEffect(() => {
    loadRecentPosts();
  }, [loadRecentPosts]);

  // Cleanup interval on unmount
  useEffect(() => {
    return () => {
      if (progressIntervalRef.current) {
        clearInterval(progressIntervalRef.current);
      }
    };
  }, []);

  // Poll video job status while generating
  useEffect(() => {
    if (!videoJobId || !isVideoGenerating) return;

    const pollInterval = setInterval(async () => {
      try {
        const status = await api.getVideoJobStatus(videoJobId);
        setVideoJobStatus(status);

        if (status.job.status === "completed" || status.job.status === "failed") {
          setIsVideoGenerating(false);
          clearInterval(pollInterval);
          if (status.job.status === "completed") {
            addLog("SUCCESS", "Video generated successfully!", "video");
          } else if (status.job.error_message) {
            setVideoError(status.job.error_message);
            addLog("ERROR", status.job.error_message, "video");
          }
        }
      } catch (err) {
        console.error("Failed to poll video job status:", err);
      }
    }, 5000); // Poll every 5 seconds

    return () => clearInterval(pollInterval);
  }, [videoJobId, isVideoGenerating]);

  const addLog = (level: LogEntry["level"], message: string, platform?: string) => {
    const entry: LogEntry = {
      timestamp: new Date().toISOString(),
      level,
      message,
      platform,
    };
    setLogs(prev => [entry, ...prev]);
  };

  const getStatusMessage = (currentProgress: number, platform?: string | null): string => {
    // Use Twitter-specific messages for Twitter platform
    const messages = platform === "twitter" ? TWITTER_STATUS_MESSAGES : STATUS_MESSAGES;
    for (let i = messages.length - 1; i >= 0; i--) {
      if (currentProgress >= messages[i].threshold) {
        return messages[i].message;
      }
    }
    return messages[0].message;
  };

  const handleGenerate = async (platform: string) => {
    setGeneratingPlatform(platform);
    setGenerationState("generating");
    setProgress(0);
    setError(null);

    addLog("INFO", `Starting generation for ${platform}...`, platform);

    // Simulate progress while API call runs (generation takes 60-90s)
    progressIntervalRef.current = setInterval(() => {
      setProgress(p => Math.min(p + 1, 95));
    }, 1000);

    try {
      // Route Twitter to dedicated endpoint, other platforms use generic carousel endpoint
      const result = platform === "twitter"
        ? await api.generateTwitterPosts()
        : await api.generatePivot5Post(platform);

      if (progressIntervalRef.current) {
        clearInterval(progressIntervalRef.current);
      }

      if (result.success && result.social_post_id) {
        // Fetch the full post to get slides and caption
        const fullPost = await api.getPivot5Post(result.social_post_id);
        setPost(fullPost);
        setProgress(100);
        setGenerationState("complete");
        addLog("SUCCESS", `Post generated successfully for ${platform}!`, platform);
        // Reload recent posts
        loadRecentPosts();
      } else {
        setError(result.error || result.message || "Failed to generate carousel");
        setGenerationState("idle");
        setProgress(0);
        setGeneratingPlatform(null);
        addLog("ERROR", result.error || "Generation failed", platform);
      }
    } catch (err) {
      if (progressIntervalRef.current) {
        clearInterval(progressIntervalRef.current);
      }

      const errorMessage = err instanceof Error && err.name === "AbortError"
        ? "Request timed out. Please try again."
        : (err instanceof Error ? err.message : "Failed to generate carousel");

      setError(errorMessage);
      setGenerationState("idle");
      setProgress(0);
      setGeneratingPlatform(null);
      addLog("ERROR", errorMessage, platform);
    }
  };

  const handleView = () => {
    setGenerationState("viewing");
  };

  const handleGenerateAnother = () => {
    setGenerationState("idle");
    setProgress(0);
    setPost(null);
    setGeneratingPlatform(null);
  };

  const handleCopyCaption = async () => {
    if (post?.base_caption) {
      await navigator.clipboard.writeText(post.base_caption);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleGenerateVideo = async () => {
    setVideoError(null);
    setIsVideoGenerating(true);
    setVideoJobStatus(null);
    addLog("INFO", "Starting video generation...", "video");

    try {
      const response = await api.generateVideo();
      setVideoJobId(response.job_id);
      addLog("INFO", `Video job ${response.job_id} queued`, "video");
    } catch (err) {
      setVideoError(err instanceof Error ? err.message : "Video generation failed");
      setIsVideoGenerating(false);
      addLog("ERROR", err instanceof Error ? err.message : "Video generation failed", "video");
    }
  };

  const clearLogs = () => setLogs([]);

  const getLogLevelColor = (level: LogEntry["level"]) => {
    switch (level) {
      case "INFO": return "text-blue-500";
      case "SUCCESS": return "text-green-500";
      case "ERROR": return "text-red-500";
      case "WARNING": return "text-yellow-500";
      default: return "text-muted-foreground";
    }
  };

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* Header with Tabs */}
      <header className="border-b border-border/40">
        <div className="container mx-auto px-4 py-4 flex justify-between items-center">
          <div className="flex items-center gap-6">
            <span className="font-semibold text-lg">Pivot 5</span>

            {/* Tab Navigation */}
            <nav className="flex gap-1">
              <button
                onClick={() => setActiveTab("home")}
                className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                  activeTab === "home"
                    ? "bg-muted text-foreground"
                    : "text-muted-foreground hover:text-foreground hover:bg-muted"
                }`}
              >
                <Home className="h-4 w-4" />
                Home
              </button>
              <button
                onClick={() => setActiveTab("logs")}
                className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                  activeTab === "logs"
                    ? "bg-muted text-foreground"
                    : "text-muted-foreground hover:text-foreground hover:bg-muted"
                }`}
              >
                <FileText className="h-4 w-4" />
                Logs
                {logs.length > 0 && (
                  <span className="ml-1 px-1.5 py-0.5 text-xs rounded-full bg-muted-foreground/20">
                    {logs.length}
                  </span>
                )}
              </button>
            </nav>
          </div>

          <div className="flex items-center gap-4">
            {tenant && (
              <span className="text-sm text-muted-foreground">
                {tenant.display_name || tenant.name}
              </span>
            )}
            <Button
              variant="ghost"
              size="sm"
              onClick={handleSignOut}
              className="gap-2 text-muted-foreground hover:text-foreground"
            >
              <LogOut className="h-4 w-4" />
              Sign Out
            </Button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 p-6">
        <div className="container mx-auto max-w-6xl space-y-8">
          {activeTab === "home" ? (
            <>
              {/* Generation in Progress */}
              {generationState !== "idle" && (
                <Card className="border-2 border-primary/20">
                  <CardHeader className="text-center">
                    <CardTitle>
                      {generationState === "generating"
                        ? `Generating for ${generatingPlatform}`
                        : "Generation Complete"}
                    </CardTitle>
                    <CardDescription>
                      {generationState === "generating"
                        ? "This typically takes 60-90 seconds"
                        : "Your post is ready for review"}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="flex flex-col items-center space-y-4">
                    {/* Generating State */}
                    {generationState === "generating" && (
                      <div className="w-full max-w-md space-y-4">
                        <div className="w-full bg-muted rounded-full h-3">
                          <div
                            className="bg-primary h-3 rounded-full transition-all duration-300 ease-out"
                            style={{ width: `${progress}%` }}
                          />
                        </div>
                        <div className="flex justify-between text-sm text-muted-foreground">
                          <span className="flex items-center gap-2">
                            <Loader2 className="h-4 w-4 animate-spin" />
                            {getStatusMessage(progress, generatingPlatform)}
                          </span>
                          <span>{Math.round(progress)}%</span>
                        </div>
                      </div>
                    )}

                    {/* Complete State */}
                    {generationState === "complete" && (
                      <div className="text-center space-y-4">
                        <div className="w-full max-w-md bg-muted rounded-full h-3 mx-auto">
                          <div className="bg-green-500 h-3 rounded-full" style={{ width: "100%" }} />
                        </div>
                        <p className="text-lg font-medium text-green-600">
                          Your {generatingPlatform} post is ready!
                        </p>
                        <Button onClick={handleView} size="lg" className="px-8">
                          View Post
                        </Button>
                      </div>
                    )}

                    {/* Viewing State */}
                    {generationState === "viewing" && (
                      <Button onClick={handleGenerateAnother} variant="outline" size="lg" className="px-8">
                        Generate Another
                      </Button>
                    )}
                  </CardContent>
                </Card>
              )}

              {/* Platform Cards - Only show when idle */}
              {generationState === "idle" && (
                <>
                  <div>
                    <h2 className="text-lg font-semibold mb-4">Generate for Platform</h2>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                      {PLATFORMS.map((platform) => (
                        <Card
                          key={platform.id}
                          className="hover:border-primary/50 transition-colors"
                        >
                          <CardContent className="pt-6 flex flex-col items-center text-center space-y-4">
                            <div className="p-3 rounded-lg bg-muted">
                              {platform.icon}
                            </div>
                            <div>
                              <h3 className="font-semibold">{platform.name}</h3>
                              <p className="text-xs text-muted-foreground">{platform.description}</p>
                            </div>
                            <Button
                              onClick={() => handleGenerate(platform.id)}
                              className="w-full"
                              size="sm"
                            >
                              Generate Now
                            </Button>
                          </CardContent>
                        </Card>
                      ))}
                    </div>
                    {error && (
                      <p className="text-sm text-destructive text-center mt-4">{error}</p>
                    )}

                    {/* Video Generation Card - Full Width, same section */}
                    <Card className="hover:border-primary/50 transition-colors mt-4">
                      <CardContent className="pt-6">
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-4">
                            <div className="p-3 rounded-lg bg-muted">
                              <VideoPlatformsIcon />
                            </div>
                            <div>
                              <h3 className="font-semibold">TikTok + Instagram Reels + YouTube Shorts</h3>
                              <p className="text-sm text-muted-foreground">
                                Generate a short-form video from today&apos;s news stories
                              </p>
                            </div>
                          </div>

                          {isVideoGenerating ? (
                            <div className="flex items-center gap-4">
                              <div className="text-right">
                                <p className="text-sm font-medium">
                                  {videoJobStatus?.job.current_step
                                    ? VIDEO_STATUS_MESSAGES[videoJobStatus.job.current_step] || videoJobStatus.job.current_step
                                    : "Starting..."}
                                </p>
                                <p className="text-xs text-muted-foreground">
                                  {videoJobStatus?.job.progress_percent || 0}% complete
                                </p>
                              </div>
                              <div className="w-32 bg-muted rounded-full h-2">
                                <div
                                  className="bg-primary h-2 rounded-full transition-all duration-300"
                                  style={{ width: `${videoJobStatus?.job.progress_percent || 0}%` }}
                                />
                              </div>
                              <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
                            </div>
                          ) : videoJobStatus?.job.status === "completed" && videoJobStatus.video_post ? (
                            <div className="flex items-center gap-4">
                              <a
                                href={videoJobStatus.video_post.video_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-sm text-primary hover:underline"
                              >
                                View Video
                              </a>
                              <Button onClick={handleGenerateVideo} size="sm">
                                Generate Another
                              </Button>
                            </div>
                          ) : (
                            <Button onClick={handleGenerateVideo} size="sm">
                              Generate Now
                            </Button>
                          )}
                        </div>

                        {videoError && (
                          <p className="text-sm text-destructive mt-4">{videoError}</p>
                        )}
                      </CardContent>
                    </Card>
                  </div>

                  {/* Recent Posts Section */}
                  {recentPosts.length > 0 && (
                    <div>
                      <div className="flex justify-between items-center mb-4">
                        <h2 className="text-lg font-semibold">Recent Posts</h2>
                        <Link href="/pivot5/history">
                          <Button variant="ghost" size="sm" className="gap-1">
                            Show All <ArrowRight className="h-4 w-4" />
                          </Button>
                        </Link>
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                        {recentPosts.map((post) => (
                          <HistoryPostCard key={post.id} post={post} />
                        ))}
                      </div>
                    </div>
                  )}
                </>
              )}

              {/* Carousel Preview - Show when viewing */}
              {generationState === "viewing" && post && (
                <div className="space-y-6">
                  <Card>
                    <CardHeader>
                      <CardTitle>Carousel Slides ({post.base_slides?.length || 0})</CardTitle>
                      <CardDescription>Click on a slide to view larger</CardDescription>
                    </CardHeader>
                    <CardContent>
                      <SlideGrid slides={post.base_slides || []} />
                    </CardContent>
                  </Card>

                  <Card>
                    <CardHeader className="flex flex-row items-center justify-between">
                      <div>
                        <CardTitle>Caption</CardTitle>
                        <CardDescription>Generated for {generatingPlatform}</CardDescription>
                      </div>
                      <Button variant="outline" size="sm" onClick={handleCopyCaption} className="gap-2">
                        {copied ? (
                          <><Check className="h-4 w-4" />Copied!</>
                        ) : (
                          <><Copy className="h-4 w-4" />Copy</>
                        )}
                      </Button>
                    </CardHeader>
                    <CardContent>
                      <div className="bg-muted/50 rounded-lg p-4 max-h-96 overflow-y-auto">
                        <pre className="whitespace-pre-wrap text-sm font-sans">
                          {post.base_caption || "No caption generated"}
                        </pre>
                      </div>
                    </CardContent>
                  </Card>
                </div>
              )}
            </>
          ) : (
            /* Logs Tab */
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <div>
                  <CardTitle>Session Logs</CardTitle>
                  <CardDescription>View generation activity for this session</CardDescription>
                </div>
                <div className="flex gap-2">
                  <Link href="/pivot5/logs">
                    <Button variant="outline" size="sm" className="gap-1">
                      Full History <ArrowRight className="h-4 w-4" />
                    </Button>
                  </Link>
                  <Button variant="outline" size="sm" onClick={clearLogs}>
                    Clear
                  </Button>
                </div>
              </CardHeader>
              <CardContent>
                {logs.length === 0 ? (
                  <div className="text-center py-12 text-muted-foreground">
                    <FileText className="h-12 w-12 mx-auto mb-4 opacity-50" />
                    <p>No logs yet. Generate a post to see execution logs.</p>
                  </div>
                ) : (
                  <div className="space-y-2 max-h-[600px] overflow-y-auto font-mono text-sm">
                    {logs.map((log, index) => (
                      <div
                        key={index}
                        className="flex items-start gap-3 p-2 rounded hover:bg-muted/50"
                      >
                        <span className="text-xs text-muted-foreground whitespace-nowrap">
                          {new Date(log.timestamp).toLocaleTimeString()}
                        </span>
                        <span className={`text-xs font-semibold ${getLogLevelColor(log.level)}`}>
                          [{log.level}]
                        </span>
                        {log.platform && (
                          <span className="text-xs px-1.5 py-0.5 rounded bg-muted">
                            {log.platform}
                          </span>
                        )}
                        <span className="flex-1">{log.message}</span>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          )}
        </div>
      </main>
    </div>
  );
}

interface HistoryPostCardProps {
  post: HistoryPost;
}

// Helper to get platform icon component for a platform name
function getPlatformIconSmall(platform: string) {
  switch (platform.toLowerCase()) {
    case "instagram":
      return <InstagramIconSmall key={platform} />;
    case "facebook":
      return <FacebookIconSmall key={platform} />;
    case "linkedin":
      return <LinkedInIconSmall key={platform} />;
    case "twitter":
    case "x":
      return <XIconSmall key={platform} />;
    case "tiktok":
      return <TikTokIconSmall key={platform} />;
    case "youtube":
      return <YouTubeIconSmall key={platform} />;
    default:
      return null;
  }
}

// Get the first available permalink from a history post
function getPostPermalink(post: HistoryPost): string | null {
  if (!post.permalinks || Object.keys(post.permalinks).length === 0) {
    return null;
  }
  // Return the first available permalink
  return Object.values(post.permalinks)[0] || null;
}

function HistoryPostCard({ post }: HistoryPostCardProps) {
  const createdAt = post.created_at ? new Date(post.created_at) : null;
  const permalink = getPostPermalink(post);

  const cardContent = (
    <Card className="overflow-hidden hover:border-primary/50 transition-colors cursor-pointer">
      <div className="aspect-[4/5] bg-muted relative">
        {post.cover_image ? (
          <img
            src={post.cover_image}
            alt="Post thumbnail"
            className="w-full h-full object-cover"
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center text-muted-foreground">
            No image
          </div>
        )}
      </div>
      <CardContent className="p-3">
        <div className="flex justify-between items-center">
          <span className="text-sm text-muted-foreground">
            {createdAt
              ? createdAt.toLocaleDateString("en-US", { month: "short", day: "numeric" })
              : "Unknown date"}
          </span>
          <div className="flex gap-1.5 items-center">
            {post.platforms.map((platform) => getPlatformIconSmall(platform))}
          </div>
        </div>
      </CardContent>
    </Card>
  );

  // Wrap in link if we have a permalink
  if (permalink) {
    return (
      <a href={permalink} target="_blank" rel="noopener noreferrer">
        {cardContent}
      </a>
    );
  }

  return cardContent;
}

interface SlideGridProps {
  slides: Pivot5Slide[];
}

function SlideGrid({ slides }: SlideGridProps) {
  const [selectedSlide, setSelectedSlide] = useState<number | null>(null);

  // Sort slides by slide_index
  const sortedSlides = [...slides].sort((a, b) => a.slide_index - b.slide_index);

  if (sortedSlides.length === 0) {
    return (
      <div className="text-center py-8 text-muted-foreground">
        No slides available
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Grid View */}
      <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
        {sortedSlides.map((slide, index) => (
          <button
            key={slide.slide_index}
            onClick={() => setSelectedSlide(index)}
            className={`relative aspect-[4/5] rounded-lg overflow-hidden border-2 transition-all hover:border-primary ${
              selectedSlide === index ? "border-primary ring-2 ring-primary/20" : "border-border"
            }`}
          >
            {slide.image_url ? (
              <img
                src={slide.image_url}
                alt={slide.headline || `Slide ${slide.slide_index + 1}`}
                className="w-full h-full object-cover"
              />
            ) : (
              <div className="w-full h-full bg-gradient-to-br from-primary/10 to-primary/5 flex items-center justify-center">
                <span className="text-muted-foreground text-sm">No image</span>
              </div>
            )}
            {/* Slide Label */}
            <div className="absolute top-2 left-2 px-2 py-1 bg-black/60 rounded text-white text-xs">
              {slide.type === "title" ? "Title" : `Story ${slide.slide_index}`}
            </div>
          </button>
        ))}
      </div>

      {/* Selected Slide Detail */}
      {selectedSlide !== null && sortedSlides[selectedSlide] && (
        <Card className="mt-4">
          <CardContent className="pt-6">
            <div className="grid md:grid-cols-2 gap-6">
              {/* Large Image */}
              <div className="aspect-[4/5] rounded-lg overflow-hidden bg-muted">
                {sortedSlides[selectedSlide].image_url ? (
                  <img
                    src={sortedSlides[selectedSlide].image_url}
                    alt={sortedSlides[selectedSlide].headline || "Slide"}
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <div className="w-full h-full flex items-center justify-center text-muted-foreground">
                    No image
                  </div>
                )}
              </div>

              {/* Slide Info */}
              <div className="space-y-4">
                <div>
                  <label className="text-sm font-medium text-muted-foreground">Type</label>
                  <p className="text-lg font-semibold capitalize">
                    {sortedSlides[selectedSlide].type === "title" ? "Title Slide" : "Story Slide"}
                  </p>
                </div>

                {sortedSlides[selectedSlide].headline && (
                  <div>
                    <label className="text-sm font-medium text-muted-foreground">Headline</label>
                    <p className="text-sm mt-1">
                      {sortedSlides[selectedSlide].headline}
                    </p>
                  </div>
                )}

                <div>
                  <label className="text-sm font-medium text-muted-foreground">Position</label>
                  <p className="text-sm">
                    Slide {selectedSlide + 1} of {sortedSlides.length}
                  </p>
                </div>

                {/* Navigation */}
                <div className="flex items-center gap-4 pt-4">
                  <Button
                    variant="outline"
                    size="icon"
                    onClick={() => setSelectedSlide(prev => prev !== null && prev > 0 ? prev - 1 : sortedSlides.length - 1)}
                  >
                    <ChevronLeft className="h-4 w-4" />
                  </Button>
                  <span className="text-sm text-muted-foreground flex-1 text-center">
                    Navigate slides
                  </span>
                  <Button
                    variant="outline"
                    size="icon"
                    onClick={() => setSelectedSlide(prev => prev !== null ? (prev + 1) % sortedSlides.length : 0)}
                  >
                    <ChevronRight className="h-4 w-4" />
                  </Button>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
