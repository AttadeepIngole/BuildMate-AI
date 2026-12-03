
flowchart TD
    A["Customer / Company Staff"] --> B["BuildMate AI - Streamlit Web App"]

    B --> C["Customer Enquiry Form"]
    B --> D["AI Assistant"]
    B --> E["Lead Management Dashboard"]
    B --> F["Company Knowledge Base"]

    C --> G[("SQLite Database")]
    F <--> G
    E <--> G

    C --> H["Gmail SMTP Automation"]
    H --> I["Company Email Inbox"]

    D --> J["Google Gemini API"]
    F --> K["Verified Company Information"]
    K --> D
    J --> D
    D --> L["AI-Generated Response"]

    E --> M["Lead Status Tracking"]
    E --> N["CSV Export"]

    O["GitHub Repository"] --> P["Streamlit Community Cloud"]
    P --> B
    Q["Streamlit Secrets"] --> P
