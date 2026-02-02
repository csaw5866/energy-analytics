# How to Upload to GitHub

This guide walks you through uploading your Energy Sales Intelligence & Analytics Platform to GitHub.

## Prerequisites

- GitHub account (create one at https://github.com if needed)
- Git installed on your machine (`brew install git` on macOS)
- You're in the project directory: `/Users/joeyhieronimy/Projects/energy-analytics/`

---

## Step 1: Create a Repository on GitHub

1. Go to https://github.com/new
2. Fill in the repository details:
   - **Repository name**: `energy-analytics` (or choose your own)
   - **Description**: "Production-ready energy sales intelligence and analytics platform with ETL, ML segmentation, and GDPR compliance"
   - **Visibility**: Select "Public" (for portfolio showcase) or "Private" (for personal use)
   - **Initialize repository**: Leave unchecked (we'll push existing code)
3. Click **Create repository**
4. Copy the URL from the next page (looks like `https://github.com/yourusername/energy-analytics.git`)

---

## Step 2: Initialize Git in the Project

```bash
cd /Users/joeyhieronimy/Projects/energy-analytics

# Initialize git (if not already done)
git init

# Add all files
git add .

# Create initial commit
git commit -m "Initial commit: Energy analytics platform with ETL, ML, governance, and dashboard"
```

---

## Step 3: Add Remote and Push to GitHub

```bash
# Replace with YOUR repository URL from Step 1
git remote add origin https://github.com/yourusername/energy-analytics.git

# Rename branch to main (GitHub default)
git branch -M main

# Push code to GitHub
git push -u origin main
```

You'll be prompted for authentication. Choose one of:

### Option A: GitHub Token (Recommended - 2024+)
1. Go to https://github.com/settings/tokens
2. Click **Generate new token** → **Generate new token (classic)**
3. Select scopes: `repo` (full control of private repositories)
4. Click **Generate token**
5. Copy the token (you'll only see it once!)
6. When prompted for password, paste the token

### Option B: SSH Key
1. Generate SSH key:
   ```bash
   ssh-keygen -t ed25519 -C "your_email@example.com"
   ```
2. Add to GitHub: https://github.com/settings/keys
3. Use SSH URL: `git@github.com:yourusername/energy-analytics.git`

### Option C: Interactive Authentication
- Click the link GitHub provides
- Authorize the access
- Return to terminal

---

## Step 4: Verify Upload

```bash
# Check remote is configured
git remote -v

# Check branch
git branch

# Visit your repository
# https://github.com/yourusername/energy-analytics
```

---

## Step 5: (Optional) Add More Details

### Update README with GitHub link
Edit the first section of `README.md`:
```markdown
# Energy Sales Intelligence & Analytics Platform

A production-ready data analytics platform for energy companies...

**Repository**: https://github.com/yourusername/energy-analytics

**Status**: ✅ Production-ready | Fully tested | MIT Licensed
```

### Add .gitignore (if not present)
Create `.gitignore` to exclude unnecessary files:
```
.venv/
__pycache__/
*.pyc
.DS_Store
*.log
data/raw/
data/cleaned/
data/curated/
*.db
.vscode/
.idea/
```

### Add LICENSE
```bash
# MIT License (recommended for portfolios)
curl https://opensource.org/licenses/MIT > LICENSE
```

### Add topics to help discovery
On GitHub repo page → Settings → About → Add topics:
- `data-analytics`
- `energy`
- `python`
- `machine-learning`
- `etl`
- `gdpr-compliance`
- `streamlit`

---

## Common Git Commands

### After making changes locally:
```bash
# See what changed
git status

# Stage changes
git add .

# Commit
git commit -m "Description of changes"

# Push to GitHub
git push
```

### Clone your repo later:
```bash
git clone https://github.com/yourusername/energy-analytics.git
cd energy-analytics
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run_pipeline.py
```

---

## Sharing Your Project

Once uploaded, share your GitHub profile link:
- **For recruiters**: "Check out my portfolio: https://github.com/yourusername"
- **In CV**: Add "GitHub: github.com/yourusername"
- **In interviews**: "You can see my work at github.com/yourusername/energy-analytics"

---

## Troubleshooting

### "fatal: not a git repository"
```bash
git init
git add .
git commit -m "Initial commit"
```

### "remote repository not found"
- Double-check the URL from Step 1
- Make sure you created the repo on GitHub first

### "authentication failed"
- Use GitHub token instead of password
- Or generate SSH key and use SSH URL

### Want to change the repo name/URL later?
```bash
# Rename locally
git remote set-url origin https://github.com/yourusername/new-name.git

# Push again
git push -u origin main
```

---

## Best Practices for a Great Portfolio Project

✅ **Do:**
- Add a meaningful commit message
- Include screenshots/GIFs in README
- Document how to run the project
- Show off your analytics insights
- Link to live dashboard (if deployed)

❌ **Don't:**
- Commit large data files (.db > 100MB) - use .gitignore
- Commit API keys or credentials - use environment variables
- Make messy commits - write clear messages
- Forget to document setup instructions

---

## Next Steps

1. ✅ Upload to GitHub
2. 📸 Add screenshots to README
3. 📹 Create a demo video (optional but impressive!)
4. 🔗 Add GitHub link to LinkedIn/CV
5. 💬 Be ready to discuss your project in interviews

---

**Good luck! Your project is portfolio-ready.** 🚀
