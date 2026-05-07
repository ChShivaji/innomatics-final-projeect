import streamlit as st
import os
import uuid
from src.document_processor import load_and_chunk_pdf
from src.vector_store import VectorStore
from src.graph_workflow import WorkflowOrchestrator

st.set_page_config(page_title="RAG Support Assistant", layout="wide")

# Initialize session state for persistent data
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []
if "graph" not in st.session_state:
    st.session_state.graph = None
if "vector_store" not in st.session_state:
    st.session_state.vector_store = VectorStore()
if "db_initialized" not in st.session_state:
    st.session_state.db_initialized = False

st.title("🛡️ RAG Customer Support Assistant (with HITL)")

# Sidebar for settings
with st.sidebar:
    st.header("⚙️ Settings")
    api_key = st.text_input("Gemini API Key", type="password")
    model_name = st.text_input("Gemini Model Name", value="gemini-1.5-flash")
    
    if st.button("List My Available Models"):
        if not api_key:
            st.error("Enter API key first.")
        else:
            try:
                import google.generativeai as genai
                genai.configure(api_key=api_key)
                valid_models = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
                st.info(f"Available Models: {', '.join(valid_models)}")
            except Exception as e:
                st.error(f"Error: {e}")
                
    st.markdown("### Knowledge Base")
    uploaded_file = st.file_uploader("Upload Policy PDF", type="pdf")
    
    if st.button("Initialize / Update Knowledge Base"):
        if not api_key:
            st.error("Please enter your Gemini API Key.")
        else:
            with st.spinner("Processing document..."):
                pdf_path = "customer_support_knowledge_base.pdf"
                if uploaded_file:
                    with open(pdf_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                
                if os.path.exists(pdf_path):
                    chunks = load_and_chunk_pdf(pdf_path)
                    st.session_state.vector_store.add_documents(chunks)
                    retriever = st.session_state.vector_store.get_retriever()
                    
                    orchestrator = WorkflowOrchestrator(retriever, api_key, model_name)
                    st.session_state.graph = orchestrator.graph
                    st.session_state.db_initialized = True
                    st.success("Knowledge Base initialized! You can now ask questions.")
                else:
                    st.error("No PDF found. Please upload one or ensure the default PDF exists.")

# Main Chat Interface
if st.session_state.db_initialized and st.session_state.graph:
    
    # Display chat messages
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Check graph state to see if it's paused for HITL
    config = {"configurable": {"thread_id": st.session_state.thread_id}}
    graph_state = st.session_state.graph.get_state(config)
    
    is_paused = len(graph_state.next) > 0 and graph_state.next[0] == "human_intervention"

    if is_paused:
        st.warning("⚠️ Escalation Triggered! AI is unsure or query is complex.")
        st.info(f"**Context Retrieved:**\n" + "\n".join(graph_state.values.get('context', [])))
        
        with st.form("hitl_form"):
            st.markdown("### 🧑‍💻 Human Intervention Required")
            human_response = st.text_area("Provide the correct answer to the user:")
            submit_human = st.form_submit_button("Submit & Resume Workflow")
            
            if submit_human and human_response:
                # Update the state with human's response and resume
                st.session_state.graph.update_state(
                    config,
                    {"generation": human_response, "needs_escalation": False},
                    as_node="human_intervention"
                )
                # Resume graph execution (it should just complete since edge goes to END)
                st.session_state.graph.invoke(None, config)
                
                # Save to messages and rerun
                st.session_state.messages.append({"role": "assistant", "content": f"**(Agent Override)** {human_response}"})
                st.rerun()

    else:
        # Normal chat input
        prompt = st.chat_input("Ask a question about the policy...")
        
        if prompt:
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
                
            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    # Invoke graph
                    initial_state = {"question": prompt}
                    result = None
                    for event in st.session_state.graph.stream(initial_state, config):
                        for key, value in event.items():
                            pass # We can stream updates here if needed
                            
                    # Check if paused after running
                    new_state = st.session_state.graph.get_state(config)
                    if len(new_state.next) > 0 and new_state.next[0] == "human_intervention":
                        st.rerun() # Rerun to show the HITL UI
                    else:
                        final_response = new_state.values["generation"]
                        st.markdown(final_response)
                        st.session_state.messages.append({"role": "assistant", "content": final_response})

else:
    st.info("👈 Please initialize the knowledge base and provide API key from the sidebar.")
