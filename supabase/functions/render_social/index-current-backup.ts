// Pivot 5 Social Media Image Compositor
// Supabase Edge Function: render_social
// Generates SVG images (PNG conversion handled by Cloudflare Worker)

import { serve } from "https://deno.land/std@0.177.0/http/server.ts";
import { encode } from "https://deno.land/std@0.177.0/encoding/base64.ts";

interface RenderRequest {
  ratio: "4:5" | "1:1" | "9:16";
  imageUrl: string;
  category: string;
  headline: string;
  footer?: string;
  postId: string;
}

// Embedded templates
const TEMPLATES = {
  "4:5": {"ratio":"4:5","name":"Instagram Portrait","width":1080,"height":1350,"platform":"instagram","layout":{"branding":{"text":"Pivot 5","x":30,"y":40,"fontSize":20,"fontFamily":"Arial, sans-serif","fontWeight":"bold","fill":"#FF6B35","textAnchor":"start"},"gradient":{"x1":"0%","y1":"0%","x2":"0%","y2":"100%","stops":[{"offset":"0%","color":"#000000","opacity":0.0},{"offset":"40%","color":"#000000","opacity":0.1},{"offset":"70%","color":"#000000","opacity":0.6},{"offset":"100%","color":"#000000","opacity":0.92}]},"text":{"category":{"x":40,"y":1050,"fontSize":18,"fontFamily":"'VCR OSD Mono', 'Courier New', monospace","fontWeight":"400","fill":"#FFFFFF","textAnchor":"start","letterSpacing":"0.1em"},"headline":{"x":40,"y":1120,"maxWidth":1000,"maxHeight":200,"fontSize":56,"fontFamily":"Helvetica, Arial, sans-serif","fontWeight":"bold","fill":"#FFFFFF","lineHeight":1.15,"textAnchor":"start"},"footer":{"x":40,"y":1310,"fontSize":16,"fontFamily":"Arial, sans-serif","fontWeight":"400","fill":"#CCCCCC","textAnchor":"start"}}}},
  "1:1": {"ratio":"1:1","name":"Square Post","width":1080,"height":1080,"platform":"linkedin","layout":{"branding":{"text":"Pivot 5","x":30,"y":40,"fontSize":20,"fontFamily":"Arial, sans-serif","fontWeight":"bold","fill":"#FF6B35","textAnchor":"start"},"gradient":{"x1":"0%","y1":"0%","x2":"0%","y2":"100%","stops":[{"offset":"0%","color":"#000000","opacity":0.0},{"offset":"40%","color":"#000000","opacity":0.1},{"offset":"70%","color":"#000000","opacity":0.6},{"offset":"100%","color":"#000000","opacity":0.92}]},"text":{"category":{"x":40,"y":820,"fontSize":16,"fontFamily":"'VCR OSD Mono', 'Courier New', monospace","fontWeight":"400","fill":"#FFFFFF","textAnchor":"start","letterSpacing":"0.1em"},"headline":{"x":40,"y":875,"maxWidth":1000,"maxHeight":170,"fontSize":48,"fontFamily":"Helvetica, Arial, sans-serif","fontWeight":"bold","fill":"#FFFFFF","lineHeight":1.15,"textAnchor":"start"},"footer":{"x":40,"y":1040,"fontSize":14,"fontFamily":"Arial, sans-serif","fontWeight":"400","fill":"#CCCCCC","textAnchor":"start"}}}},
  "9:16": {"ratio":"9:16","name":"Story/Reels","width":1080,"height":1920,"platform":"instagram_story","layout":{"branding":{"text":"Pivot 5","x":30,"y":50,"fontSize":22,"fontFamily":"Arial, sans-serif","fontWeight":"bold","fill":"#FF6B35","textAnchor":"start"},"gradient":{"x1":"0%","y1":"0%","x2":"0%","y2":"100%","stops":[{"offset":"0%","color":"#000000","opacity":0.0},{"offset":"50%","color":"#000000","opacity":0.05},{"offset":"75%","color":"#000000","opacity":0.5},{"offset":"100%","color":"#000000","opacity":0.92}]},"text":{"category":{"x":40,"y":1600,"fontSize":20,"fontFamily":"'VCR OSD Mono', 'Courier New', monospace","fontWeight":"400","fill":"#FFFFFF","textAnchor":"start","letterSpacing":"0.1em"},"headline":{"x":40,"y":1675,"maxWidth":1000,"maxHeight":210,"fontSize":58,"fontFamily":"Helvetica, Arial, sans-serif","fontWeight":"bold","fill":"#FFFFFF","lineHeight":1.15,"textAnchor":"start"},"footer":{"x":40,"y":1880,"fontSize":18,"fontFamily":"Arial, sans-serif","fontWeight":"400","fill":"#CCCCCC","textAnchor":"start"}}}}
};

