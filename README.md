<p align="center">
  <a href="https://www.vidrio.com">
    <img src="assets/banner.jpg" alt="Vidrio dashboard with video input, caption controls, and recent clips" width="100%" />
  </a>
</p>

<h3 align="center">Good clips. No clutter.</h3>

Vidrio is a fork of [SupoClip by Shiori LLC](https://github.com/FujiwaraChoki/supoclip). Visit the [original SupoClip website](https://www.supoclip.com/).

<p align="center">
  ... because good video clips shouldn't come with ugly watermarks or platform lock-in.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Vidrio_Noncommercial-blue.svg" alt="Vidrio Noncommercial Source License" /></a>
  <a href="https://www.vidrio.com"><img src="https://img.shields.io/badge/hosted-vidrio.com-black.svg" alt="Hosted at vidrio.com" /></a>
  <a href="docs/README.md"><img src="https://img.shields.io/badge/docs-docs%2F-green.svg" alt="Documentation" /></a>
  <a href="https://discord.gg/vidrio"><img src="https://img.shields.io/badge/Discord-Join%20the%20community-5865F2?logo=discord&amp;logoColor=white" alt="Join the Vidrio Discord community" /></a>
</p>

---

Vidrio is an open-source, AI-powered video clipping tool. Give it a long video â€” a podcast, a talk, a stream VOD â€” and it finds the most viral-worthy moments, scores them, and renders them as vertical 9:16 clips with face-centered cropping, word-synced subtitles, hook titles, and optional B-roll. Inspect the code, self-host it, or use the hosted version. Self-hosting is free for noncommercial use and for individual creators, including on monetized channels.

<sub>Commercial use of inherited SupoClip code is subject to the <a href="LICENSE-SUPOCLIP.md">upstream license</a>.</sub>

**See it first:** [watch real clips Vidrio generated](https://www.vidrio.com/demo) from a long-form interview, or follow the [self-hosting tutorial](https://www.vidrio.com/blog/self-host-vidrio-docker) to run it on your own machine.

## Ways to Use Vidrio

| Option | Details |
|---|---|
| **Hosted web app** | [www.vidrio.com](https://www.vidrio.com) â€” no infrastructure to run |
| **Self-host** | Docker Compose setup below, or the step-by-step [self-hosting tutorial](https://www.vidrio.com/blog/self-host-vidrio-docker) â€” free for noncommercial use and for individual creators on their own hardware |
| **MCP server** | [`mcp/`](mcp/) â€” use Vidrio from Claude, Cursor, and other MCP clients |
| **REST API** | API keys from `/settings/api-keys` authenticate the backend directly â€” see the [API reference](docs/api-reference.md) |

## Why Vidrio Exists

OpusClip is genuinely good at what it does â€” AI clip selection, accurate captions, virality scoring. But your usage is metered by plan, some exports carry platform branding, and your content and workflows live on their servers under their terms.

Vidrio gives you the same core pipeline without the leash:

- **Self-hostable** â€” run it on your own hardware, process as much as it can handle
- **No watermarks** â€” your content stays yours
- **Open source** â€” inspect the code, self-host as an individual creator, and share noncommercial forks under the [license](LICENSE)
- **Hosted option** â€” when you'd rather not manage servers, the cloud version is there

## Features

- **YouTube, Twitch, Kick & uploads** â€” paste a YouTube video, a Twitch VOD or clip, or a Kick VOD or clip, or upload your own file. Streams that are still live can be clipped too (Creator and Team on the hosted app; self-hosters turn on the `live_clipping` feature flag, see [docs/live-clipping.md](docs/live-clipping.md)). Twitch and Kick download providers and the optional Apify fallbacks are set in [docs/configuration.md](docs/configuration.md#twitch-and-kick-imports)

- **AI clip selection** â€” an LLM (Gemini, GPT, Claude, or a local Ollama model) picks the 3â€“7 most clip-worthy segments from the transcript
- **Virality scoring** â€” every clip gets hook, engagement, value, and shareability scores
- **Smart vertical cropping** â€” face detection keeps the speaker centered in the 9:16 frame
- **Word-synced subtitles** â€” AssemblyAI word-level timestamps, custom fonts, caption templates with animation styles
- **Hook titles** â€” an AI-written headline burned into the top of each clip's opening seconds
- **B-roll & transitions** â€” optional Pexels stock footage overlays and transition effects
- **Built-in editor** â€” trim, split, and merge clips, then export with platform presets (TikTok, Reels, Shorts)
- **Direct publishing** â€” connect your own YouTube, TikTok and Instagram accounts, then post or schedule clips from the task page
- **Performance loop** â€” views, likes, comments and shares flow back from each platform and steer future clip selection toward what works for your audience
- **Real-time progress** â€” live pipeline updates streamed to the browser while your video processes

- **Auto Edit (beta)** adds optional music, visual effects, or a vertical montage. Use royalty-free or licensed tracks from your own library. Enable it with `AUTO_EDIT_BETA=true`. See [docs/auto-edit.md](docs/auto-edit.md) for setup and limits.

## Quick Start

You need Docker, an [AssemblyAI](https://www.assemblyai.com/) API key for transcription, and one LLM provider key (Google, OpenAI, Anthropic, or a local Ollama).

```bash
git clone https://github.com/officialpriyam/vidrio.git
cd vidrio
```

Create a `.env` in the root with your keys:

```env
ASSEMBLY_AI_API_KEY=your_assemblyai_api_key
LLM=google-gla:gemini-3-flash-preview
GOOGLE_API_KEY=your_google_api_key
```

Then start everything:

```bash
docker-compose up -d
```

First startup takes a few minutes; watch it with `docker-compose logs -f`. Once healthy, open [http://localhost:3107](http://localhost:3107), create an account, and start clipping. The backend API lives at [http://localhost:8000](http://localhost:8000) with interactive docs at `/docs`.

The template sets `FRONTEND_PORT=3107`. Existing deployments without this setting keep port `3001`; preserve that port if your production reverse proxy uses it. See the [setup guide](docs/setup.md) for custom ports and public URLs.

To run fully local with Whisper and Ollama (including the Docker networking Ollama needs), see the [self-hosting tutorial](https://www.vidrio.com/blog/self-host-vidrio-docker#local). To use a different LLM provider or configure the optional pieces (B-roll, analytics, emails, YouTube metadata), see the [configuration guide](docs/configuration.md). If something misbehaves, the [troubleshooting guide](docs/troubleshooting.md) covers the common failure modes.

## Documentation

Everything beyond this page lives in [`docs/`](docs/README.md):

| Guide | What it covers |
|---|---|
| [Setup](docs/setup.md) | Docker-first install, local development, first-run checklist |
| [Configuration](docs/configuration.md) | Every environment variable, operating modes, provider options |
| [App Guide](docs/app-guide.md) | Screens, workflows, admin features, hosted vs self-host |
| [Architecture](docs/architecture.md) | How the frontend, API, worker, queue, and pipeline fit together |
| [API Reference](docs/api-reference.md) | Backend endpoints, API keys, admin and billing routes |
| [Development](docs/development.md) | Running locally without Docker, testing, contributing workflow |
| [Troubleshooting](docs/troubleshooting.md) | Fixes for the common ways things go wrong |
| [Auto Edit (beta)](docs/auto-edit.md) | Enable music, effects, and montages, add music legally, and check render limits |

## Community

Join the [Vidrio Discord](https://discord.gg/vidrio) to share your clips, swap editing tips, ask for help with self-hosting, or suggest a feature.

## Development & Testing

The stack runs locally without Docker too â€” see [development](docs/development.md) for the backend (`uv` + FastAPI + ARQ worker) and frontend (Next.js + pnpm) commands. The test suite spans pytest, Vitest, and Playwright, all reachable from the repo root:

```bash
make test
```

## License

SupoClip code retains its [original license and attribution](LICENSE-SUPOCLIP.md). Vidrio's existing [license notice](LICENSE) applies only to material its licensor has the right to license. Where SupoClip's terms require written permission, contact Shiori LLC at support@supoclip.com.

Priyam (priyx) makes this release available under the [Vidrio Noncommercial Source License](LICENSE), version 1.1. It permits noncommercial self-hosting and forks with attribution. Individual creators may also self-host Vidrio for their own monetized use without asking. Other commercial use, including use by companies and agencies, internal business use, client work, team use, paid hosting, and commercial redistribution, requires prior written permission from Priyam (priyx). Send permission requests to support@vidrio.com. Earlier releases retain the rights they were released under.

### License FAQ

See the [upstream SupoClip license](LICENSE-SUPOCLIP.md) and [Vidrio license notice](LICENSE) for the terms that apply to each part of the fork.

**Can I monetize clips I make with Vidrio?**
Yes, if you are an individual creator: one person, running your own self-hosted copy for yourself. You can post the clips to your own YouTube, TikTok, Instagram Reels, Shorts, and other channels and earn from them through platform payouts, ads, sponsorships, affiliate links, memberships, and tips. You can also take part in clipping campaigns that allow you to clip the content and pay you for clips you post on your own channels. You don't need to ask first.

**Who still needs a license?**
Companies, agencies, and other organizations, including for internal use. Anyone using Vidrio for someone else's channels or brand, including freelancers paid to edit or clip for clients. Teams, or several people sharing one installation, for commercial work. Anyone offering Vidrio to others as a hosted or managed service, selling it, or redistributing it commercially. Using one person's account on behalf of a company does not make it individual use.

**How do I ask for permission?**
For permission to use inherited SupoClip code, email support@supoclip.com. For Vidrio-only material, contact the rights holder listed in its license notice.

**What about the hosted plans at vidrio.com?**
The hosted web app and iOS app are separate from this license. Your subscription and the [terms of service](https://www.vidrio.com/terms) cover how you can use clips you make there.

Based on Vidrio. [Original repository](https://github.com/priyx/vidrio) Â· [Official website](https://www.vidrio.com/)

Contributions are accepted under the terms in [CONTRIBUTING.md](CONTRIBUTING.md), including a license grant that allows the project owner to sublicense and relicense contributed code.
