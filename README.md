# marketing_automation

Weekly marketing intelligence automation.

## Features
- Gemini generates a weekly marketing report
- Notion stores the full report
- Discord receives a short summary
- GitHub Actions runs it manually or on schedule

## Required GitHub Secrets
- GEMINI_API_KEY
- NOTION_API_KEY
- NOTION_DATABASE_ID
- DISCORD_WEBHOOK_URL

## Run
1. Push code to GitHub
2. Go to Actions
3. Run `weekly-marketing-report`
4. Check Notion and Discord

