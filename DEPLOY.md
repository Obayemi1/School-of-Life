# Deploying School of Life on Render

What you get: one Python web service that serves the website and the API.

**This blueprint uses Render's Free plan** (no card needed). Free instances have no persistent disk, so the database
(accounts, enrolments, certificates) and uploads are **wiped on every restart, redeploy and idle spin-down** (after about
15 minutes without traffic; the next visit takes about a minute to wake it). Use it for a demo only.

To keep data for real users, upgrade: in `render.yaml` set `plan: starter`, set `SOL_DATA_DIR` to `/var/data`, and add
```
    disk:
      name: sol-data
      mountPath: /var/data
      sizeGB: 1
```
under the service (Starter is about US$7/month plus US$0.25/GB for the disk; check Render's current pricing).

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
3. Apply. The first build takes a couple of minutes. Open the URL: you should see the site, and `/healthz` should say `{"ok": true}`.
4. Nothing else to configure: there are no payment keys or encryption keys in this version.

## First administrator
Register normally on the live site and confirm the email, then in the Render service **Shell** tab run:
```
python server/server.py make-admin you@example.com
```

## Payments
There are none in this version: every course is free. (The Paystack code is in the git history, commit `93e64f7`, if you want it back.)

## Things to know
- **One instance only.** SQLite lives on one disk; do not scale to several instances. Deploys cause a short restart.
- **Backups.** On the free plan there is nothing to back up. On a paid disk Render takes daily snapshots; also copy `/var/data/school.db` somewhere else regularly and test a restore once.
- **Rate limits/captcha** are kept in memory, so they reset on restart. That is fine for one instance.
- `SOL_PROXY_HOPS=1` tells the server to trust one proxy for the visitor's address. If the sign-in rate limit seems to treat everyone as one person (or nobody as limited), check this value.
- **Mobile apps** must be built against your https address: `SOL_API_BASE=https://YOUR-URL python mobile/scripts/build_web.py`, and the domain must be added to the app-link files in `mobile/deeplinks/`.
- The three tutor agreements are drafts. Get them reviewed by a lawyer before you accept tutors.
