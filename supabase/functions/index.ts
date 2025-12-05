// Pivot 5 Social Media Image Compositor
// Supabase Edge Function: render_social
// Generates SVG images (PNG conversion handled by Cloudflare Worker)

import { serve } from "https://deno.land/std@0.177.0/http/server.ts";
import { encode, decode as decodeBase64 } from "https://deno.land/std@0.177.0/encoding/base64.ts";
import opentype from "https://esm.sh/opentype.js@1.3.4";
import {
  INTER_REGULAR_BASE64,
  INTER_BOLD_BASE64,
  VCR_OSD_MONO_BASE64,
  HELVETICA_COMPRESSED_BASE64,
} from "./fonts.ts";
import { PIVOT_LOGO_BASE64 } from "./logo.ts";
import { TITLE_CARD_BACKGROUND_BASE64 } from "./templates/title_card.ts";
import { INSTAGRAM_FACEBOOK_BACKGROUND_BASE64 } from "./templates/instagram_facebook.ts";
import { LINKEDIN_BACKGROUND_BASE64 } from "./templates/linkedin.ts";
import { THREADS_BACKGROUND_BASE64 } from "./templates/threads.ts";

interface RenderRequest {
  ratio: "4:5" | "1:1" | "9:16" | "1200x627" | "1080x1350";
  imageUrl?: string;
  imageData?: string;
  category: string;
  headline: string;
  footer?: string;
  postId: string;
  variant?: "twitter_title_card";
  titleDate?: string;
}

const TRANSPARENT_PIXEL_BASE64 =
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/P0C8sQAAAABJRU5ErkJggg==";
const TITLE_CARD_HEADLINE = "Here\u2019s today\u2019s top stories in AI News";

// Embedded templates
const FONT_FAMILY = "'Pivot Sans', sans-serif";

