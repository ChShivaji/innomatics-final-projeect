# High-Level Design (HLD)
## RAG-Based Customer Support Assistant

### 1. System Overview
**Problem Definition:** Customer support agents are overwhelmed with repetitive queries regarding policies, return procedures, and basic troubleshooting. Manual resolution is slow and error-prone.
**Scope of the System:** The system aims to automate customer support by answering queries using a Retrieval-Augmented Generation (RAG) architecture. It uses a company-specific PDF knowledge base to generate accurate responses. When a query is complex, ambiguous, or the system's confidence is low, the workflow intelligently escalates the issue to a human agent via a Human-in-the-Loop (HITL) mechanism.

### 2. Architecture Diagram

```mermaid
graph TD
    %% User Interaction
    User([User CLI/Web UI]) --> |Query| StateGraph
    
    %% Document Ingestion Pipeline
    subgraph Document Ingestion Pipeline
        PDF[PDF Documents] --> Loader[Document Loader]
        Loader --> Chunker[Chunking Strategy]
        Chunker --> Embedder[Embedding Model]
        Embedder --> VectorDB[(Vector Database)]
    end

    %% Workflow Orchestration (LangGraph)
    subgraph LangGraph Orchestration Workflow
        StateGraph{Router / State Manager}
        RetrieveNode[Retrieve Context]
        GenerateNode[LLM Generation]
        HitlNode[Human-in-the-Loop]
        
        StateGraph -->|1. Route Query| RetrieveNode
        RetrieveNode -->|2. Search| VectorDB
        VectorDB -.->|Context Chunks| RetrieveNode
        RetrieveNode -->|3. Pass Context| GenerateNode
        
        GenerateNode -->|Evaluate Intent & Confidence| Condition{Conditional Logic}
        Condition -->|High Confidence| Output[Final Response]
        Condition -->|Low Confidence / Complex| HitlNode
        
        HitlNode -->|Human Input Provided| Output
    end

    Output --> User
```

### 3. Component Description
* **Document Loader:** Uses `PyPDFLoader` to read and extract text content from the PDF knowledge base.
* **Chunking Strategy:** `RecursiveCharacterTextSplitter` is employed to break documents into smaller, overlapping chunks (e.g., 1000 characters, 200 overlap). This ensures semantic context is preserved while fitting within LLM context windows.
* **Embedding Model:** Converts text chunks into high-dimensional vector representations. (e.g., `sentence-transformers` or `Google Generative AI Embeddings`).
* **Vector Store:** `ChromaDB` acts as the persistent vector database, enabling fast nearest-neighbor similarity searches.
* **Retriever:** Queries ChromaDB using the embedded user question to retrieve the top-K most relevant chunks.
* **LLM:** The core generative engine (e.g., Google Gemini Pro) that synthesizes the retrieved context and formulates the answer.
* **Graph Workflow Engine:** `LangGraph` orchestrates the data flow, maintaining the conversation state and managing transitions between Retrieval, Generation, and Escalation nodes.
* **Routing Layer:** A conditional edge in LangGraph that decides if the generated answer is sufficient or if an escalation is required based on specific criteria.
* **HITL Module:** A pause-and-resume mechanism where the graph execution interrupts, allowing a human operator to review the context and provide the correct response or override.

### 4. Data Flow
1. **Ingestion:** PDF -> Loaded as text -> Split into chunks -> Embedded -> Stored in ChromaDB.
2. **Querying Lifecycle:**
   * User inputs a question.
   * Query is converted into an embedding.
   * ChromaDB retrieves top relevant chunks based on cosine similarity.
   * LangGraph packages the Query + Context into a prompt.
   * LLM evaluates the prompt. If the answer can be confidently generated, it returns the response.
   * If the LLM indicates "Insufficient Information" or a "Complex Scenario", LangGraph routes the state to the HITL node.
   * Human provides input -> Final answer delivered to User.

### 5. Technology Choices
* **ChromaDB:** Chosen for its lightweight, fast, and local vector storage capabilities, ideal for prototyping and mid-scale production without heavy infrastructure overhead.
* **LangGraph:** Offers superior control over agentic workflows compared to standard LangChain Chains. It allows cyclic graphs, easy state management, and built-in support for human-in-the-loop interruptions.
* **LLM (Google Gemini):** Offers excellent reasoning, massive context windows, and cost-effective API access.
* **Streamlit:** Facilitates rapid development of an interactive web UI capable of demonstrating chat interfaces and HITL pause mechanisms seamlessly.

### 6. Scalability Considerations
* **Handling Large Documents:** Vector databases like Chroma can scale, but transitioning to a managed cloud vector DB (e.g., Pinecone, Weaviate) is recommended for enterprise scale. Asynchronous processing should be used for ingestion.
* **Increasing Query Load:** The LangGraph execution and LLM inference can be deployed as scalable microservices (e.g., using FastAPI and Docker on Kubernetes) to handle concurrent requests.
* **Latency Concerns:** To minimize latency, embedding models can be quantized or hosted locally. Caching frequent queries (Semantic Caching) can bypass the LLM entirely for common questions.
