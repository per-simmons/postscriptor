"use client"

import * as React from "react"
import { useState, useEffect, useCallback } from "react"
import {
  Rss,
  Search,
  CheckCircle2,
  Loader2,
  ArrowRight,
  Sparkles,
  FileText,
  Image as ImageIcon,
  LayoutGrid,
  AlertCircle,
  ExternalLink,
  ChevronRight,
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Progress } from "@/components/ui/progress"
import { Separator } from "@/components/ui/separator"
import { api, type Feed, type ProcessingJob, type SocialPost } from "@/lib/api"

// Onboarding steps
type OnboardingStep =
  | "enter-url"
  | "discovering"
  | "feed-found"
  | "creating-feed"
  | "polling"
  | "processing"
  | "complete"
  | "error"

interface DiscoveredFeed {
  feed_url: string
  feed_title: string
  description: string
  platform: string
}

interface ProcessingState {
  currentJob: ProcessingJob | null
  totalJobs: number
  completedJobs: number
  currentStep: "extracting" | "processing-images" | "generating-slides" | "creating-post"
}

export default function OnboardingPage() {
  const [step, setStep] = useState<OnboardingStep>("enter-url")
  const [url, setUrl] = useState("")
  const [error, setError] = useState<string | null>(null)
  const [discoveredFeed, setDiscoveredFeed] = useState<DiscoveredFeed | null>(null)
  const [createdFeed, setCreatedFeed] = useState<Feed | null>(null)
  const [processing, setProcessing] = useState<ProcessingState>({
    currentJob: null,
    totalJobs: 0,
    completedJobs: 0,
    currentStep: "extracting",
  })
  const [generatedPosts, setGeneratedPosts] = useState<SocialPost[]>([])

  // Mock user ID for now (will be replaced with auth)
  const userId = "test-user"

  // Step 1: Discover RSS feed from URL
  const handleDiscover = async () => {
    if (!url.trim()) return

    setError(null)
    setStep("discovering")

    try {
      const result = await api.discoverFeed(url.trim())
      setDiscoveredFeed(result)
      setStep("feed-found")
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to discover feed")
      setStep("error")
    }
  }

  // Step 2: Create feed and start polling
  const handleCreateFeed = async () => {
    if (!discoveredFeed) return

    setStep("creating-feed")

    try {
      const feed = await api.createFeed({
        user_id: userId,
        feed_url: discoveredFeed.feed_url,
        feed_title: discoveredFeed.feed_title,
        newsletter_url: url,
        platform: discoveredFeed.platform,
        default_platforms: ["instagram", "linkedin"],
        auto_publish: false,
      })

      setCreatedFeed(feed)
      setStep("polling")

      // Trigger initial poll
      await api.pollFeed(feed.id)

      // Start monitoring jobs
      startJobMonitoring(feed.id)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create feed")
      setStep("error")
    }
  }

  // Monitor job progress
  const startJobMonitoring = useCallback(async (feedId: string) => {
    setStep("processing")

    const pollJobs = async () => {
      try {
        const jobs = await api.getJobs(feedId)

        if (jobs.length === 0) {
          // No jobs yet, keep waiting
          setTimeout(pollJobs, 2000)
          return
        }

        const pendingOrProcessing = jobs.filter(
          j => j.status === "pending" || j.status === "processing"
        )
        const completed = jobs.filter(j => j.status === "completed")
        const failed = jobs.filter(j => j.status === "failed")

        // Find current processing job
        const currentJob = jobs.find(j => j.status === "processing") ||
                          jobs.find(j => j.status === "pending")

        setProcessing({
          currentJob: currentJob || null,
          totalJobs: jobs.length,
          completedJobs: completed.length,
          currentStep: determineCurrentStep(currentJob),
        })

        // If all done, fetch generated posts
        if (pendingOrProcessing.length === 0 && completed.length > 0) {
          const posts = await api.getPosts(userId, "pending_approval")
          setGeneratedPosts(posts)
          setStep("complete")
          return
        }

        // If all failed
        if (pendingOrProcessing.length === 0 && failed.length > 0 && completed.length === 0) {
          setError("All articles failed to process. Please try again.")
          setStep("error")
          return
        }

        // Keep polling
        setTimeout(pollJobs, 2000)
      } catch (err) {
        console.error("Job monitoring error:", err)
        setTimeout(pollJobs, 3000)
      }
    }

    pollJobs()
  }, [userId])

  // Determine processing step based on job status
  const determineCurrentStep = (job: ProcessingJob | undefined): ProcessingState["currentStep"] => {
    // In a real implementation, the job would have more granular status
    // For now, cycle through steps based on time
    if (!job) return "extracting"
    return "extracting" // Backend would provide actual step
  }

  // Render step content
  const renderStep = () => {
    switch (step) {
      case "enter-url":
        return <EnterUrlStep url={url} setUrl={setUrl} onSubmit={handleDiscover} />

      case "discovering":
        return <DiscoveringStep url={url} />

      case "feed-found":
        return (
          <FeedFoundStep
            feed={discoveredFeed!}
            onConfirm={handleCreateFeed}
            onBack={() => setStep("enter-url")}
          />
        )

      case "creating-feed":
        return <CreatingFeedStep />

      case "polling":
        return <PollingStep />

      case "processing":
        return <ProcessingStep processing={processing} />

      case "complete":
        return <CompleteStep posts={generatedPosts} feedTitle={discoveredFeed?.feed_title || ""} />

      case "error":
        return (
          <ErrorStep
            error={error || "Something went wrong"}
            onRetry={() => {
              setError(null)
              setStep("enter-url")
            }}
          />
        )

      default:
        return null
    }
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b border-border/40">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center gap-2">
            <div className="h-8 w-8 rounded-md bg-primary flex items-center justify-center">
              <Sparkles className="h-4 w-4 text-primary-foreground" />
            </div>
            <span className="font-semibold text-lg">Postscriptor</span>
          </div>
        </div>
      </header>

      {/* Progress indicator */}
      <div className="border-b border-border/40 bg-card/50">
        <div className="container mx-auto px-4 py-3">
          <OnboardingProgress step={step} />
        </div>
      </div>

      {/* Main content */}
      <main className="container mx-auto px-4 py-12">
        <div className="max-w-2xl mx-auto">
          {renderStep()}
        </div>
      </main>
    </div>
  )
}