const BASE_TEMPLATES = {
  "4:5": {
    "ratio": "4:5",
    "name": "Instagram Portrait",
    "width": 1080,
    "height": 1350,
    "platform": "instagram",
    "layout": {
      "branding": { "type": "logo", "x": 30, "y": 22, "width": 280 },
      "gradient": {
        "x1": "0%",
        "y1": "0%",
        "x2": "0%",
        "y2": "100%",
        "stops": [
          { "offset": "0%", "color": "#000000", "opacity": 0.0 },
          { "offset": "35%", "color": "#000000", "opacity": 0.12 },
          { "offset": "65%", "color": "#000000", "opacity": 0.45 },
          { "offset": "100%", "color": "#000000", "opacity": 0.78 }
        ]
      },
      "text": {
        "category": {
          "x": 70,
          "y": 1050,
          "fontSize": 22,
          "fontFamily": FONT_FAMILY,
          "fontKey": "mono",
          "fontWeight": 600,
          "fill": "#FFFFFF",
          "textAnchor": "start",
          "letterSpacing": "0.1em"
        },
        "headline": {
          "x": 70,
          "y": 1120,
          "maxWidth": 900,
          "maxHeight": 200,
          "fontSize": 58,
          "fontFamily": FONT_FAMILY,
          "fontKey": "compressed",
          "fontWeight": 700,
          "fill": "#FFFFFF",
          "lineHeight": 1.15,
          "textAnchor": "start"
        },
        "footer": {
          "x": 60,
          "y": 1310,
          "fontSize": 16,
          "fontFamily": FONT_FAMILY,
          "fontWeight": 400,
          "fill": "#CCCCCC",
          "textAnchor": "start"
        }
      }
    }
  },
  "1:1": {
    "ratio": "1:1",
    "name": "Square Post",
    "width": 1080,
    "height": 1080,
    "platform": "linkedin",
    "layout": {
      "branding": { "type": "logo", "x": 30, "y": 22, "width": 250 },
      "gradient": {
        "x1": "0%",
        "y1": "0%",
        "x2": "0%",
        "y2": "100%",
        "stops": [
          { "offset": "0%", "color": "#000000", "opacity": 0.0 },
          { "offset": "40%", "color": "#000000", "opacity": 0.1 },
          { "offset": "70%", "color": "#000000", "opacity": 0.42 },
          { "offset": "100%", "color": "#000000", "opacity": 0.74 }
        ]
      },
      "text": {
        "category": {
          "x": 70,
          "y": 820,
          "fontSize": 20,
          "fontFamily": FONT_FAMILY,
          "fontKey": "mono",
          "fontWeight": 600,
          "fill": "#FFFFFF",
          "textAnchor": "start",
          "letterSpacing": "0.1em"
        },
        "headline": {
          "x": 70,
          "y": 875,
          "maxWidth": 1000,
          "maxHeight": 170,
          "fontSize": 48,
          "fontFamily": FONT_FAMILY,
          "fontKey": "compressed",
          "fontWeight": 700,
          "fill": "#FFFFFF",
          "lineHeight": 1.15,
          "textAnchor": "start"
        },
        "footer": {
          "x": 60,
          "y": 1040,
          "fontSize": 14,
          "fontFamily": FONT_FAMILY,
          "fontWeight": 400,
          "fill": "#CCCCCC",
          "textAnchor": "start"
        }
      }
    }
  },
  "9:16": {
    "ratio": "9:16",
    "name": "Story/Reels",
    "width": 1080,
    "height": 1920,
    "platform": "instagram_story",
      "layout": {
        "branding": { "type": "logo", "x": 30, "y": 26, "width": 260 },
        "gradient": {
          "x1": "0%",
          "y1": "0%",
        "x2": "0%",
        "y2": "100%",
        "stops": [
          { "offset": "0%", "color": "#000000", "opacity": 0.0 },
          { "offset": "55%", "color": "#000000", "opacity": 0.08 },
          { "offset": "80%", "color": "#000000", "opacity": 0.32 },
          { "offset": "100%", "color": "#000000", "opacity": 0.68 }
        ]
      },
      "text": {
        "category": {
          "x": 70,
          "y": 1400,
          "fontSize": 38,
          "fontFamily": FONT_FAMILY,
          "fontKey": "mono",
          "fontWeight": 600,
          "fill": "#FFFFFF",
          "textAnchor": "start",
          "letterSpacing": "0.1em"
        },
        "headline": {
          "x": 70,
          "y": 1520,
          "maxWidth": 1080,
          "maxHeight": 380,
          "fontSize": 82,
          "fontFamily": FONT_FAMILY,
          "fontKey": "compressed",
          "fontWeight": 700,
          "fill": "#FFFFFF",
          "lineHeight": 1.05,
          "textAnchor": "start"
        },
        "footer": {
          "x": 60,
          "y": 1880,
          "fontSize": 18,
          "fontFamily": FONT_FAMILY,
          "fontWeight": 400,
          "fill": "#CCCCCC",
          "textAnchor": "start"
        }
      }
    }
  },
  "1200x627": {
    "ratio": "1200x627",
    "name": "Landscape Card",
    "width": 1200,
    "height": 627,
    "platform": "linkedin_landscape",
    "layout": {
      "branding": { "type": "logo", "x": 40, "y": 18, "width": 300 },
      "gradient": {
        "x1": "0%", "y1": "0%", "x2": "0%", "y2": "100%",
        "stops": [
          { "offset": "0%", "color": "#000000", "opacity": 0.0 },
          { "offset": "45%", "color": "#000000", "opacity": 0.18 },
          { "offset": "70%", "color": "#000000", "opacity": 0.48 },
          { "offset": "100%", "color": "#000000", "opacity": 0.75 }
        ]
      },
      "text": {
        "category": {
          "x": 70,
          "y": 430,
          "fontSize": 22,
          "fontFamily": FONT_FAMILY,
          "fontKey": "mono",
          "fontWeight": 600,
          "fill": "#FFFFFF",
          "textAnchor": "start",
          "letterSpacing": "0.12em"
        },
        "headline": {
          "x": 70,
          "y": 480,
          "maxWidth": 980,
          "maxHeight": 110,
          "fontSize": 56,
          "fontFamily": FONT_FAMILY,
          "fontKey": "compressed",
          "fontWeight": 700,
          "fill": "#FFFFFF",
          "lineHeight": 1.1,
          "textAnchor": "start"
        },
        "footer": {
          "x": 70,
          "y": 600,
          "fontSize": 20,
          "fontFamily": FONT_FAMILY,
          "fontWeight": 400,
          "fill": "#CCCCCC",
          "textAnchor": "start"
        }
      }
    }
  }
};

