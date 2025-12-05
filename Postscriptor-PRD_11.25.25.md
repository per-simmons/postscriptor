  
---

# Postscriptor – MVP PRD

**Ghost → Airtable → n8n social image pipeline**

## 1\. Summary

Build a small, test-only backend called **Postscriptor**.

Given a Ghost newsletter issue (from a single test publication), the system will:

1. Fetch the latest issue from   
     
2. Generate 2–3 social post variants (caption \+ image URL).  
     
3. Store everything in Airtable in a structured way.  
     
4. Run an n8n workflow that:  
     
   * Takes the raw image URL  
   * Creates resized variants for social  
   * Updates Airtable with the resized URLs  
   * (Optionally) refines / generates captions via LLM

No UI, no multi-user, no auth. This is a lab environment for us only.

Claude Code’s job: **use the `n8n-mcp` server and `n8n-mcp-documentation` to generate the n8n workflow, plus any small scripts/configs needed**.

---

## 2\. Goals & Non-goals

### Goals

* Single Ghost publication → automatically turned into:

  * `Newsletters` records in Airtable
  * `Social_Posts` records in Airtable


* Each social post has:  
    
  * Platform  
  * Caption  
  * Raw image URL  
  * Resized image URLs (after n8n flow runs)


* Implementation is simple enough to get to MVP quickly.

### Non-goals (for this MVP)

* No user-facing UI or dashboard.
* No authentication / multi-tenant.
* No posting to social networks yet (no Ayrshare in v0).

(We can add Ayrshare later.)

---

## 3\. System components

1. **Ghost CMS API**

   * Source of newsletter issues.
   * Single publication: "Under Cultivation" (gardening newsletter).
   * API URL: `https://under-cultivation.ghost.io`
   * Supports both Content API (read) and Admin API (read/write).



2. **Airtable**

   * Serves as our simple database.
   * One base, two tables: `Newsletter_Inputs`, `Social_Post_Outputs`.



3. **n8n**

   * Orchestrator for the whole flow.
   * Workflow created/updated via **n8n MCP** by Claude Code.



4. **LLM (OpenAI / Claude)**

   * Used inside n8n to generate social captions from Ghost content.



5. **Image resizer**

   * For MVP, assume **Cloudinary**-style HTTP resize or ANY simple HTTP-accessible resizer.
   * n8n will call it using HTTP nodes.

---

## 4\. External services & environment

Claude Code should **not hard-code secrets**. Use env vars or config.

### Environment variables (to be set manually)

* `GHOST_API_URL` = `https://under-cultivation.ghost.io`
* `GHOST_CONTENT_API_KEY` – Ghost Content API key (read-only access).
* `GHOST_ADMIN_API_KEY` – Ghost Admin API key (format: `{id}:{secret}`).
* `AIRTABLE_API_KEY`
* `AIRTABLE_BASE_ID`
* `AIRTABLE_NEWSLETTER_INPUTS_TABLE` = `"Newsletter_Inputs"`
* `AIRTABLE_SOCIAL_POST_OUTPUTS_TABLE` = `"Social_Post_Outputs"`
* `CLOUDINARY_BASE_URL` (or other resizer base URL as needed)
* `LLM_API_KEY` (OpenAI or Anthropic; whichever you call from n8n)

### Ghost API Configuration

**API URL:** `https://under-cultivation.ghost.io`

**Content API Key:** `afdc8fd1ffb74aca09c80272a2`
- Used for reading published posts
- Endpoint: `GET /ghost/api/content/posts/?key={CONTENT_API_KEY}`

**Admin API Key:** `692644aa9c2ee9000155f71a:3915337ad80ecbee12aa5b811d25919c4f130c73cae6922630196811c8f0edc0`
- Format: `{id}:{secret}`
- Used for creating/updating posts
- Requires JWT authentication (sign with HS256 using the secret)
- Endpoint: `POST /ghost/api/admin/posts/`

**JWT Token Generation (for Admin API):**
```javascript
const jwt = require('jsonwebtoken');

const [id, secret] = GHOST_ADMIN_API_KEY.split(':');
const token = jwt.sign({}, Buffer.from(secret, 'hex'), {
  keyid: id,
  algorithm: 'HS256',
  expiresIn: '5m',
  audience: '/admin/'
});
```

Claude: assume these env vars exist and use them in HTTP nodes / code.

---

## 5\. Data model (Airtable schema)

**Base name:** `Postscriptor MVP`
**Base ID:** `appSs0mXKH0d9LOyO`

See **Section 13** for detailed table schemas (Newsletter_Inputs and Social_Post_Outputs).

Claude: when creating Airtable nodes, use the table & field names from Section 13.

---

## 6\. End-to-end flow (high level)

