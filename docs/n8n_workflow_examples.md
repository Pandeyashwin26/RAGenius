# Example n8n Workflow Configuration for RAGenius

This document provides example n8n workflow configurations for automating document ingestion into RAGenius.

## Workflow 1: Google Drive Monitor

Monitor a Google Drive folder and automatically process new documents.

```json
{
  "name": "RAGenius Google Drive Monitor",
  "nodes": [
    {
      "name": "Google Drive Trigger",
      "type": "n8n-nodes-base.googleDriveTrigger",
      "position": [250, 300],
      "parameters": {
        "triggerOn": "fileCreated",
        "watchFolder": "RAGenius Documents",
        "filters": {
          "mimeTypes": [
            "application/pdf",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          ]
        }
      }
    },
    {
      "name": "Download File",
      "type": "n8n-nodes-base.googleDrive",
      "position": [450, 300],
      "parameters": {
        "operation": "download",
        "fileId": "={{$json.id}}"
      }
    },
    {
      "name": "HTTP Request to RAGenius",
      "type": "n8n-nodes-base.httpRequest",
      "position": [650, 300],
      "parameters": {
        "method": "POST",
        "url": "http://localhost:8501/api/upload",
        "bodyParameters": {
          "file": "={{$json.data}}",
          "filename": "={{$node['Google Drive Trigger'].json.name}}"
        }
      }
    },
    {
      "name": "Slack Notification",
      "type": "n8n-nodes-base.slack",
      "position": [850, 300],
      "parameters": {
        "channel": "#ragenius",
        "text": "New document processed: {{$node['Google Drive Trigger'].json.name}}"
      }
    }
  ]
}
```

## Workflow 2: Email Attachment Processor

Process PDF/DOCX attachments from emails.

```json
{
  "name": "RAGenius Email Monitor",
  "nodes": [
    {
      "name": "Gmail Trigger",
      "type": "n8n-nodes-base.gmailTrigger",
      "position": [250, 300],
      "parameters": {
        "filters": {
          "hasAttachment": true,
          "labels": ["RAGenius"]
        }
      }
    },
    {
      "name": "Extract Attachments",
      "type": "n8n-nodes-base.emailReadImap",
      "position": [450, 300],
      "parameters": {
        "options": {
          "downloadAttachments": true,
          "attachmentsPrefix": "ragenius_"
        }
      }
    },
    {
      "name": "Filter PDF/DOCX",
      "type": "n8n-nodes-base.filter",
      "position": [650, 300],
      "parameters": {
        "conditions": {
          "string": [
            {
              "value1": "={{$json.attachment.contentType}}",
              "operation": "contains",
              "value2": "pdf,docx"
            }
          ]
        }
      }
    },
    {
      "name": "Notify RAGenius",
      "type": "n8n-nodes-base.httpRequest",
      "position": [850, 300],
      "parameters": {
        "method": "POST",
        "url": "http://localhost:8501/webhook/document",
        "bodyParameters": {
          "event": "new_document",
          "filename": "={{$json.attachment.filename}}",
          "source": "email"
        }
      }
    }
  ]
}
```

## Setup Instructions

1. Install n8n (if not already installed):
   ```bash
   npm install -g n8n
   ```

2. Start n8n:
   ```bash
   n8n start
   ```

3. Import the workflow:
   - Open n8n UI (usually http://localhost:5678)
   - Click "Import from File" or "Import from Clipboard"
   - Paste the workflow JSON

4. Configure credentials:
   - Set up Google Drive credentials
   - Set up Gmail/Email credentials
   - Set up Slack credentials (if using notifications)

5. Update webhook URL in RAGenius `.env`:
   ```env
   N8N_WEBHOOK_URL=http://localhost:5678/webhook/ragenius
   ```

6. Activate the workflow

## Webhook Endpoints

RAGenius can receive these webhook events:

- `document_processed`: Notification when document is processed
  ```json
  {
    "event": "document_processed",
    "timestamp": "2025-11-11T10:30:00Z",
    "data": {
      "filename": "report.pdf",
      "num_chunks": 42
    }
  }
  ```

- `question_answered`: Notification when question is answered
  ```json
  {
    "event": "question_answered",
    "timestamp": "2025-11-11T10:35:00Z",
    "data": {
      "question": "What are the key findings?",
      "answer": "The key findings include...",
      "num_chunks": 5
    }
  }
  ```
