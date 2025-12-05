"use client";

import { useState, useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { ChevronLeft, ChevronRight, Check, X, Clock } from "lucide-react";
import { api, SocialPost } from "@/lib/api";

// Status messages for progress bar
const STATUS_MESSAGES = [
  { threshold: 0, message: "Reading your latest newsletter..." },
  { threshold: 20, message: "Analyzing content..." },
  { threshold: 40, message: "Writing your social post..." },
  { threshold: 60, message: "Creating images..." },
  { threshold: 80, message: "Finalizing..." },
  { threshold: 100, message: "Your social posts are ready!" },
];

type GenerationState = "idle" | "generating" | "complete" | "viewing";

export default function DashboardPage() {
  const router = useRouter();
  const [generationState, setGenerationState] = useState<GenerationState>("idle");
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [posts, setPosts] = useState<SocialPost[]>([]);
  const [feedInfo, setFeedInfo] = useState<{ feed_title: string; feed_url: string; newsletterUrl: string } | null>(null);
  const [selectedPlatforms, setSelectedPlatforms] = useState<string[]>([]);
  const [generatedPostId, setGeneratedPostId] = useState<string | null>(null);
  const [specificNewsletterUrl, setSpecificNewsletterUrl] = useState<string>("");
  const [showUrlInput, setShowUrlInput] = useState(false);
  const progressIntervalRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    // Get feed info and selected platforms from session storage
    const storedFeed = sessionStorage.getItem("discoveredFeed");
    const storedPlatforms = sessionStorage.getItem("selectedPlatforms");

    console.log("Session storage - discoveredFeed:", storedFeed);
    console.log("Session storage - selectedPlatforms:", storedPlatforms);

    if (storedFeed) {
      setFeedInfo(JSON.parse(storedFeed));
    }
    if (storedPlatforms) {
      setSelectedPlatforms(JSON.parse(storedPlatforms));
    }

    // Also load any existing posts on mount
    loadPosts();
  }, []);

  // Cleanup interval on unmount
  useEffect(() => {
    return () => {
      if (progressIntervalRef.current) {
        clearInterval(progressIntervalRef.current);
      }
    };
  }, []);

  const loadPosts = async () => {
    try {
      console.log("Loading posts...");
      const result = await api.getPosts("a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11");
      console.log("API result:", result);
      console.log("Posts count:", result.posts?.length);
      if (result.posts?.length > 0) {
        console.log("First post slides:", result.posts[0].base_slides);
      }
      setPosts(result.posts || []);
    } catch (err) {
      console.error("Failed to load posts:", err);
    }
  };

  const getStatusMessage = (currentProgress: number): string => {
    for (let i = STATUS_MESSAGES.length - 1; i >= 0; i--) {
      if (currentProgress >= STATUS_MESSAGES[i].threshold) {
        return STATUS_MESSAGES[i].message;
      }
    }
    return STATUS_MESSAGES[0].message;
  };

  const handleGenerate = async () => {
    if (!feedInfo) {
      setError("No newsletter connected. Please go back and connect one.");
      return;
    }

    setGenerationState("generating");
    setProgress(0);
    setError(null);

    // Simulate progress while API call runs
    progressIntervalRef.current = setInterval(() => {
      setProgress(p => Math.min(p + 3, 90)); // Cap at 90% until complete
    }, 200);

    try {
      // First, create the feed if it doesn't exist
      const createResult = await api.createFeed({
        newsletter_url: feedInfo.newsletterUrl,
        newsletter_name: feedInfo.feed_title,
        default_platforms: selectedPlatforms.length > 0 ? selectedPlatforms : ["instagram"],
      });

      const feedId = createResult.feed.id;

      // Trigger on-demand generation
      const generateResult = await api.generatePosts(
        feedId,
        specificNewsletterUrl || undefined
      );

      if (progressIntervalRef.current) {
        clearInterval(progressIntervalRef.current);
      }

      if (generateResult.success) {
        setProgress(100);
        setGenerationState("complete");
        setGeneratedPostId(generateResult.social_post_id || null);
      } else {
        setError(generateResult.error || "Failed to generate posts");
        setGenerationState("idle");
        setProgress(0);
      }
    } catch (err) {
      if (progressIntervalRef.current) {
        clearInterval(progressIntervalRef.current);
      }
      setError(err instanceof Error ? err.message : "Failed to generate social posts");
      setGenerationState("idle");
      setProgress(0);
    }
  };

  const handleView = async () => {
    setGenerationState("viewing");
    await loadPosts();
  };

  const handleGenerateAnother = () => {
    setGenerationState("idle");
    setProgress(0);
    setGeneratedPostId(null);
  };

  const pendingPosts = posts.filter(p => p.status === "pending_approval");

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* Header */}
      <header className="border-b border-border/40">
        <div className="container mx-auto px-4 py-4 flex justify-between items-center">
          <span className="font-semibold text-lg">Postscriptor</span>
          {feedInfo && (
            <span className="text-sm text-muted-foreground">
              {feedInfo.feed_title}
            </span>
          )}
        </div>
      </header>

      {/* Main */}
      <main className="flex-1 p-6">
        <div className="container mx-auto max-w-4xl space-y-8">
          {/* Generate Card */}
          <Card className="border-2 border-dashed">
            <CardHeader className="text-center">
              <CardTitle>Generate Social Posts</CardTitle>
              <CardDescription>
                Turn your latest newsletter into carousel posts
              </CardDescription>
            </CardHeader>
            <CardContent className="flex flex-col items-center space-y-4">
              {/* Idle State - Show Generate Button */}
              {generationState === "idle" && (
                <>
                  {/* Optional: Specific Newsletter URL Input */}
                  {showUrlInput && (
                    <div className="w-full max-w-md space-y-2">
                      <label className="text-sm font-medium">
                        Specific Newsletter URL (optional)
                      </label>
                      <input
                        type="url"
                        className="w-full px-4 py-2 border border-input rounded-lg text-sm"
                        placeholder="https://example.com/newsletter/specific-issue"
                        value={specificNewsletterUrl}
                        onChange={(e) => setSpecificNewsletterUrl(e.target.value)}
                      />
                      <p className="text-xs text-muted-foreground">
                        Leave empty to use latest newsletter from RSS feed
                      </p>
                    </div>
                  )}

                  <Button
                    onClick={handleGenerate}
                    size="lg"
                    className="px-8"
                  >
                    Generate Social Posts
                  </Button>

                  {/* Toggle for showing URL input */}
                  {!showUrlInput && (
                    <button
                      onClick={() => setShowUrlInput(true)}
                      className="text-xs text-muted-foreground hover:text-foreground underline"
                    >
                      Generate from specific newsletter URL
                    </button>
                  )}

                  {error && (
                    <p className="text-sm text-destructive text-center">{error}</p>
                  )}
                  {selectedPlatforms.length > 0 && (
                    <p className="text-xs text-muted-foreground">
                      Publishing to: {selectedPlatforms.join(", ")}
                    </p>
                  )}
                </>
              )}

              {/* Generating State - Show Progress Bar */}
              {generationState === "generating" && (
                <div className="w-full max-w-md space-y-4">
                  {/* Progress Bar */}
                  <div className="w-full bg-muted rounded-full h-3">
                    <div
                      className="bg-primary h-3 rounded-full transition-all duration-300 ease-out"
                      style={{ width: `${progress}%` }}
                    />
                  </div>

                  {/* Progress Percentage */}
                  <div className="flex justify-between text-sm text-muted-foreground">
                    <span>{getStatusMessage(progress)}</span>
                    <span>{Math.round(progress)}%</span>
                  </div>
                </div>
              )}

              {/* Complete State - Show Ready Message + View Button */}
              {generationState === "complete" && (
                <div className="text-center space-y-4">
                  {/* Completed Progress Bar */}
                  <div className="w-full max-w-md bg-muted rounded-full h-3 mx-auto">
                    <div
                      className="bg-green-500 h-3 rounded-full"
                      style={{ width: "100%" }}
                    />
                  </div>

                  <p className="text-lg font-medium text-green-600">
                    Your social posts are ready!
                  </p>

                  <Button
                    onClick={handleView}
                    size="lg"
                    className="px-8"
                  >
                    View Posts
                  </Button>
                </div>
              )}

              {/* Viewing State - Show Generate Another Button */}
              {generationState === "viewing" && (
                <Button
                  onClick={handleGenerateAnother}
                  variant="outline"
                  size="lg"
                  className="px-8"
                >
                  Generate Another
                </Button>
              )}
            </CardContent>
          </Card>

          {/* Posts Queue - Show when viewing OR when we have pending posts */}
          {(generationState === "viewing" || pendingPosts.length > 0) && pendingPosts.length > 0 && (
            <div className="space-y-4">
              <h2 className="text-lg font-semibold">Pending Approval ({pendingPosts.length} post{pendingPosts.length !== 1 ? 's' : ''})</h2>
              {pendingPosts.map((post) => (
                <PostCard key={post.id} post={post} onUpdate={loadPosts} />
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

interface PostCardProps {
  post: SocialPost;
  onUpdate: () => void;
}

function PostCard({ post, onUpdate }: PostCardProps) {
  const [currentSlide, setCurrentSlide] = useState(0);
  const [caption, setCaption] = useState(post.base_caption || "");
  // Filter out CTA slides and slides without images
  const slides = (post.base_slides || []).filter(s => s.slide_type !== "cta" && s.image_url);

  console.log("PostCard rendering with post:", post.id);
  console.log("Slides array:", slides);
  console.log("Slides length:", slides.length);

  const nextSlide = () => {
    setCurrentSlide((prev) => (prev + 1) % slides.length);
  };

  const prevSlide = () => {
    setCurrentSlide((prev) => (prev - 1 + slides.length) % slides.length);
  };

  const handleApprove = async () => {
    try {
      await api.approvePost(post.id);
      onUpdate();
    } catch (err) {
      console.error("Failed to approve:", err);
    }
  };

  const handleReject = async () => {
    try {
      await api.rejectPost(post.id);
      onUpdate();
    } catch (err) {
      console.error("Failed to reject:", err);
    }
  };

  const currentSlideData = slides[currentSlide];

  return (
    <Card>
      <CardContent className="pt-6">
        <div className="grid md:grid-cols-2 gap-6">
          {/* Carousel Preview */}
          <div className="space-y-4">
            <div className="aspect-square bg-muted rounded-lg flex items-center justify-center overflow-hidden">
              {currentSlideData ? (
                <>
                  {/* Just show the image, no text overlay */}
                  {currentSlideData.image_url ? (
                    <img
                      src={currentSlideData.image_url}
                      alt={currentSlideData.headline || 'Slide'}
                      className="w-full h-full object-cover"
                    />
                  ) : (
                    <div className="w-full h-full bg-gradient-to-br from-primary/10 to-primary/5 flex items-center justify-center">
                      <span className="text-muted-foreground">No image</span>
                    </div>
                  )}
                </>
              ) : (
                <span className="text-muted-foreground">No slides</span>
              )}
            </div>

            {/* Slide Navigation */}
            {slides.length > 1 && (
              <div className="flex items-center justify-center gap-4">
                <Button variant="outline" size="icon" onClick={prevSlide}>
                  <ChevronLeft className="h-4 w-4" />
                </Button>
                <span className="text-sm text-muted-foreground">
                  Slide {currentSlide + 1} of {slides.length}
                </span>
                <Button variant="outline" size="icon" onClick={nextSlide}>
                  <ChevronRight className="h-4 w-4" />
                </Button>
              </div>
            )}
          </div>

          {/* Post Details */}
          <div className="space-y-4">
            {/* Platform Toggles */}
            <div>
              <label className="text-sm font-medium">Platforms</label>
              <div className="flex flex-wrap gap-2 mt-2">
                {["instagram", "linkedin", "threads", "twitter"].map((platform) => (
                  <span
                    key={platform}
                    className="px-3 py-1 text-xs rounded-full bg-primary/10 text-primary capitalize"
                  >
                    {platform}
                  </span>
                ))}
              </div>
            </div>

            {/* Caption Input */}
            <div>
              <label className="text-sm font-medium">Caption</label>
              <textarea
                className="w-full mt-2 p-3 border rounded-lg text-sm resize-none"
                rows={4}
                placeholder="Write your caption..."
                value={caption}
                onChange={(e) => setCaption(e.target.value)}
              />
            </div>

            {/* Action Buttons */}
            <div className="flex gap-2 pt-2">
              <Button onClick={handleApprove} className="flex-1">
                <Check className="mr-2 h-4 w-4" />
                Approve
              </Button>
              <Button variant="outline" onClick={handleReject} className="flex-1">
                <X className="mr-2 h-4 w-4" />
                Reject
              </Button>
              <Button variant="outline" size="icon">
                <Clock className="h-4 w-4" />
              </Button>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
