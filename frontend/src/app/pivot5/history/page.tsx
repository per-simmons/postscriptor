"use client";

import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { ArrowLeft, Loader2, Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { api, HistoryPost } from "@/lib/api";

// Small platform icons
const InstagramIconSmall = () => (
  <svg viewBox="0 0 24 24" className="w-4 h-4" fill="currentColor">
    <defs>
      <linearGradient id="ig-gradient-small" x1="0%" y1="100%" x2="100%" y2="0%">
        <stop offset="0%" stopColor="#FEDA75" />
        <stop offset="25%" stopColor="#FA7E1E" />
        <stop offset="50%" stopColor="#D62976" />
        <stop offset="75%" stopColor="#962FBF" />
        <stop offset="100%" stopColor="#4F5BD5" />
      </linearGradient>
    </defs>
    <path
      fill="url(#ig-gradient-small)"
      d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zm0-2.163c-3.259 0-3.667.014-4.947.072-4.358.2-6.78 2.618-6.98 6.98-.059 1.281-.073 1.689-.073 4.948 0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98 1.281.058 1.689.072 4.948.072 3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98-1.281-.059-1.69-.073-4.949-.073zm0 5.838c-3.403 0-6.162 2.759-6.162 6.162s2.759 6.163 6.162 6.163 6.162-2.759 6.162-6.163c0-3.403-2.759-6.162-6.162-6.162zm0 10.162c-2.209 0-4-1.79-4-4 0-2.209 1.791-4 4-4s4 1.791 4 4c0 2.21-1.791 4-4 4zm6.406-11.845c-.796 0-1.441.645-1.441 1.44s.645 1.44 1.441 1.44c.795 0 1.439-.645 1.439-1.44s-.644-1.44-1.439-1.44z"
    />
  </svg>
);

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

const XIconSmall = () => (
  <svg viewBox="0 0 24 24" className="w-4 h-4" fill="currentColor">
    <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
  </svg>
);

const TikTokIconSmall = () => (
  <svg viewBox="0 0 24 24" className="w-4 h-4" fill="currentColor">
    <path d="M19.59 6.69a4.83 4.83 0 0 1-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 0 1-5.2 1.74 2.89 2.89 0 0 1 2.31-4.64 2.93 2.93 0 0 1 .88.13V9.4a6.84 6.84 0 0 0-1-.05A6.33 6.33 0 0 0 5 20.1a6.34 6.34 0 0 0 10.86-4.43v-7a8.16 8.16 0 0 0 4.77 1.52v-3.4a4.85 4.85 0 0 1-1-.1z" />
  </svg>
);

const YouTubeIconSmall = () => (
  <svg viewBox="0 0 24 24" className="w-4 h-4" fill="#FF0000">
    <path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z" />
  </svg>
);

// Helper to get platform icon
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

// Get first permalink from post
function getPostPermalink(post: HistoryPost): string | null {
  if (!post.permalinks || Object.keys(post.permalinks).length === 0) {
    return null;
  }
  return Object.values(post.permalinks)[0] || null;
}

interface HistoryPostCardProps {
  post: HistoryPost;
}

function HistoryPostCard({ post }: HistoryPostCardProps) {
  const createdAt = post.created_at ? new Date(post.created_at) : null;
  const cardPermalink = getPostPermalink(post);

  // Build platform icons - only make them clickable if the card isn't already a link
  const platformIcons = post.platforms.map((platform) => {
    const platformPermalink = post.permalinks?.[platform];
    const icon = getPlatformIconSmall(platform);

    // If the card has a permalink wrapper, don't nest links
    if (cardPermalink) {
      return <span key={platform} title={`View on ${platform}`}>{icon}</span>;
    }

    // If no card permalink but this platform has one, make it clickable
    if (platformPermalink) {
      return (
        <a
          key={platform}
          href={platformPermalink}
          target="_blank"
          rel="noopener noreferrer"
          className="hover:opacity-70 transition-opacity"
          onClick={(e) => e.stopPropagation()}
          title={`View on ${platform}`}
        >
          {icon}
        </a>
      );
    }

    return <span key={platform}>{icon}</span>;
  });

  const cardContent = (
    <Card className="overflow-hidden hover:border-primary/50 transition-colors cursor-pointer">
      <div className="aspect-[4/5] bg-muted relative">
        {post.cover_image ? (
          <>
            <img
              src={post.cover_image}
              alt="Post thumbnail"
              className="w-full h-full object-cover"
            />
            {post.is_video && (
              <div className="absolute inset-0 flex items-center justify-center bg-black/30">
                <div className="bg-white/90 rounded-full p-3">
                  <Play className="h-6 w-6 text-black" fill="black" />
                </div>
              </div>
            )}
          </>
        ) : post.is_video ? (
          <div className="w-full h-full flex items-center justify-center text-muted-foreground bg-gradient-to-br from-purple-500/20 to-pink-500/20">
            <div className="bg-white/90 rounded-full p-4">
              <Play className="h-8 w-8 text-black" fill="black" />
            </div>
          </div>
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
              ? createdAt.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })
              : "Unknown date"}
          </span>
          <div className="flex gap-1.5 items-center">
            {platformIcons}
          </div>
        </div>
        {post.post_text && (
          <p className="text-sm mt-2 text-muted-foreground line-clamp-2">
            {post.post_text}
          </p>
        )}
      </CardContent>
    </Card>
  );

  if (cardPermalink) {
    return (
      <a href={cardPermalink} target="_blank" rel="noopener noreferrer">
        {cardContent}
      </a>
    );
  }

  return cardContent;
}