const TITLE_CARD_TEMPLATE = {
  ratio: "1:1",
  name: "Twitter Title Card",
  width: 1080,
  height: 1080,
  platform: "twitter",
  layout: {
    branding: null,
    gradient: null,
    text: {
      category: null,
      date: {
        x: 540,
        y: 320,
        fontSize: 44,
        fontFamily: FONT_FAMILY,
        fontKey: "mono",
        fontWeight: 600,
        fill: "#FFE5C7",
        textAnchor: "middle",
        letterSpacing: "0.08em",
        uppercase: false
      },
      headline: null,
      footer: null
    }
  }
};

const INSTAGRAM_FACEBOOK_TITLE_CARD_TEMPLATE = {
  ratio: "4:5",
  name: "Instagram/Facebook Title Card",
  width: 1080,
  height: 1350,
  platform: "instagram",
  layout: {
    branding: null,
    gradient: null,
    text: {
      category: null,
      date: {
        x: 540,
        y: 340,
        fontSize: 48,
        fontFamily: FONT_FAMILY,
        fontKey: "mono",
        fontWeight: 600,
        fill: "#FFE5C7",
        textAnchor: "middle",
        letterSpacing: "0.08em",
        uppercase: false
      },
      headline: null,
      footer: null
    }
  }
};

const LINKEDIN_TITLE_CARD_TEMPLATE = {
  ratio: "1200x627",
  name: "LinkedIn Title Card",
  width: 1200,
  height: 627,
  platform: "linkedin",
  layout: {
    branding: null,
    gradient: null,
    text: {
      category: null,
      date: {
        x: 600,
        y: 150,
        fontSize: 44,
        fontFamily: FONT_FAMILY,
        fontKey: "mono",
        fontWeight: 600,
        fill: "#FFE5C7",
        textAnchor: "middle",
        letterSpacing: "0.08em",
        uppercase: false
      },
      headline: null,
      footer: null
    }
  }
};

const THREADS_TITLE_CARD_TEMPLATE = {
  ratio: "9:16",
  name: "Threads Title Card",
  width: 1080,
  height: 1920,
  platform: "threads",
  layout: {
    branding: null,
    gradient: null,
    text: {
      category: null,
      date: {
        x: 540,
        y: 520,
        fontSize: 52,
        fontFamily: FONT_FAMILY,
        fontKey: "mono",
        fontWeight: 600,
        fill: "#FFE5C7",
        textAnchor: "middle",
        letterSpacing: "0.08em",
        uppercase: false
      },
      headline: null,
      footer: null
    }
  }
};

const TITLE_CARD_VARIANTS: Record<string, { template: any; background: string }> = {
  twitter_title_card: {
    template: TITLE_CARD_TEMPLATE,
    background: TITLE_CARD_BACKGROUND_BASE64,
  },
  instagram_title_card: {
    template: INSTAGRAM_FACEBOOK_TITLE_CARD_TEMPLATE,
    background: INSTAGRAM_FACEBOOK_BACKGROUND_BASE64,
  },
  linkedin_title_card: {
    template: LINKEDIN_TITLE_CARD_TEMPLATE,
    background: LINKEDIN_BACKGROUND_BASE64,
  },
  threads_title_card: {
    template: THREADS_TITLE_CARD_TEMPLATE,
    background: THREADS_BACKGROUND_BASE64,
  },
};

const TEMPLATES: Record<string, any> = {
  ...BASE_TEMPLATES,
  "1080x1350": BASE_TEMPLATES["4:5"],
};

const PLACEHOLDER_HEADLINES = new Set([
  "",
  "testing ai-powered social media automation",
  "testing ai pipeline",
  "testing after webhook update",
  "testing after webhook update v2",
  "test headline",
  "font embed test",
  "Helvetica compressed + logo".toLowerCase(),
]);

const HEADLINE_PATTERNS = [
  "Why {CATEGORY} teams pivot faster with AI workflows",
  "{CATEGORY} automation ideas for 2025 launches",
  "3 playbooks every {CATEGORY} founder needs this week",
  "The ultimate {CATEGORY} growth stack in 60 seconds",
  "From manual to magical: {CATEGORY} ops reimagined",
  "Daily rituals that keep {CATEGORY} strategy sharp",
  "Inside the Pivot 5 lab: {CATEGORY} trends to watch",
];