**Trigger:** Airtable Trigger in n8n (watches for `publish_status="ready"`)

### Primary Flow (Ghost → Airtable → Social Images)

1. **Create newsletter in Ghost** (via Admin API or manually).
2. **Sync to Airtable:** External process or webhook populates `Newsletter_Inputs` table.
3. **Set `publish_status="ready"`** to trigger n8n workflow.
4. **n8n processes the record:**
   * Downloads source image
   * Resizes to 4:5 for Instagram (1080x1350)
   * Generates SVG overlay with headline
   * Converts SVG to PNG via Cloudinary
   * Creates output record in `Social_Post_Outputs`

At the end, Airtable will contain:

* One `Newsletter_Inputs` row for the source content.
* One or more `Social_Post_Outputs` rows with processed images and captions.

---

## 7\. Detailed n8n workflow spec

Claude: use `n8n-mcp-documentation` to build this workflow via the MCP.

### Workflow: `Postscriptor` (ID: `gZTousYypgIk7tQf`)

See **Section 15.5** for the current simplified workflow nodes.

### Ghost Admin API Integration (for creating posts)

**Node – Create Ghost Post (Draft)**

* Type: HTTP Request
* Method: `POST`
* URL: `https://under-cultivation.ghost.io/ghost/api/admin/posts/`
* Headers:
  * `Authorization: Ghost {{JWT_TOKEN}}`
  * `Content-Type: application/json`
* Body:
```json
{
  "posts": [{
    "title": "Newsletter Title",
    "lexical": "{\"root\":{\"children\":[{\"children\":[{\"text\":\"Content here\"}],\"type\":\"paragraph\"}],\"type\":\"root\"}}",
    "status": "draft"
  }]
}
```

**Note:** The JWT token must be generated from the Admin API key using HS256 algorithm. See Section 4 for details.

### Ghost Content API Integration (for reading posts)

**Node – Get Ghost Posts**

* Type: HTTP Request
* Method: `GET`
* URL: `https://under-cultivation.ghost.io/ghost/api/content/posts/?key=afdc8fd1ffb74aca09c80272a2`
* Response includes: `id`, `title`, `slug`, `html`, `feature_image`, `published_at`

---

## 8\. Implementation notes for Claude Code

* Use the **n8n MCP** and refer to `n8n-mcp-documentation` for:

  * Updating the `Postscriptor` workflow (`gZTousYypgIk7tQf`).
  * Adding nodes (HTTP, Airtable, Function, etc.).
  * Connecting node outputs to inputs.


* Prefer configuration via environment variables over hard-coding:

  * Use generic names like `process.env.GHOST_ADMIN_API_KEY` if you generate any helper code.


* Keep prompts and mapping logic small and well-commented so we can tweak them manually if needed.

---

## 9\. Testing & verification

Add a simple test checklist:

1. Create a test record in `Newsletter_Inputs` with headline and image URL.

2. Set `publish_status="ready"` to trigger n8n workflow.

3. Confirm:
   * Workflow executes successfully in n8n.
   * One new `Social_Post_Outputs` row appears.

4. Check that:
   * `resized_image_url` is populated with the final PNG.
   * `headline_used` matches the input headline.
   * `status` is `"ready"`.

If any HTTP call fails, capture `error_message` on the relevant `Social_Post_Outputs` row.

---

## 10\. Future extensions (not required now)

* Add Ayrshare node to create scheduled social posts from `Social_Post_Outputs`.
* Add support for multiple Ghost publications (multi-tenant).
* Add Ghost webhook integration to automatically trigger when posts are published.
* Add a small REST API to fetch ready posts by newsletter or date.
* Generate posts for other content sources (Substack, RSS feeds).

---

## 11\. Possible gaps / suggestions

Things you might want to decide before or during build:

1. **Image source**

   * For MVP, is a single static placeholder fine, or do you want to wire a real provider (Unsplash / Pexels / Midjourney / DALL·E)?
   * If yes, add another HTTP node in the loop.



2. **LLM provider**

   * Pick one and stick with it (e.g. OpenAI for now) so the workflow isn't over-generic.



3. **Plain text conversion**

   * If Ghost returns HTML, we may want a Function to strip tags and keep a clean `plain_text` field, which will make the prompt and data cleaner.



4. **Ghost → Airtable sync**

   * Options: Ghost webhooks, scheduled polling, or manual sync.
   * For MVP, manual entry in Airtable is fine.

If you're good with this, you can basically copy-paste this whole PRD into Lovable / Claude Code as the "spec," and it should know exactly what to build.

## 12\. n8n reference workflow & API access

To help the agent mirror our existing patterns, **use this n8n workflow as a structural reference**:

* **Reference Workflow ID:** `Nom7A8Ri8S5rrt4A`
* **Reference Workflow name:** `Pivot-5-Social-Post-Automation-CAROUSEL-FULL-for-reference`