// Progress indicator component
function OnboardingProgress({ step }: { step: OnboardingStep }) {
  const steps = [
    { key: "enter-url", label: "Connect Newsletter" },
    { key: "feed-found", label: "Confirm Feed" },
    { key: "processing", label: "Generate Posts" },
    { key: "complete", label: "Review" },
  ]

  const getCurrentIndex = () => {
    if (["enter-url", "discovering"].includes(step)) return 0
    if (["feed-found", "creating-feed", "polling"].includes(step)) return 1
    if (step === "processing") return 2
    if (step === "complete") return 3
    return 0
  }

  const currentIndex = getCurrentIndex()

  return (
    <div className="flex items-center gap-2">
      {steps.map((s, i) => (
        <React.Fragment key={s.key}>
          <div className="flex items-center gap-2">
            <div
              className={`h-6 w-6 rounded-full flex items-center justify-center text-xs font-medium transition-colors ${
                i < currentIndex
                  ? "bg-primary text-primary-foreground"
                  : i === currentIndex
                  ? "bg-primary text-primary-foreground"
                  : "bg-muted text-muted-foreground"
              }`}
            >
              {i < currentIndex ? (
                <CheckCircle2 className="h-4 w-4" />
              ) : (
                i + 1
              )}
            </div>
            <span
              className={`text-sm hidden sm:block ${
                i <= currentIndex ? "text-foreground" : "text-muted-foreground"
              }`}
            >
              {s.label}
            </span>
          </div>
          {i < steps.length - 1 && (
            <ChevronRight className="h-4 w-4 text-muted-foreground" />
          )}
        </React.Fragment>
      ))}
    </div>
  )
}

