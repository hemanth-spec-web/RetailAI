# RETAIL AI — AI BUSINESS ASSISTANT ARCHITECTURE

## 1. Executive Summary

The Retail AI Business Assistant is an enterprise-grade, database-grounded AI Store Operating System designed to serve as an AI Store Manager for physical retail operations. Unlike naive chatbots or unrestricted text-to-SQL agents, Retail AI implements a deterministic, multi-layered telemetry retrieval and reasoning architecture.

Every insight delivered to store managers is strictly grounded in real-time verified store telemetry across POS transactions, CCTV queue computer vision, shelf inventory levels, IoT temperature sensors, and predictive demand forecasts.

---

## 2. End-to-End System Architecture

```mermaid
flowchart TD
    User["Store Manager / Retail Executive"] -->|Natural Language Query| UI["Retail AI Web Frontend\n(React + TypeScript + Tailwind)"]
    UI -->|JWT Authenticated Request| API["FastAPI Gateway\n/api/v1/ai-chat/message"]
    
    subgraph Security & Tenant Boundary
        API --> Auth["JWT Token Validation (get_current_user)"]
        Auth --> Tenant["Tenant Scoping & Store Boundary\n(validate_store_access)"]
        Tenant --> Guardrail["Safety Layer (app.ai.safety)\n- Query Sanitization\n- Prompt Injection Defense\n- Tool Loop Breaker"]
    end

    subgraph Reasoning & Telemetry Pipeline
        Guardrail --> Intent["Tool Selector / Intent Router\n(app.ai.tool_registry)"]
        Intent --> Dispatcher["Scoped Tool Dispatcher"]
        
        subgraph Scoped Read-Only Tools [app.ai.tools]
            Dispatcher --> T1["Sales Engine\n(get_sales_summary, trends, basket)"]
            Dispatcher --> T2["Inventory Engine\n(get_inventory_status, low_stock, stockouts)"]
            Dispatcher --> T3["Queue & CCTV Vision\n(get_queue_status, wait_times)"]
            Dispatcher --> T4["Footfall & Heatmaps\n(get_footfall_summary, customer_flow)"]
            Dispatcher --> T5["Margin & Profit Engine\n(get_margin_summary, category_margin)"]
            Dispatcher --> T6["Alerts & IoT Telemetry\n(get_active_alerts, recent_alerts)"]
        end
        
        T1 & T2 & T3 & T4 & T5 & T6 --> DB[(Store Database\nSQLAlchemy Async)]
    end

    subgraph Grounding & Synthesis Layer
        Dispatcher --> Grounding["Grounding & Evidence Compiler\n(app.ai.grounding)"]
        Grounding --> Packets["Structured Evidence Items\n+ Concrete Action Suggestions"]
        Packets --> Provider["LLM Provider Abstraction\n(app.ai.provider)"]
        Provider -->|Configured| Gemini["Google Gemini 1.5 Flash\n(Google GenAI API)"]
        Provider -->|Offline / Fallback| Fallback["Grounded Deterministic\nSynthesizer (Zero Hallucination)"]
    end

    subgraph Persistence & Action Center
        Gemini & Fallback --> Persist["Conversation & Message State\n(conversations, conversation_messages)"]
        Persist --> Response["Structured API Response\n(Answer + Grounded Evidence + Actions)"]
        Response --> UI
        UI -->|Deploy Action| ActionCenter["Action Center Integration\n(app.api.v1.action_center)"]
    end
```

---

## 3. Core Architectural Modules

### 3.1 Strict Multi-Tenant Security & Tool Scoping (`app/api/v1/auth.py`, `app/ai/safety.py`)
- **No LLM Overrides**: The LLM is never permitted to choose the `org_id` or `store_id`. The store boundary is resolved deterministically from the user's verified JWT token.
- **No SQL Execution**: The assistant has zero direct SQL query generation capabilities, completely eliminating SQL injection risks.
- **Safety Guardrails**: Input strings are restricted to 1,000 characters and filtered against compiled prompt injection / jailbreak patterns.
- **Tool Budgeting**: Prevents execution recursion or infinite loops by enforcing a hard ceiling of 6 tool calls per query cycle.

### 3.2 Tool Registry & Controlled Read-Only Execution (`app/ai/tool_registry.py`, `app/ai/tools/`)
All tools are defined as asynchronous Python functions taking `store_id: str, db: AsyncSession` as mandatory parameters.
- `app.ai.tools.sales`: Computes store gross sales, transactions, average basket value, and period-over-period growth.
- `app.ai.tools.inventory`: Identifies low-stock SKUs, calculates hours-to-stockout based on hourly sales velocity, and flags perishable expiration risks.
- `app.ai.tools.queues`: Inspects active lane counts, average wait time in seconds, queue length per counter, and checkout SLA breaches (>120s).
- `app.ai.tools.footfall`: Computes customer entries, conversion rates, and hourly flow patterns.
- `app.ai.tools.margins`: Evaluates gross margin percentage, category profit contribution, and loss-leader traffic drivers.
- `app.ai.tools.alerts`: Queries unresolved high-severity hardware and operational incident logs.

### 3.3 Evidence Grounding & Action Suggestion Layer (`app/ai/grounding.py`)
- **Fact Extraction**: Every executed tool output is parsed into strongly typed `EvidenceItem` objects containing metric names, observed numeric values, data source names, and measurement timestamps.
- **Action Synthesis**: Automatically generates high-ROI operational recommendations (e.g., dispatching staff to open additional cashier lanes during queue congestion, approving purchase orders for depleted items).

### 3.4 Provider Abstraction & Zero-Hallucination Fallback (`app/ai/provider.py`)
- **`GeminiProvider`**: Leverages Google Gemini 1.5 Flash via REST/HTTP endpoints with strict temperature controls (`0.1 - 0.2`) and systematic anti-hallucination system instructions.
- **`LocalFallbackProvider`**: Seamless, deterministic fallback that compiles real database evidence into structured findings, root cause analyses, and action recommendations when offline or when no API key is provided.

### 3.5 Conversation State & Memory (`app/models/models.py`, `app/api/v1/ai_chat.py`)
- Stores complete conversational threads in `conversations` and `conversation_messages` tables with tenant foreign keys (`org_id`, `store_id`, `user_id`).
- Full message context, evidence packets, and recommendations are persisted and accessible via REST CRUD endpoints (`GET/DELETE /api/v1/ai-chat/conversations`).

---

## 4. Frontend Integration (`frontend/src/pages/AIAssistantView.tsx`)

The modern frontend UI features:
1. **Interactive Sidebar**: Full conversation thread management, historical session browsing, and single-click new session creation.
2. **Telemetry Evidence Drawer**: Collapsible verified telemetry badges displaying the exact database facts, metrics, and timestamps used to generate each response.
3. **One-Click Action Deployment**: Single-click `[Deploy Action]` button that instantly transfers AI recommendations to the store's Action Center for task assignment and SLA tracking.
4. **Quick Telemetry Prompt Pills**: Instant query shortcuts for revenue, inventory risks, queue latency, and profit margins.
