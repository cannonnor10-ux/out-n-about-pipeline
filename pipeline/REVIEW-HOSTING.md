# Review screen hosting (Nov 4, 2026)

URL: https://out-n-about-review.vercel.app  (Vercel project out-n-about-review, prj_88q7CErzeVcJgNEot3gTj978RvVF, team cannonnor10-uxs-projects)
Public demo project out-n-about-southern-utah was not touched.

## How it is built
- Deploy folder: /workspace/ona/review-deploy (Flask app as one Vercel Python function, api/index.py).
- vercel.json uses `routes` so EVERY path goes through Flask (first try used `rewrites`, which let /bundle/data/events.json be fetched
  directly for ~3 minutes; fixed by redeploy dpl_6JUr2A3xzu6nTDJC9Aa7R9q39B1V, verified 302 to /login now).
- Data snapshot (events.json, hikes.json, review state) is bundled read-only, copied to /tmp on cold start.
  Durable decisions go to Supabase review_decisions with the reviewer's own token; on cold start the latest decisions are pulled (service key).
  No tile file, no secrets in the bundle.
- Env vars (sensitive, production): SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY, REVIEW_SECRET, REVIEW_ALLOWLIST; plain REVIEW_PUBLIC_URL.
- Deployed via the Vercel connector (the box VERCEL_TOKEN is scoped to the demo project and cannot create/see this one; it could upload files).
- Vercel Authentication left at default (deployment-hash URLs need a Vercel login; the main .vercel.app alias is public behind the app's own login).

## Verified
- Logged out: / /hikes /sponsors and file paths -> 302 /login; POST /decide (JSON) -> 401. /healthz says mode=supabase.
- Every response: X-Robots-Tag noindex, nofollow; Cache-Control no-store; X-Frame-Options DENY.
- Non-allowlisted email: same neutral message, no OTP request made. Bad token -> 403.
- Added cannon@pivottrue.com to public.reviewers and created a confirmed Supabase auth user (no email sent).
- Full session flow without email: admin generate_link -> token -> /auth/session 200 -> /, /hikes, /sponsors load (200),
  cookie Secure+HttpOnly, logout -> 302.

## Not yet working / to do (Cannon)
1. Supabase > Authentication > URL Configuration: Site URL is still http://localhost:3000. Set Site URL to
   https://out-n-about-review.vercel.app and add redirect URL https://out-n-about-review.vercel.app/auth/callback.
   Until then an emailed link lands on localhost.
2. Email delivery: Supabase's built-in mailer only sends to members of the Supabase org and is rate limited (a few per hour).
   Either invite cannon@pivottrue.com to the org, or add custom SMTP (Authentication > Emails > SMTP, e.g. Resend free tier).
   No real login email was sent in testing.
3. Not tested: writing a real decision from the hosted screen (would create a real review record).
4. When Carrol's email arrives: add to REVIEW_ALLOWLIST (Vercel env, redeploy) AND public.reviewers AND create her auth user.
5. Data snapshot is from Nov 4; redeploy after pipeline runs to refresh the event/hike lists.
