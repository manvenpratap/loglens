# LogLens — Architecture & System Design

> **Overview**: Zero-cloud offline log forensics workbench, Web Worker regex streaming, and 60 FPS timeline analytics.

All system diagrams, operational workflows, execution sequences, data flow pipelines, and lifecycle state machines below are embedded natively using standard GitHub Mermaid syntax.

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    User["👤 Dev / SRE\n(Browser / Tauri Shell)"]

    subgraph Sandbox["🌐 Browser Offline Sandbox (100% Local)"]
        FileReader["📥 Ingestion Engine\n(Drag & Drop / .gz)"]
        
        subgraph Workers["⚙️ Web Worker Thread Boundary"]
            WorkerPool["⚡ Web Worker Pool\n(Regex Parser Threads)"]
            RuleEngine["🛡️ Rule Matcher\n(Regex & Token Wizard)"]
        end

        MemStore[("💾 Session Cache\n(IndexedDB / RAM State)")]
        Views["📊 Visualization Suite\n(Gantt, Tree, 3D, Stats)"]
        Exporter["📤 Export Subsystem\n(HTML, SVG, CSV, JIRA)"]
    end

    User -->|"drops log"| FileReader
    FileReader -->|"stream chunks"| WorkerPool
    RuleEngine -->|"compiled patterns"| WorkerPool
    WorkerPool -->|"parsed entries"| MemStore
    MemStore -->|"telemetry"| Views
    MemStore -.->|"snapshot"| Exporter
```

---

## 🔄 Analysis & Parsing Workflow

```mermaid
flowchart LR
    A["1. Drop Log File\n(Raw .log or .gz)"] --> B["2. Decompress Stream\n(In-browser pako)"]
    B --> C["3. Chunk Slicer\n(Split into buffers)"]
    C --> D["4. Worker Regex Match\n(Parallel tokenization)"]
    D --> E["5. Hierarchy Assembler\n(Tree correlation)"]
    E --> F["6. Interactive Views\n(Gantt, Tree, 3D)"]
```

---

## ⚡ Parse & Render Execution Sequence

```mermaid
sequenceDiagram
    autonumber
    actor User as Dev / SRE
    participant UI as Main UI Thread
    participant Inflator as Gzip Inflator
    participant Worker as Web Worker Pool
    participant State as IndexedDB / Memory
    participant Canvas as Canvas & 3D Engine

    User->>UI: Drop log / .gz file
    UI->>Inflator: ArrayBuffer stream
    Inflator-->>UI: Text chunks
    UI->>Worker: postMessage(chunks)
    Worker->>State: Commit structured spans
    State-->>UI: Parse completed (100%)
    UI->>Canvas: Draw Timeline & Tree
    Canvas-->>User: Interactive 60 FPS View
```

---

## 🌊 In-Memory Data Flow Pipeline

```mermaid
flowchart LR
    Raw["Raw Log Files\n(.log, .out, .gz)"] -->|"stream"| Decompress["Gzip Inflate\n(Streaming bytes)"]
    Decompress -->|"chunks"| Regex["Regex Parser\n(Timestamp, level, traceId)"]
    Rules["Config Rules\n(Patterns & tokens)"] -->|"rules"| Regex
    Regex -->|"spans"| Store[("Session Index\n(Indexed tree & spans)")]
    Store -->|"reactive"| Views["Interactive Views\n(Gantt, D3 Tree, 3D)"]
    Store -.->|"snapshot"| Export["Export Bundle\n(CSV, SVG, HTML, JIRA)"]
```

---

## ⏱️ Session & Processing Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Idle_Ready: Awaiting File Drop
    Idle_Ready --> Reading_Stream: File Dropped
    Reading_Stream --> Worker_Parsing: Stream Buffers Loaded
    Worker_Parsing --> Tree_Indexed: All Chunks Parsed
    Worker_Parsing --> Parse_Error: Malformed Gzip / Pattern
    Parse_Error --> [*]
    Tree_Indexed --> Active_Analysis: Render Gantt & Tree Views
    Active_Analysis --> Session_Exported: Save .lls / Report
    Active_Analysis --> Idle_Ready: Reset Session
    Session_Exported --> [*]
```
