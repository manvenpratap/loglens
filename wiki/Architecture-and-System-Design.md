# LogLens — Architecture & System Design

> **Executive Overview**: High-performance, zero-cloud browser log forensics and trace analysis workstation. Processes multi-gigabyte log files and compressed archives (`.log`, `.txt`, `.gz`) entirely client-side using Web Worker thread pools, streaming regex tokenizers, and 60 FPS interactive visualizers.

All system architectures, operational workflows, execution sequences, data flow pipelines, and session lifecycles are embedded below as native Mermaid diagrams with full architectural explanations.

---

## 🏛️ 1. System Architecture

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

### Architectural Breakdown & Component Responsibilities
* **Offline Browser Sandbox**: Operates 100% inside the client's browser sandbox or desktop Tauri wrapper. Log telemetry never leaves the developer's workstation, guaranteeing zero data leakage for sensitive production logs, PII, and credentials.
* **Ingestion Engine**: Employs browser `FileReader` and `ReadableStream` APIs to process files in memory-efficient 2MB chunks. Native WebAssembly-compiled `pako` handles direct decompression of `.gz` and `.tar.gz` files on the fly.
* **Web Worker Thread Pool**: Dedicated background threads parse logs in parallel. By isolating CPU-heavy regex evaluation and timestamp parsing from the UI thread, the interface remains smooth and responsive at 60 FPS.
* **Rule Matcher & Token Wizard**: Pre-compiled regex automata for common formats (Log4j, Spring, Nginx, Envoy, JSON structured logs, custom stack traces) with auto-detection heuristics.
* **IndexedDB & RAM Session Cache**: Indexed storage maintaining chronological spans, thread IDs, log level indexes (DEBUG, INFO, WARN, ERROR), and parent-child correlation trees.
* **Visualization Suite**: Interactive D3 execution trees, Gantt waterfall spans, 3D call trace visualizers, and frequency distribution histograms.

---

## 🔄 2. Analysis & Parsing Workflow

```mermaid
flowchart LR
    A["1. Drop Log File\n(Raw .log or .gz)"] --> B["2. Decompress Stream\n(In-browser pako)"]
    B --> C["3. Chunk Slicer\n(Split into buffers)"]
    C --> D["4. Worker Regex Match\n(Parallel tokenization)"]
    D --> E["5. Hierarchy Assembler\n(Tree correlation)"]
    E --> F["6. Interactive Views\n(Gantt, Tree, 3D)"]
```

### Operational Workflow Stages
1. **File Ingestion**: Scans dropped files for MIME type and compression headers (`0x1F 0x8B` for gzip).
2. **Streaming Decompression**: If compressed, inflates chunks incrementally in memory without requiring full file allocation.
3. **Chunk Slicing**: Splits incoming character streams along newline boundaries into balanced work queues for worker allocation.
4. **Parallel Tokenization**: Workers evaluate log lines against active regex patterns, extracting timestamp, severity, logger name, thread name, trace ID, and message body.
5. **Hierarchical Tree Assembly**: Correlates independent log spans into nested execution trees using trace IDs, span parents, or indentation blocks.
6. **View Initialization**: Renders the multi-tier timeline, populating filtering chips, error count gauges, and search index structures.

---

## ⚡ 3. Parse & Render Execution Sequence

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

### Execution Sequence Details
* **Steps 1–3**: Drag-and-drop delivers a `File` object to the UI thread. The file reader streams byte arrays to the in-memory inflator, yielding decoded UTF-8 text strings.
* **Step 4**: The UI thread uses `Transferable Objects` to send chunk buffers to Web Workers without memory copy overhead.
* **Step 5**: Workers parse log tokens and stream structured records into IndexedDB tables and memory cache arrays.
* **Steps 6–8**: On completion signal, the main thread computes layout dimensions and instructs HTML5 Canvas and WebGL engines to render spans, yielding immediate interactive zoom and pan.

---

## 🌊 4. In-Memory Data Flow Pipeline

```mermaid
flowchart LR
    Raw["Raw Log Files\n(.log, .out, .gz)"] -->|"stream"| Decompress["Gzip Inflate\n(Streaming bytes)"]
    Decompress -->|"chunks"| Regex["Regex Parser\n(Timestamp, level, traceId)"]
    Rules["Config Rules\n(Patterns & tokens)"] -->|"rules"| Regex
    Regex -->|"spans"| Store[("Session Index\n(Indexed tree & spans)")]
    Store -->|"reactive"| Views["Interactive Views\n(Gantt, D3 Tree, 3D)"]
    Store -.->|"snapshot"| Export["Export Bundle\n(CSV, SVG, HTML, JIRA)"]
```

### Data Pipeline Mechanics & Invariants
* **Zero-Copy Streaming**: Avoids string duplication by maintaining byte offsets into the raw memory buffer where possible.
* **Indexed Symbol Maps**: Generates fast inverted indexes on logger names, severity levels, and thread IDs for sub-10ms filter queries across 500,000+ log lines.
* **Export Pipeline**: Generates self-contained standalone HTML interactive reports with embedded parsed spans, allowing developers to share forensic investigations with zero external tooling.

---

## ⏱️ 5. Session & Processing Lifecycle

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

### State Machine Transitions & Invariants
* **`Idle_Ready`**: Clean state. Memory buffers are empty; drag-and-drop dropzones are active.
* **`Reading_Stream`**: File handle active; progress meter updates based on byte read progress.
* **`Worker_Parsing`**: Parallel parsing active; background workers process chunk queues.
* **`Tree_Indexed`**: Tokens mapped into memory indices and hierarchy trees assembled.
* **`Active_Analysis`**: Full interactive mode. Supports regex filtering, timeframe slicing, thread isolation, and stack trace inspection.
* **`Parse_Error`**: Triggered on corrupted archives or unparseable formats, surfacing actionable syntax guidance without crashing the application.