**ACTIVE WORKING WORKFLOW (Postscriptor MVP):**

* **Workflow ID:** `gZTousYypgIk7tQf`
* **Workflow name:** `Postscriptor`
* **Status:** Active, to be adapted for this PRD

Claude / Lovable should:

1. Use the **n8n MCP server** (and `n8n-mcp-documentation`) or the raw n8n REST API to:

   * Fetch the definition of this workflow by ID.

   * Inspect how nodes are chained together for:

     * Channel branching (LinkedIn, X, IG, etc.)
     * Text + image handling
     * Error handling and status fields.



2. Use that workflow as **inspiration for structure and node choices** when updating the `Postscriptor` workflow:

   * Similar node types (HTTP, Function, IF, Airtable, etc.).

   * Similar naming conventions for nodes where that helps clarity.

   * Similar pattern for:

     * Taking one "content object"
     * Fanning out into multiple platform-specific social posts
     * Writing everything back to Airtable.

The goal is not to copy it 1:1, but to **mirror the architectural style** so it feels familiar and easy to maintain.

### 12.1 n8n API configuration

Assumptions for Claude:

* There is an **n8n public API token** available.  
    
* In code or MCP config, **do not hard-code the token**; expect it to be provided as:  
    
  * `N8N_API_TOKEN` (environment variable)


* n8n base URL will be provided/configured (e.g. `N8N_BASE_URL`).

When you need to look up or update workflows via API, use something like:

* `GET {{N8N_BASE_URL}}/rest/workflows/{{workflowId}}`  
* `POST {{N8N_BASE_URL}}/rest/workflows` (to create)  
* `PATCH {{N8N_BASE_URL}}/rest/workflows/{{workflowId}}` (to update)

Always:

* Send `Authorization: Bearer {{N8N_API_TOKEN}}` header.  
* Use JSON bodies.

If the MCP server already wraps this, **prefer using the MCP methods** instead of raw HTTP.

---

## 13\. Airtable base reference (Postscriptor)

An Airtable base for Postscriptor already exists:

* **Airtable base URL:** `https://airtable.com/appSs0mXKH0d9LOyO`
* **Base ID:** `appSs0mXKH0d9LOyO`

### 13.1 Two-Table Architecture

The Postscriptor workflow uses a **separation of concerns** pattern with two tables:

1. **Newsletter_Inputs** — Raw input data (text, headlines, source images)
2. **Social_Post_Outputs** — Processed outputs (resized images, captions, status)

This separation allows:
- Clean tracking of what came in vs. what was produced
- Multiple outputs per input (different platforms, versions)
- Clear audit trail for debugging

### 13.2 Newsletter_Inputs Table (INPUT)

**Table ID:** `tblOtp1fMOSHkktki`

| Field | Type | Notes |
|-------|------|-------|
| Name | Single line text | Primary field |
| newsletter_record_id | Single line text | External reference ID |
| headline | Single line text | For overlay text |
| raw_newsletter_text | Long text | Source content for captions |
| image_raw_url | URL | Source image URL |
| publish_status | Single select | **TRIGGER FIELD** - values: `ready`, `processing`, `published`, `error` |

**Workflow trigger:** When `publish_status` changes to `"ready"`

### 13.3 Social_Post_Outputs Table (OUTPUT)

**Table ID:** `tblSRQW4FGKcqPvlI`

| Field | Type | Notes |
|-------|------|-------|
| Name | Single line text | Primary field (auto-generated) |
| newsletter_record_id | Single line text | Links back to Newsletter_Inputs record |
| platform | Single select | `instagram`, `linkedin`, `x`, `facebook` |
| resized_image_url | URL | **OUTPUT:** Final processed image (4:5 for IG) |
| caption | Long text | Generated social caption |
| headline_used | Single line text | Headline applied to overlay |
| status | Single select | `processing`, `ready`, `published`, `error` |
| error_message | Long text | Error details if status=error |
| source_image_url | URL | Original image URL (for reference) |

### 13.4 Environment Variables

Use environment variables / config for Airtable:

* `AIRTABLE_API_KEY`
* `AIRTABLE_BASE_ID` = `appSs0mXKH0d9LOyO`
* `AIRTABLE_NEWSLETTER_INPUTS_TABLE` = `Newsletter_Inputs`
* `AIRTABLE_SOCIAL_POST_OUTPUTS_TABLE` = `Social_Post_Outputs`

### 13.5 Future: Ghost Sync Integration

When Ghost sync is added, a `Ghost_Posts` table can be created with:

* `ghost_post_id`
* `title`
* `slug`
* `url`
* `published_at`
* `feature_image`
* `html`
* `plain_text`
* `status`
* `social_posts` (linked records)

