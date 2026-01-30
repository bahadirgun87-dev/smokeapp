# Playwright Smoke Test Engine

FastAPI-based web application for managing and running smoke tests using Playwright.

## Prerequisites

- Python 3.12+
- Supabase Project (PostgreSQL)

## Setup

1.  **Database**: Run the SQL in `schema.sql` in your Supabase SQL Editor.
2.  **Environment Variables**: Create a `.env` file or set the following environment variables:
    ```env
    SUPABASE_URL=https://your-project.supabase.co
    SUPABASE_KEY=your-anon-key
    ```
3.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    playwright install chromium
    ```
4.  **Run Application**:
    ```bash
    uvicorn main:app --host 0.0.0.0 --port 8000
    ```

## How to Add Test Scenarios

1.  Open the Dashboard at `http://localhost:8000/dashboard`.
2.  **Add a Site**: Enter a name and URL for the site you want to test.
3.  **Manage Scenarios**: Click the "Manage Scenarios" button for your site.
4.  **Add Steps**: Use the form to add test steps:
    - `navigate`: Set `Value` to the URL.
    - `click`: Set `Selector` to the CSS selector of the button/link.
    - `fill`: Set `Selector` and `Value`.
    - `wait`: Set `Value` to milliseconds (optional).
    - `check_text`: Set `Value` to the text to verify on page.
5.  **Run Test**: Go back to the main dashboard and click "Run Test".

## Error PGRST204

If you see an error mentioning `'name' column of 'sites'`, ensure you have run the latest `schema.sql` and try clicking **"Reload PostgREST config"** in Supabase Settings -> API.
