"use client";

import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { api, VideoPost, VideoJob, VideoJobStatusResponse } from "@/lib/api";

type Tab = "generate" | "history";

export default function VideoPage() {
  const [activeTab, setActiveTab] = useState<Tab>("generate");
  const [isGenerating, setIsGenerating] = useState(false);
  const [currentJobId, setCurrentJobId] = useState<string | null>(null);
  const [jobStatus, setJobStatus] = useState<VideoJobStatusResponse | null>(null);
  const [videos, setVideos] = useState<VideoPost[]>([]);
  const [selectedVideo, setSelectedVideo] = useState<VideoPost | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [publishingId, setPublishingId] = useState<string | null>(null);

  // Load video history
  const loadVideos = useCallback(async () => {
    try {
      const response = await api.listVideos();
      setVideos(response.videos);
    } catch (err) {
      console.error("Failed to load videos:", err);
    }
  }, []);

  useEffect(() => {
    loadVideos();
  }, [loadVideos]);

  // Poll job status while generating
  useEffect(() => {
    if (!currentJobId || !isGenerating) return;

    const pollInterval = setInterval(async () => {
      try {
        const status = await api.getVideoJobStatus(currentJobId);
        setJobStatus(status);

        if (status.job.status === "completed" || status.job.status === "failed") {
          setIsGenerating(false);
          clearInterval(pollInterval);
          if (status.job.status === "completed") {
            loadVideos();
          } else if (status.job.error_message) {
            setError(status.job.error_message);
          }
        }
      } catch (err) {
        console.error("Failed to poll job status:", err);
      }
    }, 5000); // Poll every 5 seconds

    return () => clearInterval(pollInterval);
  }, [currentJobId, isGenerating, loadVideos]);

  const handleGenerate = async () => {
    setError(null);
    setIsGenerating(true);
    setJobStatus(null);

    try {
      const response = await api.generateVideo();
      setCurrentJobId(response.job_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Generation failed");
      setIsGenerating(false);
    }
  };

  const handleApprove = async (videoId: string) => {
    try {
      await api.approveVideo(videoId);
      loadVideos();
      if (selectedVideo?.id === videoId) {
        setSelectedVideo({ ...selectedVideo, status: "approved" });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Approve failed");
    }
  };

  const handleReject = async (videoId: string) => {
    try {
      await api.rejectVideo(videoId);
      loadVideos();
      if (selectedVideo?.id === videoId) {
        setSelectedVideo({ ...selectedVideo, status: "rejected" });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reject failed");
    }
  };

  const handlePublish = async (videoId: string, platforms: string[]) => {
    setPublishingId(videoId);
    try {
      await api.publishVideo(videoId, platforms);
      loadVideos();
      if (selectedVideo?.id === videoId) {
        setSelectedVideo({ ...selectedVideo, status: "published" });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Publish failed");
    } finally {
      setPublishingId(null);
    }
  };

  const getStatusBadge = (status: string) => {
    const colors: Record<string, string> = {
      pending_review: "bg-yellow-100 text-yellow-800",
      approved: "bg-green-100 text-green-800",
      rejected: "bg-red-100 text-red-800",
      published: "bg-blue-100 text-blue-800",
      publish_failed: "bg-red-100 text-red-800",
    };
    return colors[status] || "bg-gray-100 text-gray-800";
  };

  const getJobStatusBadge = (status: string) => {
    const colors: Record<string, string> = {
      pending: "bg-gray-100 text-gray-800",
      processing: "bg-blue-100 text-blue-800",
      completed: "bg-green-100 text-green-800",
      failed: "bg-red-100 text-red-800",
    };
    return colors[status] || "bg-gray-100 text-gray-800";
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-6">
              <span className="font-semibold text-lg">Pivot 5</span>

              {/* Top-Level Navigation */}
              <nav className="flex gap-1">
                <Link
                  href="/pivot5"
                  className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors text-gray-500 hover:text-gray-900 hover:bg-gray-100"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <rect width="18" height="18" x="3" y="3" rx="2" ry="2" />
                    <circle cx="9" cy="9" r="2" />
                    <path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21" />
                  </svg>
                  Carousels
                </Link>
                <Link
                  href="/video"
                  className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors bg-blue-600 text-white"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="m16 13 5.223 3.482a.5.5 0 0 0 .777-.416V7.87a.5.5 0 0 0-.752-.432L16 10.5" />
                    <rect x="2" y="6" width="14" height="12" rx="2" />
                  </svg>
                  Video
                </Link>
              </nav>
            </div>
            <span className="text-sm text-gray-500">AI News Automation</span>
          </div>
        </div>
      </header>

      {/* Tabs */}
      <div className="max-w-7xl mx-auto px-4 pt-6">
        <div className="flex space-x-4 border-b border-gray-200">
          <button
            onClick={() => setActiveTab("generate")}
            className={`pb-3 px-1 text-sm font-medium border-b-2 transition-colors ${
              activeTab === "generate"
                ? "border-blue-500 text-blue-600"
                : "border-transparent text-gray-500 hover:text-gray-700"
            }`}
          >
            Generate
          </button>
          <button
            onClick={() => setActiveTab("history")}
            className={`pb-3 px-1 text-sm font-medium border-b-2 transition-colors ${
              activeTab === "history"
                ? "border-blue-500 text-blue-600"
                : "border-transparent text-gray-500 hover:text-gray-700"
            }`}
          >
            History ({videos.length})
          </button>
        </div>
      </div>

      {/* Content */}
      <main className="max-w-7xl mx-auto px-4 py-6">
        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg">
            <p className="text-red-700">{error}</p>
            <button
              onClick={() => setError(null)}
              className="mt-2 text-sm text-red-600 hover:text-red-800"
            >
              Dismiss
            </button>
          </div>
        )}

        {activeTab === "generate" && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Generate Panel */}
            <div className="bg-white rounded-xl shadow-sm border p-6">
              <h2 className="text-lg font-semibold mb-4">Generate Video</h2>
              <p className="text-gray-600 mb-6">
                Create a TikTok/Reels video from today&apos;s AI news stories. The pipeline
                will fetch stories, generate animated clips using Kling 2.5, stitch them
                together, and add background music.
              </p>

              {!isGenerating ? (
                <button
                  onClick={handleGenerate}
                  className="w-full py-3 px-4 bg-gradient-to-r from-purple-600 to-pink-600 text-white font-medium rounded-lg hover:from-purple-700 hover:to-pink-700 transition-all"
                >
                  Generate Video
                </button>
              ) : (
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium text-gray-700">
                      {jobStatus?.job.current_step || "Starting..."}
                    </span>
                    <span className={`px-2 py-1 text-xs font-medium rounded-full ${getJobStatusBadge(jobStatus?.job.status || "pending")}`}>
                      {jobStatus?.job.status || "pending"}
                    </span>
                  </div>

                  {/* Progress bar */}
                  <div className="w-full bg-gray-200 rounded-full h-3">
                    <div
                      className="bg-gradient-to-r from-purple-600 to-pink-600 h-3 rounded-full transition-all duration-500"
                      style={{ width: `${jobStatus?.job.progress_percent || 0}%` }}
                    />
                  </div>

                  <div className="grid grid-cols-2 gap-4 text-sm">
                    <div>
                      <span className="text-gray-500">Stories:</span>{" "}
                      <span className="font-medium">{jobStatus?.job.stories_count || "-"}</span>
                    </div>
                    <div>
                      <span className="text-gray-500">Clips animated:</span>{" "}
                      <span className="font-medium">{jobStatus?.job.clips_animated || 0}</span>
                    </div>
                  </div>

                  <p className="text-xs text-gray-500 text-center">
                    Video generation typically takes 15-20 minutes
                  </p>
                </div>
              )}

              {/* Show completed video */}
              {jobStatus?.job.status === "completed" && jobStatus.video_post && (
                <div className="mt-6 p-4 bg-green-50 rounded-lg">
                  <p className="text-green-700 font-medium mb-2">Video Ready!</p>
                  <p className="text-sm text-gray-600 mb-4">
                    {jobStatus.video_post.subject_line || "AI News Video"}
                  </p>
                  <button
                    onClick={() => {
                      const post: VideoPost = {
                        id: jobStatus.video_post!.id,
                        job_id: currentJobId!,
                        user_id: "",
                        status: "pending_review",
                        video_url: jobStatus.video_post!.video_url,
                        thumbnail_url: jobStatus.video_post!.thumbnail_url,
                        subject_line: jobStatus.video_post!.subject_line,
                        title_date: jobStatus.video_post!.title_date,
                        stories_count: null,
                        duration_seconds: null,
                        publish_platforms: null,
                        published_at: null,
                        metadata: null,
                        created_at: new Date().toISOString(),
                      };
                      setSelectedVideo(post);
                      setActiveTab("history");
                    }}
                    className="text-sm text-green-600 hover:text-green-800"
                  >
                    View & Review Video
                  </button>
                </div>
              )}
            </div>

            {/* Info Panel */}
            <div className="bg-white rounded-xl shadow-sm border p-6">
              <h2 className="text-lg font-semibold mb-4">Pipeline Steps</h2>
              <ol className="space-y-3">
                {[
                  { step: "Fetch stories from Airtable", icon: "1" },
                  { step: "Get subject line for cover", icon: "2" },
                  { step: "Generate cover SVG", icon: "3" },
                  { step: "Process story images (Gemini resize)", icon: "4" },
                  { step: "Animate with Kling 2.5 Turbo Pro", icon: "5" },
                  { step: "Stitch videos together", icon: "6" },
                  { step: "Add background music", icon: "7" },
                ].map((item, i) => (
                  <li key={i} className="flex items-start">
                    <span className="flex-shrink-0 w-6 h-6 bg-gray-100 rounded-full flex items-center justify-center text-xs font-medium text-gray-600 mr-3">
                      {item.icon}
                    </span>
                    <span className="text-gray-700">{item.step}</span>
                  </li>
                ))}
              </ol>
            </div>
          </div>
        )}

        {activeTab === "history" && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Video List */}
            <div className="lg:col-span-1 bg-white rounded-xl shadow-sm border p-4">
              <h2 className="text-lg font-semibold mb-4">Recent Videos</h2>
              {videos.length === 0 ? (
                <p className="text-gray-500 text-sm">No videos generated yet</p>
              ) : (
                <div className="space-y-2">
                  {videos.map((video) => (
                    <button
                      key={video.id}
                      onClick={() => setSelectedVideo(video)}
                      className={`w-full text-left p-3 rounded-lg transition-colors ${
                        selectedVideo?.id === video.id
                          ? "bg-blue-50 border border-blue-200"
                          : "hover:bg-gray-50 border border-transparent"
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-medium text-gray-900 truncate">
                          {video.subject_line || "AI News Video"}
                        </span>
                        <span className={`px-2 py-0.5 text-xs font-medium rounded-full ${getStatusBadge(video.status)}`}>
                          {video.status.replace("_", " ")}
                        </span>
                      </div>
                      <div className="mt-1 text-xs text-gray-500">
                        {new Date(video.created_at).toLocaleDateString()}
                        {video.stories_count && ` • ${video.stories_count} stories`}
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </div>

            {/* Video Preview */}
            <div className="lg:col-span-2 bg-white rounded-xl shadow-sm border p-6">
              {selectedVideo ? (
                <div>
                  <div className="flex items-center justify-between mb-4">
                    <h2 className="text-lg font-semibold">
                      {selectedVideo.subject_line || "AI News Video"}
                    </h2>
                    <span className={`px-3 py-1 text-sm font-medium rounded-full ${getStatusBadge(selectedVideo.status)}`}>
                      {selectedVideo.status.replace("_", " ")}
                    </span>
                  </div>

                  {/* Video Player */}
                  <div className="aspect-[9/16] max-w-sm mx-auto bg-black rounded-lg overflow-hidden mb-6">
                    <video
                      src={selectedVideo.video_url}
                      controls
                      className="w-full h-full object-contain"
                      poster={selectedVideo.thumbnail_url || undefined}
                    />
                  </div>

                  {/* Video Info */}
                  <div className="grid grid-cols-2 gap-4 text-sm mb-6">
                    <div>
                      <span className="text-gray-500">Created:</span>{" "}
                      <span className="font-medium">
                        {new Date(selectedVideo.created_at).toLocaleString()}
                      </span>
                    </div>
                    {selectedVideo.duration_seconds && (
                      <div>
                        <span className="text-gray-500">Duration:</span>{" "}
                        <span className="font-medium">
                          {Math.floor(selectedVideo.duration_seconds / 60)}:
                          {String(selectedVideo.duration_seconds % 60).padStart(2, "0")}
                        </span>
                      </div>
                    )}
                    {selectedVideo.stories_count && (
                      <div>
                        <span className="text-gray-500">Stories:</span>{" "}
                        <span className="font-medium">{selectedVideo.stories_count}</span>
                      </div>
                    )}
                  </div>

                  {/* Actions */}
                  {selectedVideo.status === "pending_review" && (
                    <div className="flex gap-3">
                      <button
                        onClick={() => handleApprove(selectedVideo.id)}
                        className="flex-1 py-2 px-4 bg-green-600 text-white font-medium rounded-lg hover:bg-green-700"
                      >
                        Approve
                      </button>
                      <button
                        onClick={() => handleReject(selectedVideo.id)}
                        className="flex-1 py-2 px-4 bg-red-600 text-white font-medium rounded-lg hover:bg-red-700"
                      >
                        Reject
                      </button>
                    </div>
                  )}

                  {selectedVideo.status === "approved" && (
                    <div className="space-y-3">
                      <p className="text-sm text-gray-600">Publish to:</p>
                      <div className="flex gap-3">
                        <button
                          onClick={() => handlePublish(selectedVideo.id, ["tiktok"])}
                          disabled={publishingId === selectedVideo.id}
                          className="flex-1 py-2 px-4 bg-black text-white font-medium rounded-lg hover:bg-gray-800 disabled:opacity-50"
                        >
                          {publishingId === selectedVideo.id ? "Publishing..." : "TikTok"}
                        </button>
                        <button
                          onClick={() => handlePublish(selectedVideo.id, ["instagram"])}
                          disabled={publishingId === selectedVideo.id}
                          className="flex-1 py-2 px-4 bg-gradient-to-r from-purple-600 to-pink-600 text-white font-medium rounded-lg hover:from-purple-700 hover:to-pink-700 disabled:opacity-50"
                        >
                          {publishingId === selectedVideo.id ? "Publishing..." : "Instagram Reels"}
                        </button>
                        <button
                          onClick={() => handlePublish(selectedVideo.id, ["tiktok", "instagram"])}
                          disabled={publishingId === selectedVideo.id}
                          className="flex-1 py-2 px-4 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 disabled:opacity-50"
                        >
                          {publishingId === selectedVideo.id ? "Publishing..." : "Both"}
                        </button>
                      </div>
                    </div>
                  )}

                  {selectedVideo.status === "published" && (
                    <div className="p-4 bg-green-50 rounded-lg">
                      <p className="text-green-700 font-medium">Published Successfully!</p>
                      {selectedVideo.published_at && (
                        <p className="text-sm text-gray-600 mt-1">
                          {new Date(selectedVideo.published_at).toLocaleString()}
                        </p>
                      )}
                    </div>
                  )}

                  {selectedVideo.status === "rejected" && (
                    <div className="p-4 bg-red-50 rounded-lg">
                      <p className="text-red-700 font-medium">Video Rejected</p>
                      <button
                        onClick={() => handleApprove(selectedVideo.id)}
                        className="mt-2 text-sm text-red-600 hover:text-red-800"
                      >
                        Undo & Approve
                      </button>
                    </div>
                  )}
                </div>
              ) : (
                <div className="h-full flex items-center justify-center text-gray-500">
                  Select a video to preview
                </div>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
