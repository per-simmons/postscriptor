"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Switch } from "@/components/ui/switch";
import { Separator } from "@/components/ui/separator";
import { Progress } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  ChartConfig,
  ChartContainer,
} from "@/components/ui/chart";
import { Area, AreaChart, Bar, BarChart } from "recharts";
import {
  Rss,
  Instagram,
  MoreHorizontal,
  Plus,
  Search,
  Settings,
  Check,
  X,
  Clock,
  Send,
  Eye,
  Trash2,
  Edit,
  RefreshCw,
  ChevronLeft,
  ChevronRight,
  Loader2,
  AlertCircle,
  CheckCircle2,
  Link,
  Image,
  LayoutGrid,
  List,
} from "lucide-react";

// Sample data
const chartData = [
  { day: "Mon", posts: 3 },
  { day: "Tue", posts: 5 },
  { day: "Wed", posts: 2 },
  { day: "Thu", posts: 7 },
  { day: "Fri", posts: 4 },
  { day: "Sat", posts: 1 },
  { day: "Sun", posts: 6 },
];

const chartConfig = {
  posts: { label: "Posts", color: "var(--primary)" },
} satisfies ChartConfig;

export default function ComponentShowcase() {
  const [isLoading, setIsLoading] = useState(false);
  const [activeSlide, setActiveSlide] = useState(0);

  const simulateLoading = () => {
    setIsLoading(true);
    setTimeout(() => setIsLoading(false), 2000);
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="sticky top-0 z-50 border-b bg-background/95 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-6">
          <div className="flex items-center gap-6">
            <h1 className="text-xl font-bold">Postscriptor</h1>
            <nav className="hidden md:flex items-center gap-4">
              <Button variant="ghost" size="sm">Dashboard</Button>
              <Button variant="ghost" size="sm">Feeds</Button>
              <Button variant="ghost" size="sm">Posts</Button>
              <Button variant="ghost" size="sm">Settings</Button>
            </nav>
          </div>
          <div className="flex items-center gap-3">
            <Button variant="outline" size="sm">
              <Plus className="mr-2 h-4 w-4" />
              Add Feed
            </Button>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" size="icon">
                  <Avatar className="h-8 w-8">
                    <AvatarFallback>PS</AvatarFallback>
                  </Avatar>
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuLabel>My Account</DropdownMenuLabel>
                <DropdownMenuSeparator />
                <DropdownMenuItem>Profile</DropdownMenuItem>
                <DropdownMenuItem>Settings</DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem>Log out</DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-12 p-6">
        {/* Section: Stats Overview */}
        <section className="space-y-4">
          <h2 className="text-2xl font-bold">Dashboard Stats</h2>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
            <Card>
              <CardHeader className="pb-2">
                <CardDescription>Active Feeds</CardDescription>
                <CardTitle className="text-3xl">12</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-xs text-muted-foreground">+2 this week</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardDescription>Pending Approval</CardDescription>
                <CardTitle className="text-3xl">8</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-xs text-muted-foreground">3 ready to publish</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardDescription>Published This Week</CardDescription>
                <CardTitle className="text-3xl">24</CardTitle>
              </CardHeader>
              <CardContent>
                <ChartContainer config={chartConfig} className="h-[60px] w-full">
                  <BarChart data={chartData}>
                    <Bar dataKey="posts" fill="var(--primary)" radius={2} />
                  </BarChart>
                </ChartContainer>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardDescription>Connected Platforms</CardDescription>
                <CardTitle className="text-3xl">3</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex gap-2">
                  <Badge variant="outline">Instagram</Badge>
                  <Badge variant="outline">TikTok</Badge>
                  <Badge variant="outline">LinkedIn</Badge>
                </div>
              </CardContent>
            </Card>
          </div>
        </section>

        <Separator />

        {/* Section: Feed Cards */}
        <section className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-2xl font-bold">Feed Cards</h2>
            <div className="flex gap-2">
              <Button variant="outline" size="icon">
                <LayoutGrid className="h-4 w-4" />
              </Button>
              <Button variant="ghost" size="icon">
                <List className="h-4 w-4" />
              </Button>
            </div>
          </div>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {/* Active Feed */}
            <Card>
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
                      <Rss className="h-5 w-5 text-primary" />
                    </div>
                    <div>
                      <CardTitle className="text-base">Morning Brew</CardTitle>
                      <CardDescription>Daily business news</CardDescription>
                    </div>
                  </div>
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="ghost" size="icon" className="h-8 w-8">
                        <MoreHorizontal className="h-4 w-4" />
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end">
                      <DropdownMenuItem><Edit className="mr-2 h-4 w-4" /> Edit</DropdownMenuItem>
                      <DropdownMenuItem><RefreshCw className="mr-2 h-4 w-4" /> Poll Now</DropdownMenuItem>
                      <DropdownMenuSeparator />
                      <DropdownMenuItem className="text-destructive">
                        <Trash2 className="mr-2 h-4 w-4" /> Delete
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">Last polled</span>
                  <span>2 hours ago</span>
                </div>
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">Posts processed</span>
                  <span>156</span>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant="secondary" className="gap-1">
                    <CheckCircle2 className="h-3 w-3" /> Active
                  </Badge>
                  <Badge variant="outline">Auto-publish</Badge>
                </div>
              </CardContent>
              <CardFooter className="gap-2">
                <Button size="sm" className="flex-1">
                  <RefreshCw className="mr-2 h-4 w-4" /> Poll
                </Button>
                <Button size="sm" variant="outline" className="flex-1">
                  <Settings className="mr-2 h-4 w-4" /> Settings
                </Button>
              </CardFooter>
            </Card>

            {/* Feed with pending posts */}
            <Card>
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
                      <Rss className="h-5 w-5 text-primary" />
                    </div>
                    <div>
                      <CardTitle className="text-base">The Hustle</CardTitle>
                      <CardDescription>Tech & business</CardDescription>
                    </div>
                  </div>
                  <Badge>3 pending</Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">Last polled</span>
                  <span>30 min ago</span>
                </div>
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">Posts processed</span>
                  <span>89</span>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant="secondary" className="gap-1">
                    <CheckCircle2 className="h-3 w-3" /> Active
                  </Badge>
                </div>
              </CardContent>
              <CardFooter>
                <Button size="sm" className="w-full">
                  Review 3 Posts
                </Button>
              </CardFooter>
            </Card>

            {/* Paused Feed */}
            <Card className="opacity-75">
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-muted">
                      <Rss className="h-5 w-5 text-muted-foreground" />
                    </div>
                    <div>
                      <CardTitle className="text-base">Stratechery</CardTitle>
                      <CardDescription>Tech analysis</CardDescription>
                    </div>
                  </div>
                  <Badge variant="outline">Paused</Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">Last polled</span>
                  <span>3 days ago</span>
                </div>
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">Posts processed</span>
                  <span>42</span>
                </div>
              </CardContent>
              <CardFooter>
                <Button size="sm" variant="outline" className="w-full">
                  Resume Feed
                </Button>
              </CardFooter>
            </Card>
          </div>
        </section>

        <Separator />

        {/* Section: Post Queue */}
        <section className="space-y-4">
          <h2 className="text-2xl font-bold">Post Approval Queue</h2>
          <Tabs defaultValue="pending">
            <TabsList>
              <TabsTrigger value="pending">Pending (8)</TabsTrigger>
              <TabsTrigger value="approved">Approved (3)</TabsTrigger>
              <TabsTrigger value="published">Published (24)</TabsTrigger>
            </TabsList>
            <TabsContent value="pending" className="space-y-4">
              {/* Post Card - Expanded */}
              <Card>
                <CardHeader>
                  <div className="flex items-start justify-between">
                    <div>
                      <Badge variant="outline" className="mb-2">Morning Brew</Badge>
                      <CardTitle>5 AI Trends Reshaping Business in 2025</CardTitle>
                      <CardDescription className="mt-1">
                        10 slides generated • Created 2 hours ago
                      </CardDescription>
                    </div>
                    <div className="flex gap-2">
                      <Button size="sm" variant="outline">
                        <Eye className="mr-2 h-4 w-4" /> Preview
                      </Button>
                      <Button size="sm" variant="outline">
                        <Edit className="mr-2 h-4 w-4" /> Edit
                      </Button>
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  {/* Carousel Preview */}
                  <div className="space-y-4">
                    <div className="relative aspect-square max-w-md rounded-lg border bg-muted/50 p-6">
                      <div className="flex h-full flex-col items-center justify-center text-center">
                        <p className="text-lg font-semibold">Slide {activeSlide + 1} of 10</p>
                        <p className="mt-2 text-sm text-muted-foreground">
                          AI is transforming how businesses operate...
                        </p>
                      </div>
                      <div className="absolute bottom-4 left-1/2 flex -translate-x-1/2 gap-1">
                        {Array.from({ length: 10 }).map((_, i) => (
                          <button
                            key={i}
                            onClick={() => setActiveSlide(i)}
                            className={`h-1.5 w-1.5 rounded-full transition-colors ${
                              i === activeSlide ? "bg-primary" : "bg-muted-foreground/30"
                            }`}
                          />
                        ))}
                      </div>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="absolute left-2 top-1/2 -translate-y-1/2"
                        onClick={() => setActiveSlide(Math.max(0, activeSlide - 1))}
                      >
                        <ChevronLeft className="h-4 w-4" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="absolute right-2 top-1/2 -translate-y-1/2"
                        onClick={() => setActiveSlide(Math.min(9, activeSlide + 1))}
                      >
                        <ChevronRight className="h-4 w-4" />
                      </Button>
                    </div>

                    {/* Caption */}
                    <div className="space-y-2">
                      <Label>Caption</Label>
                      <Textarea
                        defaultValue="AI isn't just changing tech—it's reshaping entire industries. Here are the 5 trends you need to know..."
                        className="min-h-[80px]"
                      />
                    </div>

                    {/* Hashtags */}
                    <div className="space-y-2">
                      <Label>Hashtags</Label>
                      <div className="flex flex-wrap gap-2">
                        {["#AI", "#Business", "#Tech", "#Future", "#Innovation"].map((tag) => (
                          <Badge key={tag} variant="secondary" className="gap-1">
                            {tag}
                            <button className="ml-1 hover:text-destructive">
                              <X className="h-3 w-3" />
                            </button>
                          </Badge>
                        ))}
                        <Button variant="outline" size="sm">
                          <Plus className="mr-1 h-3 w-3" /> Add
                        </Button>
                      </div>
                    </div>

                    {/* Platform Selection */}
                    <div className="space-y-2">
                      <Label>Publish to</Label>
                      <div className="flex gap-4">
                        <label className="flex items-center gap-2">
                          <Switch defaultChecked />
                          <span>Instagram</span>
                        </label>
                        <label className="flex items-center gap-2">
                          <Switch defaultChecked />
                          <span>TikTok</span>
                        </label>
                        <label className="flex items-center gap-2">
                          <Switch />
                          <span>LinkedIn</span>
                        </label>
                      </div>
                    </div>
                  </div>
                </CardContent>
                <CardFooter className="justify-between border-t pt-4">
                  <Button variant="ghost" className="text-destructive">
                    <Trash2 className="mr-2 h-4 w-4" /> Reject
                  </Button>
                  <div className="flex gap-2">
                    <Dialog>
                      <DialogTrigger asChild>
                        <Button variant="outline">
                          <Clock className="mr-2 h-4 w-4" /> Schedule
                        </Button>
                      </DialogTrigger>
                      <DialogContent>
                        <DialogHeader>
                          <DialogTitle>Schedule Post</DialogTitle>
                          <DialogDescription>
                            Choose when to publish this carousel.
                          </DialogDescription>
                        </DialogHeader>
                        <div className="space-y-4 py-4">
                          <div className="space-y-2">
                            <Label>Date & Time</Label>
                            <Input type="datetime-local" />
                          </div>
                        </div>
                        <DialogFooter>
                          <Button variant="outline">Cancel</Button>
                          <Button>Schedule</Button>
                        </DialogFooter>
                      </DialogContent>
                    </Dialog>
                    <Button>
                      <Check className="mr-2 h-4 w-4" /> Approve
                    </Button>
                  </div>
                </CardFooter>
              </Card>

              {/* Compact Post List */}
              <Card>
                <CardContent className="p-0">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Title</TableHead>
                        <TableHead>Source</TableHead>
                        <TableHead>Slides</TableHead>
                        <TableHead>Created</TableHead>
                        <TableHead className="text-right">Actions</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      <TableRow>
                        <TableCell className="font-medium">The Future of Remote Work</TableCell>
                        <TableCell><Badge variant="outline">The Hustle</Badge></TableCell>
                        <TableCell>8</TableCell>
                        <TableCell>1 hour ago</TableCell>
                        <TableCell className="text-right">
                          <div className="flex justify-end gap-2">
                            <Button size="sm" variant="ghost">Preview</Button>
                            <Button size="sm">Approve</Button>
                          </div>
                        </TableCell>
                      </TableRow>
                      <TableRow>
                        <TableCell className="font-medium">Why Startups Are Betting on AI</TableCell>
                        <TableCell><Badge variant="outline">Morning Brew</Badge></TableCell>
                        <TableCell>6</TableCell>
                        <TableCell>3 hours ago</TableCell>
                        <TableCell className="text-right">
                          <div className="flex justify-end gap-2">
                            <Button size="sm" variant="ghost">Preview</Button>
                            <Button size="sm">Approve</Button>
                          </div>
                        </TableCell>
                      </TableRow>
                    </TableBody>
                  </Table>
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </section>

        <Separator />

        {/* Section: Add Feed Form */}
        <section className="space-y-4">
          <h2 className="text-2xl font-bold">Add New Feed</h2>
          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Discover Feed</CardTitle>
                <CardDescription>
                  Enter a newsletter URL and we'll automatically detect the RSS feed
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="newsletter-url">Newsletter URL</Label>
                  <div className="flex gap-2">
                    <div className="relative flex-1">
                      <Link className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                      <Input
                        id="newsletter-url"
                        placeholder="https://newsletter.example.com"
                        className="pl-9"
                      />
                    </div>
                    <Button onClick={simulateLoading} disabled={isLoading}>
                      {isLoading ? (
                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      ) : (
                        <Search className="mr-2 h-4 w-4" />
                      )}
                      Discover
                    </Button>
                  </div>
                </div>

                {/* Discovery Result */}
                <div className="rounded-lg border bg-muted/50 p-4">
                  <div className="flex items-start gap-3">
                    <CheckCircle2 className="mt-0.5 h-5 w-5 text-green-500" />
                    <div className="flex-1">
                      <p className="font-medium">Feed discovered!</p>
                      <p className="text-sm text-muted-foreground">
                        Morning Brew - Daily business news
                      </p>
                      <p className="mt-1 text-xs text-muted-foreground">
                        https://morningbrew.com/feed.xml
                      </p>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Feed Settings</CardTitle>
                <CardDescription>
                  Configure how posts are generated from this feed
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label>Carousel Style</Label>
                  <Select defaultValue="minimal">
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="minimal">Minimal</SelectItem>
                      <SelectItem value="bold">Bold</SelectItem>
                      <SelectItem value="elegant">Elegant</SelectItem>
                      <SelectItem value="vibrant">Vibrant</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label>Max Slides</Label>
                  <Select defaultValue="10">
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="5">5 slides</SelectItem>
                      <SelectItem value="8">8 slides</SelectItem>
                      <SelectItem value="10">10 slides</SelectItem>
                      <SelectItem value="15">15 slides</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label>Platforms</Label>
                  <div className="flex flex-wrap gap-4">
                    <label className="flex items-center gap-2">
                      <Switch defaultChecked />
                      <span>Instagram</span>
                    </label>
                    <label className="flex items-center gap-2">
                      <Switch />
                      <span>TikTok</span>
                    </label>
                    <label className="flex items-center gap-2">
                      <Switch />
                      <span>LinkedIn</span>
                    </label>
                  </div>
                </div>

                <div className="flex items-center justify-between rounded-lg border p-4">
                  <div>
                    <p className="font-medium">Auto-publish</p>
                    <p className="text-sm text-muted-foreground">
                      Automatically publish without approval
                    </p>
                  </div>
                  <Switch />
                </div>
              </CardContent>
              <CardFooter>
                <Button className="w-full">
                  <Plus className="mr-2 h-4 w-4" /> Add Feed
                </Button>
              </CardFooter>
            </Card>
          </div>
        </section>

        <Separator />

        {/* Section: Platform Connections */}
        <section className="space-y-4">
          <h2 className="text-2xl font-bold">Platform Connections</h2>
          <div className="grid gap-4 md:grid-cols-3">
            {/* Connected */}
            <Card>
              <CardContent className="pt-6">
                <div className="flex items-center gap-4">
                  <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-gradient-to-br from-purple-500 to-pink-500">
                    <Instagram className="h-6 w-6 text-white" />
                  </div>
                  <div className="flex-1">
                    <p className="font-medium">Instagram</p>
                    <p className="text-sm text-muted-foreground">@yourbrand</p>
                  </div>
                  <Badge variant="secondary" className="gap-1">
                    <CheckCircle2 className="h-3 w-3" /> Connected
                  </Badge>
                </div>
              </CardContent>
              <CardFooter className="border-t">
                <Button variant="ghost" size="sm" className="w-full text-destructive">
                  Disconnect
                </Button>
              </CardFooter>
            </Card>

            {/* Not Connected */}
            <Card>
              <CardContent className="pt-6">
                <div className="flex items-center gap-4">
                  <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-muted">
                    <svg className="h-6 w-6" viewBox="0 0 24 24" fill="currentColor">
                      <path d="M19.59 6.69a4.83 4.83 0 0 1-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 0 1-5.2 1.74 2.89 2.89 0 0 1 2.31-4.64 2.93 2.93 0 0 1 .88.13V9.4a6.84 6.84 0 0 0-1-.05A6.33 6.33 0 0 0 5 20.1a6.34 6.34 0 0 0 10.86-4.43v-7a8.16 8.16 0 0 0 4.77 1.52v-3.4a4.85 4.85 0 0 1-1-.1z"/>
                    </svg>
                  </div>
                  <div className="flex-1">
                    <p className="font-medium">TikTok</p>
                    <p className="text-sm text-muted-foreground">Not connected</p>
                  </div>
                </div>
              </CardContent>
              <CardFooter className="border-t">
                <Button size="sm" className="w-full">
                  Connect
                </Button>
              </CardFooter>
            </Card>

            {/* Reconnect needed */}
            <Card className="border-destructive/50">
              <CardContent className="pt-6">
                <div className="flex items-center gap-4">
                  <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-blue-600">
                    <svg className="h-6 w-6 text-white" viewBox="0 0 24 24" fill="currentColor">
                      <path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 0 1-2.063-2.065 2.064 2.064 0 1 1 2.063 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/>
                    </svg>
                  </div>
                  <div className="flex-1">
                    <p className="font-medium">LinkedIn</p>
                    <p className="text-sm text-destructive">Reconnection needed</p>
                  </div>
                  <AlertCircle className="h-5 w-5 text-destructive" />
                </div>
              </CardContent>
              <CardFooter className="border-t">
                <Button size="sm" variant="outline" className="w-full">
                  Reconnect
                </Button>
              </CardFooter>
            </Card>
          </div>
        </section>

        <Separator />

        {/* Section: Loading & Empty States */}
        <section className="space-y-4">
          <h2 className="text-2xl font-bold">Loading & Empty States</h2>
          <div className="grid gap-4 md:grid-cols-3">
            {/* Loading Card */}
            <Card>
              <CardHeader>
                <Skeleton className="h-4 w-24" />
                <Skeleton className="h-6 w-48" />
              </CardHeader>
              <CardContent className="space-y-3">
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-3/4" />
                <Skeleton className="h-4 w-1/2" />
              </CardContent>
              <CardFooter>
                <Skeleton className="h-9 w-full" />
              </CardFooter>
            </Card>

            {/* Empty State */}
            <Card className="md:col-span-2">
              <CardContent className="flex flex-col items-center justify-center py-12 text-center">
                <div className="flex h-16 w-16 items-center justify-center rounded-full bg-muted">
                  <Rss className="h-8 w-8 text-muted-foreground" />
                </div>
                <h3 className="mt-4 text-lg font-semibold">No feeds yet</h3>
                <p className="mt-2 max-w-sm text-sm text-muted-foreground">
                  Add your first newsletter feed to start generating carousel posts automatically.
                </p>
                <Button className="mt-4">
                  <Plus className="mr-2 h-4 w-4" /> Add Your First Feed
                </Button>
              </CardContent>
            </Card>
          </div>
        </section>

        <Separator />

        {/* Section: Processing States */}
        <section className="space-y-4">
          <h2 className="text-2xl font-bold">Processing States</h2>
          <div className="grid gap-4 md:grid-cols-2">
            {/* Processing */}
            <Card>
              <CardHeader>
                <div className="flex items-center gap-3">
                  <Loader2 className="h-5 w-5 animate-spin text-primary" />
                  <div>
                    <CardTitle className="text-base">Processing Newsletter</CardTitle>
                    <CardDescription>Extracting content and generating slides...</CardDescription>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex justify-between text-sm">
                    <span>Progress</span>
                    <span>65%</span>
                  </div>
                  <Progress value={65} />
                  <p className="text-xs text-muted-foreground">
                    Step 3 of 4: Generating carousel slides
                  </p>
                </div>
              </CardContent>
            </Card>

            {/* Error State */}
            <Card className="border-destructive/50">
              <CardHeader>
                <div className="flex items-center gap-3">
                  <AlertCircle className="h-5 w-5 text-destructive" />
                  <div>
                    <CardTitle className="text-base">Processing Failed</CardTitle>
                    <CardDescription>Unable to extract content from newsletter</CardDescription>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-muted-foreground">
                  The newsletter format wasn't recognized. This might be a paywalled or unsupported format.
                </p>
              </CardContent>
              <CardFooter className="gap-2">
                <Button variant="outline" size="sm">View Details</Button>
                <Button size="sm">
                  <RefreshCw className="mr-2 h-4 w-4" /> Retry
                </Button>
              </CardFooter>
            </Card>
          </div>
        </section>

        <Separator />

        {/* Section: All Button Variants */}
        <section className="space-y-4">
          <h2 className="text-2xl font-bold">Button Variants</h2>
          <Card>
            <CardContent className="space-y-6 pt-6">
              <div className="space-y-2">
                <Label>Variants</Label>
                <div className="flex flex-wrap gap-3">
                  <Button>Primary</Button>
                  <Button variant="secondary">Secondary</Button>
                  <Button variant="outline">Outline</Button>
                  <Button variant="ghost">Ghost</Button>
                  <Button variant="destructive">Destructive</Button>
                  <Button variant="link">Link</Button>
                </div>
              </div>
              <div className="space-y-2">
                <Label>Sizes</Label>
                <div className="flex flex-wrap items-center gap-3">
                  <Button size="sm">Small</Button>
                  <Button size="default">Default</Button>
                  <Button size="lg">Large</Button>
                  <Button size="icon"><Plus className="h-4 w-4" /></Button>
                </div>
              </div>
              <div className="space-y-2">
                <Label>With Icons</Label>
                <div className="flex flex-wrap gap-3">
                  <Button><Plus className="mr-2 h-4 w-4" /> Add Feed</Button>
                  <Button variant="outline"><Settings className="mr-2 h-4 w-4" /> Settings</Button>
                  <Button variant="secondary"><Send className="mr-2 h-4 w-4" /> Publish</Button>
                  <Button variant="destructive"><Trash2 className="mr-2 h-4 w-4" /> Delete</Button>
                </div>
              </div>
              <div className="space-y-2">
                <Label>States</Label>
                <div className="flex flex-wrap gap-3">
                  <Button disabled>Disabled</Button>
                  <Button disabled>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" /> Loading
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </section>

        <Separator />

        {/* Section: All Badge Variants */}
        <section className="space-y-4">
          <h2 className="text-2xl font-bold">Badge Variants</h2>
          <Card>
            <CardContent className="space-y-4 pt-6">
              <div className="flex flex-wrap gap-3">
                <Badge>Default</Badge>
                <Badge variant="secondary">Secondary</Badge>
                <Badge variant="outline">Outline</Badge>
                <Badge variant="destructive">Destructive</Badge>
              </div>
              <div className="flex flex-wrap gap-3">
                <Badge variant="secondary" className="gap-1">
                  <CheckCircle2 className="h-3 w-3" /> Active
                </Badge>
                <Badge variant="outline" className="gap-1">
                  <Clock className="h-3 w-3" /> Pending
                </Badge>
                <Badge variant="destructive" className="gap-1">
                  <AlertCircle className="h-3 w-3" /> Error
                </Badge>
                <Badge className="gap-1">
                  <Send className="h-3 w-3" /> Published
                </Badge>
              </div>
            </CardContent>
          </Card>
        </section>
      </main>
    </div>
  );
}