// Step 1: Enter URL
function EnterUrlStep({
  url,
  setUrl,
  onSubmit,
}: {
  url: string
  setUrl: (url: string) => void
  onSubmit: () => void
}) {
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit()
  }

  return (
    <div className="space-y-8">
      <div className="text-center space-y-2">
        <h1 className="text-3xl font-bold tracking-tight">Connect your newsletter</h1>
        <p className="text-muted-foreground text-lg">
          Paste your newsletter URL and we&apos;ll automatically turn your posts into social media carousels
        </p>
      </div>

      <Card>
        <CardContent className="pt-6">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <label htmlFor="url" className="text-sm font-medium">
                Newsletter URL
              </label>
              <div className="flex gap-2">
                <Input
                  id="url"
                  type="url"
                  placeholder="https://your-newsletter.substack.com"
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  className="flex-1"
                />
                <Button type="submit" disabled={!url.trim()}>
                  <Search className="h-4 w-4 mr-2" />
                  Find Feed
                </Button>
              </div>
            </div>
          </form>
        </CardContent>
      </Card>

      <div className="space-y-3">
        <p className="text-sm text-muted-foreground text-center">Works with:</p>
        <div className="flex flex-wrap justify-center gap-2">
          {["Substack", "Beehiiv", "Ghost", "Buttondown", "ConvertKit", "RSS"].map((platform) => (
            <Badge key={platform} variant="secondary">
              {platform}
            </Badge>
          ))}
        </div>
      </div>
    </div>
  )
}

