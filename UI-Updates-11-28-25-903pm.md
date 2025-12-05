# UI Updates - November 28, 2025 @ 9:03 PM

## Overview

Expand Pivot 5 post generation to support multiple platforms with platform-specific formatting, and create a unified dashboard for managing all social posts.

---

## 1. LinkedIn Integration

### Caption Style
- **Professional tone** appropriate for LinkedIn audience
- More business-focused language
- Can include industry insights/takeaways
- Hashtags optimized for LinkedIn visibility

### Image Specifications
- **Dimensions:** 1200x627 pixels (LinkedIn recommended)
- Same content as Instagram/Facebook slides, resized for LinkedIn format
- Maintain visual consistency across platforms

### Technical Requirements
- New Supabase Edge Function variant or parameter for LinkedIn dimensions
- Platform-specific caption generation in GPT prompt
- Store LinkedIn-specific slides in `base_slides` or separate field

---

## 2. New Dashboard UI

### Navigation Structure
```
┌─────────────────────────────────────────┐
│  [Home]  [Logs]                         │
└─────────────────────────────────────────┘
```

### Home Tab - Platform Cards

Three cards displayed horizontally:

```
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│    [X icon]     │  │   [FB icon]     │  │  [LinkedIn]     │
│   Twitter/X     │  │    Facebook     │  │    LinkedIn     │
│                 │  │                 │  │                 │
│ [Generate Now]  │  │ [Generate Now]  │  │ [Generate Now]  │
└─────────────────┘  └─────────────────┘  └─────────────────┘
```

**Card Details:**
- Platform icon (use X icon for Twitter, NOT old Twitter bird)
- Platform name
- "Generate Now" button
- Status indicator (connected/not connected)

### Recent Posts Section

Display last 3 posts per platform as cards:

```
Recent Posts
─────────────────────────────────────────────────────────
┌──────────┐  ┌──────────┐  ┌──────────┐
│ Post 1   │  │ Post 2   │  │ Post 3   │
│ Nov 28   │  │ Nov 27   │  │ Nov 26   │
│ [thumb]  │  │ [thumb]  │  │ [thumb]  │
│ Status   │  │ Status   │  │ Status   │
└──────────┘  └──────────┘  └──────────┘

                                    [Show All →]
```

**Post Card Details:**
- Thumbnail of first slide
- Date created
- Status badge (published, pending, failed)
- Platform icon
- Link to published URL if available

### Logs Tab

Display execution logs and errors:

```
Logs
─────────────────────────────────────────────────────────
┌─────────────────────────────────────────────────────────┐
│ [timestamp] INFO: Fetching stories from Airtable...     │
│ [timestamp] INFO: Processing 6 carousel slides...       │
│ [timestamp] SUCCESS: Post generated for Twitter/X       │
│ [timestamp] ERROR: LinkedIn generation failed - ...     │
└─────────────────────────────────────────────────────────┘

[Clear Logs]  [Export]
```

**Log Features:**
- Timestamp for each entry
- Log level (INFO, SUCCESS, ERROR, WARNING)
- Color-coded by level
- Filterable by platform/level
- Exportable for debugging

---

## 3. Technical Implementation

### Backend Changes

1. **New endpoint:** `POST /api/pivot5/generate/{platform}`
   - Accepts platform parameter: `instagram`, `facebook`, `linkedin`, `twitter`
   - Returns platform-specific formatted content

2. **Caption generation:**
   - Platform-aware prompt in `generate_caption_with_gpt5()`
   - Different tone/style per platform

3. **Image dimensions:**
   - Instagram/Facebook: 1080x1350 (4:5 ratio)
   - LinkedIn: 1200x627
   - Twitter/X: 1200x675 (or 1200x627 for consistency)

### Frontend Changes

1. **New dashboard page:** `/dashboard`
   - Replace or augment `/pivot5` page
   - Platform selection cards
   - Recent posts grid

2. **New logs page:** `/logs`
   - Real-time log display
   - WebSocket or polling for updates

3. **Components needed:**
   - `PlatformCard` - Generate button per platform
   - `RecentPostCard` - Post thumbnail with status
   - `LogViewer` - Scrollable log display
   - `TabNavigation` - Home/Logs tabs

### Database Schema Updates

Consider adding:
- `platform` field to `social_posts` table (if not exists)
- `linkedin_slides` array for LinkedIn-specific images
- `platform_captions` object for per-platform captions

---

## 4. Priority Order

1. **Phase 1:** LinkedIn caption generation (backend)
2. **Phase 2:** LinkedIn image dimensions (Edge Function update)
3. **Phase 3:** Dashboard UI with platform cards
4. **Phase 4:** Recent posts display
5. **Phase 5:** Logs page

---

## 5. Assets Needed

- X (Twitter) icon - current black X logo
- Facebook icon - blue F logo
- LinkedIn icon - blue "in" logo
- Status badges (published, pending, failed)

---

## Notes

- Keep Instagram/Facebook flow working as-is
- LinkedIn should be additive, not replacing existing functionality
- Consider unified generation that creates all platforms at once (future enhancement)
