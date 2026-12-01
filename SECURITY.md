# Security Policy

## Credential Hygiene

- **Environment variables only**: `skills/pixgt/scripts/pixgt.py` reads `PIXGT_API_KEY` and `PIXGT_WEBHOOK_SECRET` exclusively from environment variables and intentionally does not accept secrets as CLI flags.
- **Never commit keys**: Do not commit `.env` files, real `pixgt_cn_*` / `pixgt_gl_*` API keys, or `whsec_*` webhook secrets to version control, issue descriptions, or pull requests.
- **Least privilege & monthly budgets**: When issuing keys in the Enterprise Console → **Developer / API**, restrict `scopes` to what your automation needs and configure a monthly point budget.
- **Immediate revocation**: If an API key is ever exposed, pause or delete it immediately in the Enterprise Console and issue a replacement.
- **Transport security**: The CLI enforces HTTPS for all external API and download requests, blocks cross-origin redirects on authenticated calls, and omits `Authorization` headers when downloading signed media URLs.

## Reporting a Vulnerability

If you discover a security vulnerability in this repository or in the PixGT Open API, please **do not** open a public GitHub issue with sensitive details.

Instead, report it privately via GitHub Security Advisories on this repository (`Security → Advisories → Report a vulnerability`) or through official PixGT Enterprise Support channels. We will acknowledge and investigate promptly.
