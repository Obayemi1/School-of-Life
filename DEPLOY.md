# Deploying School of Life on Render

What you get: one Python web service that serves the website and the API, with the database and uploaded files on a
persistent disk. (Free instances have no disk, so the database and every upload would vanish on each restart. That is
why `render.yaml` uses the Starter plan, about US$7/month plus US$0.25/GB for the disk. Check Render's current pricing.)

## Before you start
1. **Email (SMTP).** The server refuses to start in production without it, because sign-up and password reset depend on email.
   Create an account with an email provider that offers SMTP (Brevo, Resend, Mailgun, Gmail app password, ...) and note the host, port, user and password.
   Use a sender address on a domain you control so mail is not marked as spam.
2. **A Git repository.** Render deploys from GitHub/GitLab/Bitbucket. From this folder:
   ```
   git init
   git add .
   git commit -m "School of Life"
   git branch -M main
   git remote add origin https://github.com/YOUR-NAME/school-of-life.git
   git push -u origin main
   ```
   (`.gitignore` already keeps the local database, uploads and keys out of the repository. Make the repository **private**.)

## Deploy
1. Render dashboard > **New > Blueprint** > choose the repository. Render reads `render.yaml`.
2. Fill in the values it asks for:
   - `SOL_PUBLIC_URL` — `https://school-of-life.onrender.com` (use the address Render shows for the service; change it later if you add your own domain)
   - `SOL_SMTP_HOST`, `SOL_SMTP_USER`, `SOL_SMTP_PASS`, `SOL_MAIL_FROM`
   - `SOL_PAYSTACK_SECRET` — leave blank for now, or use an `sk_test_` key
3. Apply. The first build takes a couple of minutes. Open the URL: you should see the site, and `/healthz` should say `{"ok": true}`.
4. **Copy `SOL_DATA_KEY`** (Environment tab) into your password manager. If it is lost, tutors' stored bank numbers can never be decrypted.

## First administrator
Register normally on the live site and confirm the email, then in the Render service **Shell** tab run:
```
python server/server.py make-admin you@example.com
```

## Paystack
- In the Paystack dashboard set the webhook URL to `https://YOUR-URL/api/paystack/webhook`.
- Use a `sk_test_` key and test cards until a full purchase works end to end, then switch to `sk_live_`.

## Things to know
- **One instance only.** SQLite lives on one disk; do not scale to several instances. Deploys cause a short restart.
- **Backups.** Render takes daily disk snapshots on paid disks; also copy `/var/data/school.db` somewhere else regularly. Test a restore once.
- **Rate limits/captcha** are kept in memory, so they reset on restart. That is fine for one instance.
- `SOL_PROXY_HOPS=1` tells the server to trust one proxy for the visitor's address. If the sign-in rate limit seems to treat everyone as one person (or nobody as limited), check this value.
- **Mobile apps** must be built against your https address: `SOL_API_BASE=https://YOUR-URL python mobile/scripts/build_web.py`, and the domain must be added to the app-link files in `mobile/deeplinks/`.
- Still drafts: the four tutor agreements and the 70% revenue split. Get them reviewed before you take real money.
