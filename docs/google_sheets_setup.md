# Google Sheets Logging Setup Guide

This guide walks you through setting up Google Sheets logging for RAGenius to create an audit trail of all questions and answers.

## Prerequisites

- Google account
- Google Cloud Platform (GCP) account (free tier is sufficient)

## Step-by-Step Instructions

### 1. Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click "Select a project" → "New Project"
3. Name it "RAGenius" and click "Create"

### 2. Enable Google Sheets API

1. In the Google Cloud Console, go to "APIs & Services" → "Library"
2. Search for "Google Sheets API"
3. Click on it and click "Enable"
4. Also enable "Google Drive API" (repeat the same process)

### 3. Create Service Account

1. Go to "APIs & Services" → "Credentials"
2. Click "Create Credentials" → "Service Account"
3. Name it "ragenius-logger"
4. Click "Create and Continue"
5. Skip the optional steps and click "Done"

### 4. Generate Service Account Key

1. In the Credentials page, find your service account
2. Click on the service account email
3. Go to the "Keys" tab
4. Click "Add Key" → "Create new key"
5. Choose "JSON" format
6. Click "Create" - a JSON file will be downloaded

### 5. Save Credentials

1. Rename the downloaded file to `google_credentials.json`
2. Move it to `RAGenius/credentials/google_credentials.json`

### 6. Create Google Sheet

1. Go to [Google Sheets](https://sheets.google.com)
2. Create a new spreadsheet
3. Name it "RAGenius Logs"
4. Copy the Sheet ID from the URL:
   ```
   https://docs.google.com/spreadsheets/d/SHEET_ID_HERE/edit
   ```

### 7. Share Sheet with Service Account

1. Open the credentials JSON file
2. Find the "client_email" field (looks like `ragenius-logger@project.iam.gserviceaccount.com`)
3. In Google Sheets, click "Share"
4. Paste the client_email
5. Give it "Editor" permissions
6. Click "Send" (uncheck "Notify people")

### 8. Configure RAGenius

Update your `.env` file:

```env
ENABLE_LOGGING=true
GOOGLE_SHEETS_CREDENTIALS=./credentials/google_credentials.json
GOOGLE_SHEET_ID=your_sheet_id_here
```

### 9. Test the Setup

1. Start RAGenius: `streamlit run app.py`
2. Upload a document and ask a question
3. Check your Google Sheet - you should see a new row with:
   - Timestamp
   - Question
   - Answer
   - Chunks Retrieved
   - Session ID

## Sheet Structure

The Google Sheet will have these columns:

| Timestamp | Question | Answer | Chunks Retrieved | Session ID |
|-----------|----------|--------|------------------|------------|
| 2025-11-11 10:30:00 | How does RAGenius work? | RAGenius uses... | 5 | abc123 |

## Troubleshooting

### "Permission denied" error

- Make sure you shared the sheet with the service account email
- Verify the email in the credentials JSON matches the one you shared with

### "Credentials not found" error

- Check the file path in `.env` is correct
- Ensure `google_credentials.json` is in the `credentials/` folder

### "API not enabled" error

- Enable both Google Sheets API and Google Drive API in GCP Console
- Wait a few minutes for changes to propagate

## Daily Summary

You can retrieve a daily summary of questions using the logger:

```python
from src.logger import QuestionLogger

logger = QuestionLogger()
summary = logger.get_daily_summary("2025-11-11")
print(f"Total questions: {summary['total_questions']}")
```

## Best Practices

1. **Regular Backups**: Export the sheet periodically
2. **Access Control**: Keep credentials file secure and never commit to git
3. **Monitoring**: Set up Google Sheets alerts for unusual activity
4. **Data Retention**: Archive old data to keep the sheet performant
5. **Privacy**: Be mindful of sensitive information in logged questions/answers

## Alternative: File-Based Logging

If you don't want to use Google Sheets, RAGenius also supports simple file-based logging:

```python
from src.logger import FileLogger

logger = FileLogger("logs/questions.log")
logger.log_question("How does this work?", "It works by...", 5)
```

This creates a text file with all questions and answers in `logs/questions.log`.
