# Low-Level Design (LLD)
## RAG-Based Customer Support Assistant

### 1. Module-Level Design
* **Document Processing Module:** Handles the ingestion of PDF files. Uses `PyPDFLoader` to read the binary PDF file and extract plain text.
* **Chunking Module:** Implements `RecursiveCharacterTextSplitter`. Configured with `chunk_size=1000` and `chunk_overlap=200` to maintain contextual boundaries.
* **Embedding Module:** Utilizes the `langchain-google-genai` integration to access Google's embedding models (or a local HuggingFace model). Translates text chunks into vector arrays.
* **Vector Storage Module:** Manages the lifecycle of ChromaDB collections. Exposes methods to `add_documents` and `similarity_search`.
* **Retrieval Module:** Acts as the interface between the Query Processing Module and Vector Storage. Takes the user query, embeds it, and fetches the Top-K matching chunks.
* **Query Processing Module:** Formats the retrieved chunks and the user query into a structured LLM prompt template.
* **Graph Execution Module:** Configures the LangGraph `StateGraph`. Compiles the nodes and edges, creating the runtime environment for the workflow.
* **HITL Module:** Pauses the graph execution using LangGraph's `interrupt_before` functionality. Waits for external input (state update) via the UI before resuming execution.

### 2. Data Structures
* **Document Representation:**
  ```json
  {
    "page_content": "Return Policy: Customers can return within 30 days...",
    "metadata": {"source": "policy.pdf", "page": 1}
  }
  ```
* **Chunk Format:** Same as Document, but `page_content` length is constrained by `chunk_size`.
* **Embedding Structure:** A list/array of floats (e.g., `[0.012, -0.234, ..., 0.887]`) representing the vector.
* **Graph State Object:**
  ```python
  from typing import TypedDict, List

  class GraphState(TypedDict):
      question: str
      context: List[str]
      generation: str
      needs_escalation: bool
  ```

### 3. Workflow Design (LangGraph)
* **Nodes:**
  * `retrieve`: Fetches documents from ChromaDB based on `state["question"]`. Appends to `state["context"]`.
  * `generate`: Passes context and question to the LLM. Parses the JSON output to determine if the LLM can answer the question. Updates `state["generation"]` and `state["needs_escalation"]`.
  * `human_intervention`: A placeholder node that allows the human to inject an answer into `state["generation"]`.
* **Edges:**
  * `START -> retrieve`
  * `retrieve -> generate`
  * `generate -> conditional_router`
* **State Flow:** Data is strictly typed and passed from node to node, allowing mutations to the shared `GraphState`.

### 4. Conditional Routing Logic
A router function evaluates `state["needs_escalation"]`.
* **Criteria for Answer Generation:** If the LLM successfully maps the query to the retrieved context with high confidence.
* **Escalation Criteria:**
  * **Low Confidence / Missing Context:** The prompt specifically instructs the LLM to output an escalation flag if the context does not contain the answer.
  * **Complex Query / Intent:** Certain keywords or policy breaches (e.g., "refund after 60 days", "lawsuit", "angry") trigger a predefined routing rule.
* **Routing Decision:**
  * If `needs_escalation == True` -> Route to `human_intervention`.
  * If `needs_escalation == False` -> Route to `END`.

### 5. HITL Design
* **Trigger:** The conditional router directs the flow to the `human_intervention` node. LangGraph is configured with `interrupt_before=["human_intervention"]`.
* **Execution Pause:** The state is persisted in memory/SQLite. The graph execution halts and yields control back to the UI.
* **Human Action:** The UI alerts the human agent, displaying the user's `question` and the retrieved `context`. The human types a manual response.
* **Integration:** The UI resumes the graph by updating the state (`graph.update_state()`) with the human's input, effectively bypassing the LLM generation for that specific turn, and the graph completes (`END`).

### 6. API / Interface Design
* **Input Format:**
  * User Query: String (e.g., "How do I return a damaged item?")
* **Output Format:**
  * Bot Response: String (e.g., "You can return physical products within 30 days...")
* **Interaction Flow (Streamlit UI):**
  1. User enters text in chat input.
  2. Streamlit calls the LangGraph `invoke` method.
  3. If graph pauses, Streamlit renders an "Escalation Required" widget.
  4. Human inputs override, Streamlit calls `update_state` and resumes graph.

### 7. Error Handling
* **Missing Data:** If the PDF is not uploaded, the system catches the file error and prompts the user in the UI.
* **No Relevant Chunks Found:** If ChromaDB returns chunks with very low similarity scores, the `generate` node automatically flags `needs_escalation = True`.
* **LLM Failure:** Implements exponential backoff and retry mechanisms for API rate limits or downtime. Falls back to a generic "System offline, connecting to human agent" message.
