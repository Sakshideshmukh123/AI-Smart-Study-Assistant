# Supabase accounts: setup and how it works

Visitors can browse the public workspace without signing in. Accounts add two sign-in pages (users and administrators), staff roles, and an admin page.

## 1. Add the connection settings

Create `.streamlit/secrets.toml` in the `ExamPrep-AI` folder:

```toml
SUPABASE_URL = "https://YOUR_PROJECT_REF.supabase.co"
SUPABASE_KEY = "YOUR_PUBLISHABLE_OR_ANON_KEY"
```

Never use the `service_role` or secret key in this app. Git already ignores this file. On Streamlit Community Cloud, paste the same lines into the app's Secrets settings.

## 2. Create the database objects

In Supabase Dashboard → **SQL Editor**, paste all of [supabase/schema.sql](supabase/schema.sql) and run it. It is safe to run again, and it also upgrades the table from the earlier version of this guide.

## 3. Choose how email confirmation works

Supabase's built-in email service is for testing: it has a low hourly limit and may only deliver to members of your Supabase team.

- **Local testing:** turn off **Confirm email** in the Email provider settings under Authentication. New users are signed in immediately.
- **Real users:** keep **Confirm email** on and set up custom SMTP. Under Authentication → **URL Configuration**, set the Site URL to your app's address (`http://localhost:8501` when running locally).

## 4. Run the app

```powershell
cd "E:\Value Momentum\ExamPrep-AI"
venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## 5. Create the first administrator

1. Select **Sign up** in the app and create your own account.
2. In the SQL Editor, run this with your email in lowercase:

   ```sql
   update public.profiles set role = 'Admin' where email = 'you@example.com';
   ```

3. In the app, sign out, then select **Log in** → **Administrator sign in**.

After this, administrators can promote other people from the **Admin** page.

## 6. Google sign-in

1. In Google Cloud, create a **Web application** OAuth client. Its authorized redirect URI is `https://YOUR_PROJECT_REF.supabase.co/auth/v1/callback`.
2. In Supabase → Authentication → **Sign In / Providers** → **Google**, turn it on and paste the Client ID and Client Secret. The secret belongs only there, not in this project.
3. In **URL Configuration**, add `http://localhost:8501/**` for the Streamlit app and `http://localhost:5173/**` for the React website to the Redirect URLs. Email confirmation and password reset links need them too.
4. While the Google app is in testing, add each tester under Google Auth Platform → **Audience** → **Test users**.

Open the app at `http://localhost:8501`, not `127.0.0.1` or another port. When you deploy, add `APP_URL = "https://your-app-address"` to the Streamlit secrets and add that address, followed by `/**`, to the Redirect URLs.

New Google users start as Students. An administrator can change their role on the **Admin** page. Turn **Confirm email** back on before real users join, so nobody can register with someone else's email address.

## 7. LinkedIn sign-in

1. In [LinkedIn Developers](https://www.linkedin.com/developers/apps), create an app. LinkedIn requires a company Page for it.
2. On the app's **Products** tab, request **Sign In with LinkedIn using OpenID Connect**.
3. On the **Auth** tab, add the redirect URL `https://YOUR_PROJECT_REF.supabase.co/auth/v1/callback`.
4. In Supabase → **Sign In / Providers** → **LinkedIn (OIDC)**, turn it on and paste the Client ID and Client Secret.

The Google and LinkedIn buttons appear only while the provider is turned on in Supabase. The app rechecks this about once a minute.

## Roles

| Role | Access |
| --- | --- |
| Student | All study tools |
| Faculty, Department / HOD | Study tools and the Faculty Hub |
| Admin | Everything above and the Admin page |

Everyone starts as a Student. Choosing Faculty or Department / HOD at sign-up only creates a request, which an administrator approves or declines. Role changes and suspensions reach signed-in users within about five minutes of activity.

## How it is protected

- Supabase Auth stores the passwords. Do not add a password column to `profiles`.
- A database trigger creates each profile. Users cannot insert profiles or change their own role.
- Row Level Security lets users read only their own profile. Only an active Admin can read or change others, and no Admin can change their own row through the app.
- Hiding a page in the menu is only for convenience. The database rules are what protect account data.

## Code map

- `services/auth_service.py`: all calls to Supabase, and error messages.
- `views/auth_view.py`: the user and administrator sign-in pages.
- `views/profile_view.py`: the profile page shown after sign-in. Users save their own details through the `update_my_profile` database function, which cannot change a role.
- `views/admin_view.py`: staff requests and user management.
- `app.py`: chooses the page and rechecks the signed-in user's access.

## Not included yet

- Password reset from the app.
- Staying signed in after a browser refresh. Streamlit starts a new session on refresh.
- Saving uploaded documents to an account. They last only for the current session.