---

## 14\. Quick "sanity checklist" for the agent

When Claude/Lovable is done wiring this:

- [ ] `Postscriptor` workflow (`gZTousYypgIk7tQf`) is active in n8n.
- [ ] Airtable Trigger watches `Newsletter_Inputs` for `publish_status="ready"`.
- [ ] Workflow downloads source image and resizes to 4:5.
- [ ] SVG overlay with headline is generated via Supabase.
- [ ] Cloudinary converts SVG to PNG.
- [ ] Output record is created in `Social_Post_Outputs` with `resized_image_url`.
- [ ] It follows roughly the node structure / naming style of `Nom7A8Ri8S5rrt4A`.

---

You can now literally:

1. Paste the original PRD.  
2. Paste this add-on at the end.

…and tell Claude/Lovable: “Build the workflow \+ Airtable wiring exactly according to this spec.”

If you want, next step we can add a **sample LLM prompt** for the captions so you don't have to improvise that inside n8n.

---

## 15\. Revised Architecture (MVP v1)

**Important clarification:** The Ghost → Airtable ingestion is handled by a **separate process** (manual entry, webhook, or scheduled sync). This n8n workflow (`gZTousYypgIk7tQf`) starts from an **Airtable Trigger** that watches for new/ready records.

### 15.1 Actual Flow

```
[Ghost CMS] → [Manual/Webhook] → [Airtable: Newsletter_Inputs]
                                        ↓
                              [Airtable Trigger in n8n]
                                        ↓
                              [Process for Instagram ONLY]
                                        ↓
                              [Airtable: Social_Post_Outputs]
```

### 15.2 MVP Scope: Instagram Only

For the initial MVP, we are targeting **Instagram only**. LinkedIn, X, and Facebook will be added later.

### 15.3 Existing Credentials in Workflow

The `Postscriptor` workflow (`gZTousYypgIk7tQf`) already has these credentials configured:

| Service | Credential Name | Credential ID |
|---------|-----------------|---------------|
| Airtable | `Airtable Pivot Studio` | `oWcf5peCOkQe8Rem` |
| OpenAI | `OpenAi account` | `X5FLqHBUsTMRdz0w` |
| Ayrshare (Header Auth) | `Header Auth account` | `riWrDogW0Gmm9Rd5` |

### 15.4 Existing Integrations in Workflow

| Integration | Details |
|-------------|---------|
| **Airtable (Input)** | Base `appSs0mXKH0d9LOyO`, Table `tblOtp1fMOSHkktki` (Newsletter_Inputs) |
| **Airtable (Output)** | Base `appSs0mXKH0d9LOyO`, Table `tblSRQW4FGKcqPvlI` (Social_Post_Outputs) |
| **Cloudinary** | Cloud `dzocuy47k`, Upload preset `svg_2_png` |
| **Supabase** | Edge function `render_social` at `cwtuczkemxndjfifmqso.supabase.co` |
| **OpenAI** | `gpt-image-1` for resize |
| **Ayrshare** | Upload + Post endpoints (not needed for MVP) |

### 15.5 Current Workflow Nodes (Instagram Flow)

The simplified workflow (9 nodes) processes records from Newsletter_Inputs and creates outputs in Social_Post_Outputs:

1. `Airtable Trigger` — watches Newsletter_Inputs for `publish_status="ready"`
2. `Extract Data` — normalizes fields: `newsletter_record_id`, `headline`, `image_raw_url`, `raw_newsletter_text`
3. `Download Source Image` — fetches source image from URL
4. `OpenAI Resize Instagram / Facebook` — resizes to 4:5 (1080x1350)
5. `Decode 4:5` — converts base64 response to binary
6. `Generate SVG Supabase` — creates headline overlay via Supabase edge function
7. `SVG Data URI 4:5` — encodes SVG for Cloudinary
8. `Convert SVG To PNG` — Cloudinary SVG → PNG conversion
9. `Create Social Post Output` — **CREATES** record in Social_Post_Outputs table

### 15.6 Nodes Removed (MVP Simplification)

- All Facebook-specific branches
- All Ayrshare upload/post nodes
- Title card generation nodes
- Carousel assembly nodes
- Schedule date computation
- Merge nodes for multi-platform

### 15.7 Data Flow

```
Newsletter_Inputs (trigger: publish_status="ready")
    ↓
Extract Data (normalize fields)
    ↓
Download Source Image
    ↓
OpenAI Resize (4:5 @ 1080x1350)
    ↓
Decode 4:5 (base64 → binary)
    ↓
Generate SVG Overlay (Supabase)
    ↓
Convert SVG → PNG (Cloudinary)
    ↓
Create Social Post Output (NEW record in Social_Post_Outputs)
```
