# Salesforce CRM AI Assistant 🤖💼

A powerful, secure Salesforce CRM assistant built using the Google **Agent Development Kit (ADK)** and **Composio's Tool-Router SDK**. This agent leverages the capabilities of **Gemini 2.5 Flash** to perform structured CRM data operations (CRUD) and provide Salesforce architectural guidance.

## Features

- **SOQL Query execution**: Search and retrieve contact and account information securely using SOQL.
- **Account & Opportunity Management**: List, update, and manage CRM records.
- **Secure Tool Filtering**: Only exposes the minimum required toolset (`SALESFORCE_RUN_SOQL_QUERY`, `SALESFORCE_LIST_ACCOUNTS`, `SALESFORCE_UPDATE_ACCOUNT`, etc.) to enforce security and efficiency.
- **Built-in Planning & Reasoning**: Utilizes Gemini's reasoning capabilities for complex architectural and design questions.
- **Exponential Backoff**: Implements robust error handling and rate-limit retries for high availability.

---

## Architecture & Code Structure

The workspace is structured as follows:

```
adk-sf-workspace/
├── adk_sf_agent/
│   ├── agent.py          # Main entrypoint running the ADK conversational loop
│   ├── .env              # Local environment credentials (git ignored)
│   └── .adk/             # Local ADK configuration and session database
├── .gitignore            # Git exclusion rules
├── .env.example          # Environment variable template
└── README.md             # Project documentation (this file)
```

---

## Prerequisites

Before running the assistant, ensure you have:
1. **Python 3.10+** installed.
2. A **Google Cloud Project** with Vertex AI enabled (or access to Gemini API credentials).
3. A **Composio** account and API key.
4. Access to a **Salesforce** Developer or Sandbox environment.

---

## Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/gamezsal/adk-sf-workspace.git
   cd adk-sf-workspace
   ```

2. **Set up a Virtual Environment & install dependencies:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install google-adk composio-core python-dotenv
   ```

3. **Configure Environment Variables:**
   Copy the example environment file and fill in your credentials:
   ```bash
   cp .env.example adk_sf_agent/.env
   ```
   Open `adk_sf_agent/.env` and update the following values:
   ```env
   GOOGLE_GENAI_USE_VERTEXAI=1
   GOOGLE_CLOUD_PROJECT=your-gcp-project-id
   GOOGLE_CLOUD_LOCATION=us-central1
   COMPOSIO_API_KEY=your_composio_api_key
   COMPOSIO_USER_ID=your_composio_user_email
   ```

---

## Running the Assistant

Execute the agent script to start the interactive command-line session:

```bash
python adk_sf_agent/agent.py
```

Upon launching, if this is your first session, Composio will orchestrate the Salesforce OAuth flow. Follow the terminal prompt instructions to complete authentication. Once connected, you can interact with the assistant:

```
🟢 Salesforce Assistant ready. Type 'exit' to quit.

>>> Show me our list of accounts.
```

---

## Security Policy

This project strictly enforces **least privilege access** on tool usage:
- Direct destructive actions (like deletion) trigger confirmation logic.
- Only the specific tools explicitly required for operations are loaded via the `McpToolset`'s `tool_filter`.
- Sensitive environment variables are excluded from version control by default.

---

## License

This project is licensed under the MIT License - see the LICENSE file for details.
