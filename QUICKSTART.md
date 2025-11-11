# RAGenius - Quick Start Guide

## 1. Install Python Dependencies

Open PowerShell in the RAGenius folder and run:

```powershell
# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\activate

# Install requirements
pip install -r requirements.txt
```

## 2. Set Up OpenAI API Key

1. Copy the example environment file:
   ```powershell
   copy .env.example .env
   ```

2. Open `.env` in a text editor (Notepad, VS Code, etc.)

3. Add your OpenAI API key:
   ```env
   OPENAI_API_KEY=sk-your-actual-api-key-here
   ```

4. Save the file

## 3. Run RAGenius

```powershell
streamlit run app.py
```

Your browser should open automatically to `http://localhost:8501`

## 4. Use the Application

### Upload Documents
1. Click the file uploader in the sidebar
2. Select PDF or DOCX files
3. Click "Process Documents"
4. Wait for processing to complete

### Ask Questions
1. Type your question in the text box
2. Click "Get Answer"
3. View the AI-generated response

### Save Your Work
- Click "Save Index" to preserve your vector database
- Click "Load Index" to restore it later

## Troubleshooting

### Missing Dependencies
If you see import errors, make sure you've installed all requirements:
```powershell
pip install -r requirements.txt
```

### OpenAI API Errors
- Check that your API key is correct in `.env`
- Ensure you have credits in your OpenAI account
- Verify you're using the correct model names

### File Upload Issues
- Make sure your PDFs are text-based (not scanned images)
- Check that DOCX files aren't corrupted
- Verify you have write permissions in the `uploads/` folder

## Next Steps

- Read the full [README.md](../README.md) for detailed documentation
- Set up [Google Sheets logging](docs/google_sheets_setup.md) (optional)
- Configure [n8n workflows](docs/n8n_workflow_examples.md) (optional)
- Try the CLI: `python cli.py --help`

## Common Commands

```powershell
# Start the web app
streamlit run app.py

# Process documents via CLI
python cli.py process document1.pdf document2.docx

# Ask a question via CLI
python cli.py ask "What are the main findings?"

# View index statistics
python cli.py stats

# Stop the app
# Press Ctrl+C in the terminal
```

Enjoy using RAGenius! 🧠✨
