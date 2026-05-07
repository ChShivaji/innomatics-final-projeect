# Technical Documentation
## RAG-Based Customer Support Assistant

### 1. Introduction
**What is RAG?**
Retrieval-Augmented Generation (RAG) is a technique that grounds Large Language Models (LLMs) on external, proprietary knowledge bases. Instead of relying solely on the LLM's pre-trained weights, RAG retrieves relevant information from a database and provides it as context to the LLM, enabling accurate and domain-specific answers.

**Why is it needed?**
LLMs are prone to hallucination (inventing facts) and lack knowledge of private company data (e.g., specific return policies, internal procedures). RAG solves this by ensuring the LLM only answers based on provided documents.

**Use Case Overview:**
We are building a Customer Support Assistant. It ingests the company's policy documents (PDF), searches these documents when a customer asks a question, and formulates an answer. If the question is outside the scope of the document, it escalates to a human.

### 2. System Architecture Explanation
The system follows a standard RAG pipeline orchestrated by a LangGraph state machine:
1. **Ingestion:** PDFs are processed offline. Text is extracted, chunked, embedded, and stored in ChromaDB.
2. **Retrieval:** When a query arrives, it is embedded. ChromaDB performs a similarity search to find the Top-3 chunks matching the query.
3. **Generation & Orchestration:** LangGraph manages the state. The retrieved context and user query are passed to the Gemini LLM.
4. **Conditional Routing:** The LLM's output is parsed. If the LLM indicates it cannot answer based on context, LangGraph triggers an interrupt.
5. **HITL:** Execution pauses, the UI prompts a human agent to answer, and execution resumes with the human's response.

### 3. Design Decisions
* **Chunk Size Choice:** A chunk size of 1000 characters with 200 overlap was chosen. 1000 characters is large enough to capture complete paragraphs of a policy, while the 200 overlap prevents sentences from being cut off arbitrarily, preserving semantic meaning.
* **Embedding Strategy:** `sentence-transformers` (or Google Embeddings) are used to map semantic meaning. This allows the system to match "How do I get my money back?" to a document containing "Refund Procedure", even if the exact words differ.
* **Retrieval Approach:** Top-K nearest neighbor search (k=3). Retrieving 3 chunks provides enough context without overwhelming the LLM's context window or diluting the prompt with irrelevant data.
* **Prompt Design Logic:** The prompt strictly instructs the LLM: "Answer the question based ONLY on the following context. If the context does not contain the answer, reply exactly with 'ESCALATE'". This deterministic prompt is crucial for the routing logic.

### 4. Workflow Explanation (LangGraph)
LangGraph allows us to define cyclic workflows and manage state across multiple turns.
* **Nodes:** We define Python functions as nodes (`retrieve_node`, `generate_node`, `hitl_node`). Each node receives the current `GraphState` dictionary, mutates it, and returns the updated state.
* **State Transitions:** The graph transitions strictly defined by edges. `START -> retrieve -> generate`.
* **Memory/Checkpointer:** LangGraph uses `MemorySaver` to checkpoint the state. This is what allows the `interrupt_before` functionality to pause execution and wait for human input without losing the conversation context.

### 5. Conditional Logic
* **Intent Detection:** The `generate` node acts as a classifier. Based on the system prompt, it sets `needs_escalation = True` in the state if it outputs the 'ESCALATE' keyword.
* **Routing Decisions:** The LangGraph conditional edge inspects `state["needs_escalation"]`. If true, it routes to `hitl_node`. If false, it routes to `END`.

### 6. HITL Implementation
* **Role of Human Intervention:** The human acts as a safety net. They review questions the AI cannot confidently answer, ensuring high customer satisfaction and preventing incorrect AI responses.
* **Benefits:** Eliminates hallucination risk on complex edge cases.
* **Limitations:** Requires human staffing, breaking full automation. UI synchronization with the Graph state can be complex in stateful web apps.

### 7. Challenges & Trade-offs
* **Retrieval Accuracy vs. Speed:** Increasing `k` (retrieving more chunks) improves accuracy but increases LLM inference cost and latency.
* **Chunk Size vs. Context Quality:** Smaller chunks lead to higher retrieval precision but lose broad context. Larger chunks have more context but dilute the specific answer.
* **Cost vs. Performance:** Running open-source models locally is cheap but slow. Using proprietary APIs (Gemini) is fast and performant but incurs per-token costs.

### 8. Testing Strategy
* **Testing Approach:** We simulate queries ranging from highly specific policy questions to completely unrelated questions.
* **Sample Queries:**
  * *In-context:* "What is the return policy for physical items?" (Expected: RAG Answer)
  * *Out-of-context:* "How do I cook pasta?" (Expected: Escalation trigger)
  * *Complex:* "I want a refund for an item I bought 60 days ago." (Expected: Escalation trigger based on complex intent).

### 9. Future Enhancements
* **Multi-document Support:** Implementing metadata filtering in ChromaDB to search across multiple different manuals (e.g., separating HR policies from Customer policies).
* **Feedback Loop:** Saving human corrections back into the vector database to fine-tune the retrieval or improve the prompt over time.
* **Memory Integration:** Adding long-term memory to the LangGraph state so the bot remembers user details across sessions.
* **Deployment:** Containerizing the backend with Docker and deploying via AWS ECS or Google Cloud Run.