export default function HistoryPage() {
  const [posts, setPosts] = useState<HistoryPost[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [hasMore, setHasMore] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const POSTS_PER_PAGE = 20;

  const loadPosts = useCallback(async (limit: number = POSTS_PER_PAGE) => {
    try {
      setLoading(true);
      const result = await api.getPostHistory(limit);
      setPosts(result.posts || []);
      setHasMore((result.posts || []).length >= limit);
    } catch (err) {
      console.error("Failed to load post history:", err);
      setError("Failed to load post history");
    } finally {
      setLoading(false);
    }
  }, []);

  const loadMore = useCallback(async () => {
    if (loadingMore || !hasMore) return;

    try {
      setLoadingMore(true);
      const newLimit = posts.length + POSTS_PER_PAGE;
      const result = await api.getPostHistory(newLimit);
      const newPosts = result.posts || [];
      setPosts(newPosts);
      setHasMore(newPosts.length >= newLimit);
    } catch (err) {
      console.error("Failed to load more posts:", err);
    } finally {
      setLoadingMore(false);
    }
  }, [posts.length, loadingMore, hasMore]);

  useEffect(() => {
    loadPosts();
  }, [loadPosts]);

  return (
    <div className="min-h-screen bg-background">
      <div className="max-w-6xl mx-auto p-6">
        {/* Header */}
        <div className="flex items-center gap-4 mb-8">
          <Link href="/pivot5">
            <Button variant="ghost" size="icon">
              <ArrowLeft className="h-5 w-5" />
            </Button>
          </Link>
          <div>
            <h1 className="text-2xl font-bold">Post History</h1>
            <p className="text-muted-foreground">
              All your published posts from Ayrshare
            </p>
          </div>
        </div>

        {/* Loading State */}
        {loading && (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
          </div>
        )}

        {/* Error State */}
        {error && !loading && (
          <div className="text-center py-20">
            <p className="text-destructive">{error}</p>
            <Button onClick={() => loadPosts()} variant="outline" className="mt-4">
              Try Again
            </Button>
          </div>
        )}

        {/* Empty State */}
        {!loading && !error && posts.length === 0 && (
          <div className="text-center py-20">
            <p className="text-muted-foreground">No posts found</p>
            <Link href="/pivot5">
              <Button variant="outline" className="mt-4">
                Create Your First Post
              </Button>
            </Link>
          </div>
        )}

        {/* Posts Grid */}
        {!loading && posts.length > 0 && (
          <>
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
              {posts.map((post) => (
                <HistoryPostCard key={post.id} post={post} />
              ))}
            </div>

            {/* Load More */}
            {hasMore && (
              <div className="flex justify-center mt-8">
                <Button
                  onClick={loadMore}
                  variant="outline"
                  disabled={loadingMore}
                >
                  {loadingMore ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin mr-2" />
                      Loading...
                    </>
                  ) : (
                    "Load More"
                  )}
                </Button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
