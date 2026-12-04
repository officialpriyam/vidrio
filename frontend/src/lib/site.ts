export const SITE_NAME = "Vidrio";
export const COMPANY_NAME = "Priyam (priyx)";
export const DEFAULT_SITE_URL = "https://www.vidrio.com";
export const HOSTED_APP_URL = DEFAULT_SITE_URL;
export const GITHUB_URL = "https://github.com/officialpriyam/vidrio";
export const SOURCE_LICENSE_URL = `${GITHUB_URL}/blob/main/LICENSE`;
export const SUPOCLIP_REPOSITORY = "https://github.com/FujiwaraChoki/supoclip";
export const SUPOCLIP_WEBSITE = "https://www.supoclip.com/";
export const DISCORD_COMMUNITY_URL = "https://discord.gg/vidrio";
/** The hosted MCP server's Streamable HTTP endpoint (legacy SSE clients use `/sse`). */
export const HOSTED_MCP_URL = "https://mcp.vidrio.com/mcp";

/** MCP endpoint shown in setup snippets; self-hosters set NEXT_PUBLIC_MCP_URL. */
export function getMcpUrl() {
  const value = process.env.NEXT_PUBLIC_MCP_URL?.trim();
  if (!value) return HOSTED_MCP_URL;
  try {
    return new URL(value).toString().replace(/\/$/, "");
  } catch {
    return HOSTED_MCP_URL;
  }
}
export const APP_STORE_ID = "6784760040";
export const APP_STORE_URL = `https://apps.apple.com/us/app/vidrio/id${APP_STORE_ID}`;
/** Opens the App Store's offer-code redemption for a creator's custom code (the "Creator offer"). */
export function appStoreRedeemUrl(code: string) {
  return `https://apps.apple.com/redeem?ctx=offercodes&id=${APP_STORE_ID}&code=${encodeURIComponent(code.toUpperCase())}`;
}

export function getSiteUrl() {
  try {
    return new URL(process.env.NEXT_PUBLIC_APP_URL || DEFAULT_SITE_URL).origin;
  } catch {
    return DEFAULT_SITE_URL;
  }
}