function resolveHeadline(input: string | undefined, category: string): string {
  const trimmed = (input || "").trim();
  if (!trimmed || PLACEHOLDER_HEADLINES.has(trimmed.toLowerCase())) {
    return generateHeadline(category);
  }
  return trimmed;
}

function generateHeadline(category: string): string {
  const template = HEADLINE_PATTERNS[Math.floor(Math.random() * HEADLINE_PATTERNS.length)];
  const upper = category.toUpperCase();
  const titled = titleCase(category);
  return template.replace(/{CATEGORY}/g, upper).replace(/{Category}/g, titled);
}

function titleCase(input: string): string {
  return input.split(/\s+/).map(word => word ? word[0].toUpperCase() + word.slice(1).toLowerCase() : "").join(" ").trim();
}

const FONT_FACE_STYLE = `
  @font-face {
    font-family: 'Pivot Sans';
    font-style: normal;
    font-weight: 400;
    src: url(data:font/ttf;base64,${INTER_REGULAR_BASE64.trim()}) format('truetype');
  }
  @font-face {
    font-family: 'Pivot Sans';
    font-style: normal;
    font-weight: 600;
    src: url(data:font/ttf;base64,${INTER_BOLD_BASE64.trim()}) format('truetype');
  }
  @font-face {
    font-family: 'Pivot Sans';
    font-style: normal;
    font-weight: 700;
    src: url(data:font/ttf;base64,${INTER_BOLD_BASE64.trim()}) format('truetype');
  }
  @font-face {
    font-family: 'Helvetica Compressed';
    font-style: normal;
    font-weight: 700;
    src: url(data:font/ttf;base64,${HELVETICA_COMPRESSED_BASE64.trim()}) format('truetype');
  }
  @font-face {
    font-family: 'VCR OSD Mono';
    font-style: normal;
    font-weight: 400;
    src: url(data:font/ttf;base64,${VCR_OSD_MONO_BASE64.trim()}) format('truetype');
  }
`;