serve(async (req) => {
  try{

    const { ratio, imageUrl, category, headline, footer = "", postId }: RenderRequest = await req.json();
    const template = TEMPLATES[ratio];

    if (!template) {
      throw new Error(`Invalid ratio: ${ratio}`);
    }

    // Fetch background image
    const imageResponse = await fetch(imageUrl);
    if (!imageResponse.ok) {
      throw new Error(`Failed to fetch image: ${imageResponse.statusText}`);
    }
    const imageBuffer = await imageResponse.arrayBuffer();

    // Use Deno's base64 encoder instead of btoa to avoid stack overflow
    let imageMimeType = "image/png";
    const mimeHeader = imageResponse.headers.get("content-type");
    if (mimeHeader) {
      const firstPart = mimeHeader.split(";")[0].trim().toLowerCase();
      if (firstPart.startsWith("image/")) {
        imageMimeType = firstPart;
      }
    }
    const imageBase64 = encode(new Uint8Array(imageBuffer));

    // Wrap text
    const wrappedHeadline = wrapText(headline, template.layout.text.headline.maxWidth || 1000, template.layout.text.headline.fontSize, template.layout.text.headline.fontWeight);

    // Generate SVG
    const svg = generateSVG(template, imageBase64, imageMimeType, category, wrappedHeadline, footer);

    // Return SVG (conversion to PNG will be done by Cloudflare Worker)
    return new Response(JSON.stringify({
      ratio,
      width: template.width,
      height: template.height,
      format: "svg",
      svg: svg,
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

function wrapText(text: string, maxWidth: number, fontSize: number, fontWeight: string): string[] {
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

function generateSVG(
  template: any,
  imageBase64: string,
  imageMimeType: string,
  category: string,
  headlineLines: string[],
  footer: string
): string {
  const { width, height, layout } = template;
  const { branding, gradient, text } = layout;

  const gradientStops = gradient.stops.map((stop: any) =>
    `<stop offset="${stop.offset}" stop-color="${stop.color}" stop-opacity="${stop.opacity}"/>`
  ).join("\n    ");

  const headlineText = headlineLines.map((line, i) =>
    `<tspan x="${text.headline.x}" dy="${i === 0 ? 0 : text.headline.fontSize * (text.headline.lineHeight || 1.15)}">${escapeXml(line)}</tspan>`
  ).join("\n      ");

  return `<?xml version="1.0" encoding="UTF-8"?>
<svg width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="textGradient" x1="${gradient.x1}" y1="${gradient.y1}" x2="${gradient.x2}" y2="${gradient.y2}">
      ${gradientStops}
    </linearGradient>
  </defs>
  <image href="data:${imageMimeType};base64,${imageBase64}" width="${width}" height="${height}" preserveAspectRatio="xMidYMid slice"/>
  <rect width="${width}" height="${height}" fill="url(#textGradient)"/>
  <text x="${branding.x}" y="${branding.y}" font-family="${branding.fontFamily}" font-size="${branding.fontSize}" font-weight="${branding.fontWeight}" fill="${branding.fill}" text-anchor="${branding.textAnchor}">${escapeXml(branding.text || "")}</text>
  <text x="${text.category.x}" y="${text.category.y}" font-family="${text.category.fontFamily}" font-size="${text.category.fontSize}" font-weight="${text.category.fontWeight}" fill="${text.category.fill}" text-anchor="${text.category.textAnchor}" letter-spacing="${text.category.letterSpacing || ''}">${escapeXml(category.toUpperCase())}</text>
  <text x="${text.headline.x}" y="${text.headline.y}" font-family="${text.headline.fontFamily}" font-size="${text.headline.fontSize}" font-weight="${text.headline.fontWeight}" fill="${text.headline.fill}" text-anchor="${text.headline.textAnchor}">${headlineText}</text>
  ${footer ? `<text x="${text.footer.x}" y="${text.footer.y}" font-family="${text.footer.fontFamily}" font-size="${text.footer.fontSize}" font-weight="${text.footer.fontWeight}" fill="${text.footer.fill}" text-anchor="${text.footer.textAnchor}">${escapeXml(footer)}</text>` : ""}
</svg>`;
}

function escapeXml(unsafe: string): string {
  return unsafe.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&apos;");
}
