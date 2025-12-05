"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Card,
  CardContent,
} from "@/components/ui/card";
import { Loader2, ArrowRight } from "lucide-react";
import { api } from "@/lib/api";

export default function HomePage() {
  const router = useRouter();
  const [url, setUrl] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleConnect = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url.trim()) return;

    setIsLoading(true);
    setError(null);

    try {
      // Discover the feed first
      const result = await api.discoverFeed(url.trim());

      if (result.success) {
        // Store discovered feed info and navigate to platforms step
        sessionStorage.setItem("discoveredFeed", JSON.stringify({
          ...result,
          newsletterUrl: url.trim(),
        }));
        router.push("/onboarding/platforms");
      } else {
        setError("Could not find an RSS feed at this URL");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to connect newsletter");
    } finally {
      setIsLoading(false);
    }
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
              Connect your newsletter
            </h1>
            <p className="text-muted-foreground">
              Turn your newsletter into social media carousels
            </p>
          </div>

          <Card>
            <CardContent className="pt-6">
              <form onSubmit={handleConnect} className="space-y-4">
                <div className="space-y-2">
                  <Input
                    type="url"
                    placeholder="https://your-newsletter.substack.com"
                    value={url}
                    onChange={(e) => setUrl(e.target.value)}
                    className="text-center"
                    disabled={isLoading}
                  />
                  {error && (
                    <p className="text-sm text-destructive text-center">{error}</p>
                  )}
                </div>
                <Button
                  type="submit"
                  className="w-full"
                  size="lg"
                  disabled={!url.trim() || isLoading}
                >
                  {isLoading ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Connecting...
                    </>
                  ) : (
                    <>
                      Connect
                      <ArrowRight className="ml-2 h-4 w-4" />
                    </>
                  )}
                </Button>
              </form>
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  );
}