serve(async (req) => {
  try{

    const {
      ratio,
      imageUrl,
      imageData,
      category,
      headline,
      footer = "",
      postId,
      variant,
      titleDate,
    }: RenderRequest = await req.json();

    const variantConfig = variant ? TITLE_CARD_VARIANTS[variant] : undefined;
    const template = variantConfig ? variantConfig.template : TEMPLATES[ratio];

    if (!template) {
      throw new Error(`Invalid ratio: ${ratio}`);
    }

    let imageMimeType = "image/png";
    let imageBase64 = "";

    if (variantConfig) {
      imageBase64 = variantConfig.background;
      imageMimeType = "image/png";
    } else if (imageData && imageData.length > 0) {
      if (imageData.startsWith("data:")) {
        const mimeMatch = imageData.match(/^data:([a-z0-9/+.-]+);/i);
        if (mimeMatch && mimeMatch[1]?.toLowerCase().startsWith("image/")) {
          imageMimeType = mimeMatch[1].toLowerCase();
        }
      }
      const cleaned = imageData.startsWith("data:")
        ? imageData.split(",")[1] || ""
        : imageData;
      if (!cleaned) {
        throw new Error("Provided imageData is invalid.");
      }
      imageBase64 = cleaned;
    } else if (imageUrl) {
      const imageResponse = await fetch(imageUrl);
      if (!imageResponse.ok) {
        throw new Error(`Failed to fetch image: ${imageResponse.statusText}`);
      }
      const mimeHeader = imageResponse.headers.get("content-type");
      if (mimeHeader) {
        const firstPart = mimeHeader.split(";")[0].trim().toLowerCase();
        if (firstPart.startsWith("image/")) {
          imageMimeType = firstPart;
        }
      }
      const imageBuffer = await imageResponse.arrayBuffer();
      imageBase64 = encode(imageBuffer);
    } else {
      throw new Error("Either imageUrl or imageData is required.");
    }

    const normalizedCategory = variantConfig
      ? ""
      : ((category || titleDate || "Insights").trim() || "Insights");
    let effectiveHeadline = resolveHeadline(headline, normalizedCategory);
    const dateLine = titleDate?.trim() ?? "";

    if (variantConfig) {
      effectiveHeadline = TITLE_CARD_HEADLINE;
    }

    // Wrap text
    const headlineConfig = template.layout.text.headline;
    const wrappedHeadline = headlineConfig
      ? wrapText(
          effectiveHeadline,
          headlineConfig.maxWidth || 1000,
          headlineConfig.fontSize,
          headlineConfig.fontWeight
        )
      : [];

    // Generate SVG
    const svg = generateSVG(
      template,
      imageBase64,
      imageMimeType,
      normalizedCategory,
      wrappedHeadline,
      footer,
      dateLine
    );

    // Return SVG (conversion to PNG will be done by Cloudflare Worker)
    const responseRatio = template.ratio ?? ratio;

    return new Response(JSON.stringify({
      ratio: responseRatio,
      width: template.width,
      height: template.height,
      format: "svg",
      svg: svg,
      headline: effectiveHeadline,
      postId
    }), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  } catch (error) {
    console.error("Error:", error);
    return new Response(JSON.stringify({
      error: error instanceof Error ? error.message : "Unknown error",
      stack: error instanceof Error ? error.stack : undefined
    }), {
      status: 500,
      headers: { "Content-Type": "application/json" },
    });
  }
});

function wrapText(text: string, maxWidth: number, fontSize: number, fontWeight: string | number): string[] {
  const avgCharWidth = fontSize * 0.5;
  const maxCharsPerLine = Math.floor(maxWidth / avgCharWidth);
  const words = text.split(" ");
  const lines: string[] = [];
  let currentLine = "";

  for (const word of words) {
    const testLine = currentLine ? `${currentLine} ${word}` : word;
    if (testLine.length <= maxCharsPerLine) {
      currentLine = testLine;
    } else {
      if (currentLine) lines.push(currentLine);
      currentLine = word;
    }
  }
  if (currentLine) lines.push(currentLine);
  return lines;
}

const FONT_PIVOT_SANS_REGULAR = parseFont(INTER_REGULAR_BASE64);
const FONT_PIVOT_SANS_BOLD = parseFont(INTER_BOLD_BASE64);
const FONT_VCR_OSD_MONO = parseFont(VCR_OSD_MONO_BASE64);
const FONT_HELVETICA_COMPRESSED = parseFont(HELVETICA_COMPRESSED_BASE64);
const LOGO_HEIGHT_RATIO = 625 / 1920;
const LOGO_IMAGE_HREF = `data:image/png;base64,${PIVOT_LOGO_BASE64.trim()}`;

function parseFont(base64Font: string) {
  const cleaned = base64Font.replace(/\s+/g, "");
  const bytes = decodeBase64(cleaned);
  return opentype.parse(bytes.buffer);
}

function selectFont(fontWeight: number, fontKey?: string) {
  if (fontKey === "compressed") {
    return FONT_HELVETICA_COMPRESSED;
  }
  if (fontKey === "mono") {
    return FONT_VCR_OSD_MONO;
  }
  return fontWeight >= 600 ? FONT_PIVOT_SANS_BOLD : FONT_PIVOT_SANS_REGULAR;
}

function createTextPathElements(templateConfig: any, lines: string[]): string {
  if (!templateConfig || !lines.length) return "";
  const weight = Number(templateConfig.fontWeight) || 400;
  const font = selectFont(weight, templateConfig.fontKey);
  const lineHeight = templateConfig.lineHeight || 1.2;
  const letterSpacingPx = letterSpacingToPixels(templateConfig.letterSpacing, templateConfig.fontSize);
  let currentY = templateConfig.y;
  const parts: string[] = [];

  for (const line of lines) {
    if (!line) {
      currentY += templateConfig.fontSize * lineHeight;
      continue;
    }
    let startX = templateConfig.x;
    if (templateConfig.textAnchor && templateConfig.textAnchor !== "start") {
      const lineWidth = measureLineWidth(font, line, templateConfig.fontSize, letterSpacingPx);
      if (templateConfig.textAnchor === "middle") {
        startX -= lineWidth / 2;
      } else if (templateConfig.textAnchor === "end") {
        startX -= lineWidth;
      }
    }
    const pathData = buildLinePath(font, line, startX, currentY, templateConfig.fontSize, letterSpacingPx);
    parts.push(`<path d="${pathData}" fill="${templateConfig.fill}" />`);
    currentY += templateConfig.fontSize * lineHeight;
  }

  return parts.join("\n  ");
}

function buildLinePath(font: any, text: string, startX: number, baselineY: number, fontSize: number, letterSpacingPx: number): string {
  let cursorX = startX;
  const segments: string[] = [];
  const unitsPerEm = font.unitsPerEm || 1000;
  const scale = fontSize / unitsPerEm;

  for (const char of text) {
    const glyph = font.charToGlyph(char);
    const path = glyph.getPath(cursorX, baselineY, fontSize);
    segments.push(path.toPathData(3));
    const advanceWidth = glyph.advanceWidth || unitsPerEm;
    cursorX += advanceWidth * scale + letterSpacingPx;
  }

  return segments.join(" ");
}

function measureLineWidth(font: any, text: string, fontSize: number, letterSpacingPx: number): number {
  const unitsPerEm = font.unitsPerEm || 1000;
  const scale = fontSize / unitsPerEm;
  let width = 0;
  for (const char of text) {
    const glyph = font.charToGlyph(char);
    const advanceWidth = glyph.advanceWidth || unitsPerEm;
    width += advanceWidth * scale + letterSpacingPx;
  }
  return width;
}

function letterSpacingToPixels(letterSpacing: string | undefined, fontSize: number): number {
  if (!letterSpacing) return 0;
  if (letterSpacing.endsWith("em")) {
    return parseFloat(letterSpacing) * fontSize;
  }
  if (letterSpacing.endsWith("px")) {
    return parseFloat(letterSpacing);
  }
  const parsed = parseFloat(letterSpacing);
  return isNaN(parsed) ? 0 : parsed;
}

function renderBranding(branding: any): string {
  if (!branding) return "";
  if (branding.type === "logo") {
    const width = branding.width || 220;
    const height = branding.height || width * LOGO_HEIGHT_RATIO;
    const x = branding.x ?? 30;
    const y = branding.y ?? 24;
    return `<image href="${LOGO_IMAGE_HREF}" x="${x}" y="${y}" width="${width}" height="${height}" preserveAspectRatio="xMinYMid meet"/>`;
  }
  if (branding.text) {
    return createTextPathElements(branding, [branding.text]);
  }
  return "";
}

function generateSVG(
  template: any,
  imageBase64: string,
  imageMimeType: string,
  category: string,
  headlineLines: string[],
  footer: string,
  dateText?: string
): string {
  const { width, height, layout } = template;
  const { branding, gradient, text } = layout;

  const gradientStops = gradient?.stops?.map((stop: any) =>
    `<stop offset="${stop.offset}" stop-color="${stop.color}" stop-opacity="${stop.opacity}"/>`
  ).join("\n    ");

  const gradientDef = gradientStops && gradient
    ? `<defs>
    <linearGradient id="textGradient" x1="${gradient.x1}" y1="${gradient.y1}" x2="${gradient.x2}" y2="${gradient.y2}">
      ${gradientStops}
    </linearGradient>
  </defs>`
    : "";

  const gradientOverlay = gradientStops
    ? `<rect width="${width}" height="${height}" fill="url(#textGradient)"/>`
    : "";

  const brandingElement = branding ? renderBranding(branding) : "";
  const textElements: string[] = [];
  if (text.category && category) {
    const categoryText = text.category.uppercase === false ? category : category.toUpperCase();
    textElements.push(createTextPathElements(text.category, [categoryText]));
  }
  if (text.date && dateText) {
    textElements.push(createTextPathElements(text.date, [dateText]));
  }
  if (text.headline && headlineLines.length) {
    textElements.push(createTextPathElements(text.headline, headlineLines));
  }
  if (text.footer && footer) {
    textElements.push(createTextPathElements(text.footer, [footer]));
  }
  const textLayer = textElements.filter(Boolean).join("\n  ");

  return `<?xml version="1.0" encoding="UTF-8"?>
<svg width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" xmlns="http://www.w3.org/2000/svg">
  ${gradientDef}
  <image href="data:${imageMimeType};base64,${imageBase64}" width="${width}" height="${height}" preserveAspectRatio="xMidYMid slice"/>
  ${gradientOverlay}
  ${brandingElement}
  ${textLayer}
</svg>`;
}
