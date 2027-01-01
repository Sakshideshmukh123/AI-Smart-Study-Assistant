# Put ExamPrep AI online

The website and the API run as one service on **Render**. Accounts and data are in **Supabase**. Both have free plans.

## 1. Prepare Supabase

Use a project that no other app uses.

1. **Accounts:** open **SQL Editor → New query**, paste all of [supabase/schema.sql](supabase/schema.sql) and run it.
2. **Database address:** click **Connect** at the top, choose **Session pooler** and copy the address. It uses port 5432. Replace `[YOUR-PASSWORD]` with the database password. If the password has characters such as `@`, `#` or `/`, reset it to one with only letters and numbers.

Do not use **Direct connection**, which needs IPv6, or **Transaction pooler** (port 6543).

Do not run `documents.sql` or `quizzes.sql`. The app creates its own tables when it starts.

## 2. Create the service on Render

1. Sign in at https://render.com with GitHub.
2. Choose **New → Blueprint**, select the repository and the branch. Render reads [render.yaml](render.yaml).
3. Fill in the values. Type them only in Render, never in a file:

| Name | Value |
|---|---|
| `DATABASE_URL` | The Session pooler address from step 1 |
| `SUPABASE_URL` | The same as in `.streamlit/secrets.toml` |
| `SUPABASE_KEY` | The same publishable key. Never the secret or `service_role` key |
| `GEMINI_API_KEY` | Your Gemini key |

4. Click **Apply** and wait for the first build. Your address looks like `https://examprep-ai.onrender.com`.

Never set `DEV_PREVIEW` here. It turns sign-in off, and the app refuses to start with it on PostgreSQL.

## 3. Connect sign-in to the new address

In Supabase, open **Authentication → URL Configuration**:

- **Site URL:** `https://YOUR-ADDRESS.onrender.com`
- **Redirect URLs:** add `https://YOUR-ADDRESS.onrender.com/**` and keep the `localhost` ones.

For Google, open **Google Auth Platform → Audience** in Google Cloud and choose **Publish app**. Until then, only the test users you listed can sign in.

## 4. Check it

Open the address in a private window. Create an account, add a subject, upload a small PDF, ask a question and finish an aptitude test. Then sign in with a second account and check that it starts empty.

## Limits of the free plans

- **Render** stops the service after 15 minutes without visitors. The next visitor waits about a minute.
- **Uploaded files** on Render are lost at each restart. The text that was read stays in the database, so quizzes, answers and search still work. Only downloading the original stops working.
- **Supabase** pauses a project after about a week without use, and allows 500 MB of data.
- **Gemini** is shared by all visitors. Each person can make 20 AI requests in 10 minutes (`AI_REQUEST_LIMIT`), and Google's own limit for your key applies to everyone together. Set a budget alert if billing is on.

## Before many students use it

- Turn **Confirm email** on in Supabase, with your own email service (custom SMTP). Otherwise people can register with someone else's address.
- Ask someone with legal knowledge to review the Privacy and Terms pages. Resumes and notes are personal data.
- Make regular database backups. Supabase's free plan does not include them.

## Updates

Push to the connected branch, and Render builds the new version. Tables are updated before the new version starts.

To run the API tests on PostgreSQL, set `TEST_DATABASE_URL` to an **empty** database. The tests delete everything in it.