// Step: Discovering feed
function DiscoveringStep({ url }: { url: string }) {
  const [dots, setDots] = useState("")

  useEffect(() => {
    const interval = setInterval(() => {
      setDots((d) => (d.length >= 3 ? "" : d + "."))
    }, 400)
    return () => clearInterval(interval)
  }, [])

  return (
    <div className="space-y-8">
      <div className="text-center space-y-2">
        <h1 className="text-3xl font-bold tracking-tight">Discovering feed{dots}</h1>
        <p className="text-muted-foreground">
          Looking for RSS feed at <span className="font-mono text-foreground">{url}</span>
        </p>
      </div>

      <Card>
        <CardContent className="py-12">
          <div className="flex flex-col items-center gap-4">
            <div className="relative">
              <Rss className="h-12 w-12 text-primary animate-pulse" />
              <div className="absolute -inset-4 rounded-full border-2 border-primary/20 animate-ping" />
            </div>
            <div className="space-y-1 text-center">
              <p className="text-sm font-medium">Searching for RSS feed</p>
              <p className="text-xs text-muted-foreground">Trying multiple discovery methods...</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

// Step: Feed found
function FeedFoundStep({
  feed,
  onConfirm,
  onBack,
}: {
  feed: DiscoveredFeed
  onConfirm: () => void
  onBack: () => void
}) {
  return (
    <div className="space-y-8">
      <div className="text-center space-y-2">
        <div className="flex items-center justify-center gap-2 text-primary">
          <CheckCircle2 className="h-6 w-6" />
          <span className="text-lg font-medium">Feed Found!</span>
        </div>
        <h1 className="text-3xl font-bold tracking-tight">{feed.feed_title}</h1>
        {feed.description && (
          <p className="text-muted-foreground max-w-md mx-auto">{feed.description}</p>
        )}
      </div>

      <Card>
        <CardContent className="pt-6 space-y-4">
          <div className="flex items-start gap-3">
            <div className="h-10 w-10 rounded-lg bg-primary/10 flex items-center justify-center shrink-0">
              <Rss className="h-5 w-5 text-primary" />
            </div>
            <div className="space-y-1 min-w-0">
              <p className="font-medium">{feed.feed_title}</p>
              <p className="text-sm text-muted-foreground truncate font-mono">
                {feed.feed_url}
              </p>
              {feed.platform && (
                <Badge variant="secondary" className="mt-1">
                  {feed.platform}
                </Badge>
              )}
            </div>
          </div>

          <Separator />

          <div className="space-y-2">
            <p className="text-sm font-medium">What happens next:</p>
            <ul className="text-sm text-muted-foreground space-y-1">
              <li className="flex items-center gap-2">
                <ChevronRight className="h-3 w-3" />
                We&apos;ll fetch your recent newsletter posts
              </li>
              <li className="flex items-center gap-2">
                <ChevronRight className="h-3 w-3" />
                AI extracts key points and creates carousel slides
              </li>
              <li className="flex items-center gap-2">
                <ChevronRight className="h-3 w-3" />
                You review and approve before publishing
              </li>
            </ul>
          </div>

          <div className="flex gap-3 pt-2">
            <Button variant="outline" onClick={onBack}>
              Back
            </Button>
            <Button onClick={onConfirm} className="flex-1">
              Connect Newsletter
              <ArrowRight className="h-4 w-4 ml-2" />
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

// Step: Creating feed
function CreatingFeedStep() {
  return (
    <div className="space-y-8">
      <div className="text-center space-y-2">
        <h1 className="text-3xl font-bold tracking-tight">Setting up your feed</h1>
        <p className="text-muted-foreground">This will just take a moment...</p>
      </div>

      <Card>
        <CardContent className="py-12">
          <div className="flex flex-col items-center gap-4">
            <Loader2 className="h-10 w-10 text-primary animate-spin" />
            <p className="text-sm text-muted-foreground">Creating feed subscription...</p>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

// Step: Polling feed
function PollingStep() {
  return (
    <div className="space-y-8">
      <div className="text-center space-y-2">
        <h1 className="text-3xl font-bold tracking-tight">Fetching your posts</h1>
        <p className="text-muted-foreground">Getting your latest newsletter content...</p>
      </div>

      <Card>
        <CardContent className="py-12">
          <div className="flex flex-col items-center gap-4">
            <div className="relative">
              <FileText className="h-10 w-10 text-primary" />
              <Loader2 className="h-5 w-5 text-primary animate-spin absolute -right-1 -bottom-1" />
            </div>
            <p className="text-sm text-muted-foreground">Analyzing newsletter content...</p>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

// Step: Processing articles
function ProcessingStep({ processing }: { processing: ProcessingState }) {
  const { currentJob, totalJobs, completedJobs, currentStep } = processing
  const progress = totalJobs > 0 ? (completedJobs / totalJobs) * 100 : 0

  const stepLabels = {
    "extracting": { label: "Extracting content", icon: FileText },
    "processing-images": { label: "Processing images", icon: ImageIcon },
    "generating-slides": { label: "Generating slides", icon: LayoutGrid },
    "creating-post": { label: "Creating post", icon: Sparkles },
  }

  const CurrentIcon = stepLabels[currentStep].icon

  return (
    <div className="space-y-8">
      <div className="text-center space-y-2">
        <h1 className="text-3xl font-bold tracking-tight">Creating your carousels</h1>
        <p className="text-muted-foreground">
          AI is analyzing your content and generating social posts
        </p>
      </div>

      <Card>
        <CardContent className="pt-6 space-y-6">
          {/* Progress bar */}
          <div className="space-y-2">
            <div className="flex justify-between text-sm">
              <span className="text-muted-foreground">Progress</span>
              <span className="font-medium">{completedJobs} of {totalJobs} articles</span>
            </div>
            <Progress value={progress} className="h-2" />
          </div>

          <Separator />

          {/* Current article */}
          {currentJob && (
            <div className="space-y-3">
              <p className="text-sm font-medium">Currently processing:</p>
              <div className="p-3 rounded-lg bg-muted/50 space-y-2">
                <p className="font-medium text-sm line-clamp-2">
                  {currentJob.post_title || "Untitled post"}
                </p>
                {currentJob.post_url && (
                  <a
                    href={currentJob.post_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-xs text-muted-foreground hover:text-foreground flex items-center gap-1"
                  >
                    View original <ExternalLink className="h-3 w-3" />
                  </a>
                )}
              </div>
            </div>
          )}

          {/* Processing steps */}
          <div className="space-y-3">
            <p className="text-sm font-medium">What&apos;s happening:</p>
            <div className="grid grid-cols-2 gap-3">
              {(Object.entries(stepLabels) as [keyof typeof stepLabels, typeof stepLabels[keyof typeof stepLabels]][]).map(([key, { label, icon: Icon }]) => {
                const isActive = key === currentStep
                const isPast = Object.keys(stepLabels).indexOf(key) < Object.keys(stepLabels).indexOf(currentStep)

                return (
                  <div
                    key={key}
                    className={`flex items-center gap-2 p-2 rounded-md transition-colors ${
                      isActive
                        ? "bg-primary/10 text-primary"
                        : isPast
                        ? "text-muted-foreground"
                        : "text-muted-foreground/50"
                    }`}
                  >
                    {isActive ? (
                      <Loader2 className="h-4 w-4 animate-spin shrink-0" />
                    ) : isPast ? (
                      <CheckCircle2 className="h-4 w-4 shrink-0" />
                    ) : (
                      <Icon className="h-4 w-4 shrink-0" />
                    )}
                    <span className="text-sm">{label}</span>
                  </div>
                )
              })}
            </div>
          </div>
        </CardContent>
      </Card>

      <p className="text-center text-sm text-muted-foreground">
        This usually takes 30-60 seconds per article
      </p>
    </div>
  )
}

// Step: Complete
function CompleteStep({ posts, feedTitle }: { posts: SocialPost[]; feedTitle: string }) {
  return (
    <div className="space-y-8">
      <div className="text-center space-y-2">
        <div className="flex items-center justify-center gap-2 text-primary">
          <CheckCircle2 className="h-8 w-8" />
        </div>
        <h1 className="text-3xl font-bold tracking-tight">You&apos;re all set!</h1>
        <p className="text-muted-foreground">
          {posts.length} carousel{posts.length !== 1 ? "s" : ""} ready for review from{" "}
          <span className="font-medium text-foreground">{feedTitle}</span>
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Generated Posts</CardTitle>
          <CardDescription>
            Review and edit your carousels before publishing
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {posts.slice(0, 3).map((post) => (
            <div
              key={post.id}
              className="flex items-center gap-3 p-3 rounded-lg border bg-card hover:bg-accent/50 transition-colors cursor-pointer"
            >
              <div className="h-12 w-12 rounded-md bg-muted flex items-center justify-center shrink-0">
                <LayoutGrid className="h-5 w-5 text-muted-foreground" />
              </div>
              <div className="min-w-0 flex-1">
                <p className="font-medium text-sm line-clamp-1">
                  {post.base_slides[0]?.headline || "Untitled"}
                </p>
                <p className="text-xs text-muted-foreground">
                  {post.base_slides.length} slides · Created just now
                </p>
              </div>
              <Badge variant="secondary">Pending</Badge>
            </div>
          ))}
          {posts.length > 3 && (
            <p className="text-sm text-muted-foreground text-center">
              +{posts.length - 3} more posts
            </p>
          )}
        </CardContent>
      </Card>

      <div className="flex flex-col gap-3">
        <Button size="lg" className="w-full" asChild>
          <a href="/posts">
            Review Posts
            <ArrowRight className="h-4 w-4 ml-2" />
          </a>
        </Button>
        <Button variant="outline" size="lg" className="w-full" asChild>
          <a href="/feeds">
            Manage Feeds
          </a>
        </Button>
      </div>
    </div>
  )
}

// Error step
function ErrorStep({ error, onRetry }: { error: string; onRetry: () => void }) {
  return (
    <div className="space-y-8">
      <div className="text-center space-y-2">
        <div className="flex items-center justify-center gap-2 text-destructive">
          <AlertCircle className="h-8 w-8" />
        </div>
        <h1 className="text-3xl font-bold tracking-tight">Something went wrong</h1>
        <p className="text-muted-foreground">{error}</p>
      </div>

      <Card>
        <CardContent className="py-8">
          <div className="flex flex-col items-center gap-4">
            <p className="text-sm text-muted-foreground text-center max-w-sm">
              This could be a temporary issue. Please check the URL and try again.
            </p>
            <Button onClick={onRetry}>
              Try Again
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
