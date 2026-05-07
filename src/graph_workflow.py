import os
from typing import TypedDict, List
from langgraph.graph import StateGraph, END
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.checkpoint.memory import MemorySaver

class GraphState(TypedDict):
    """
    Represents the state of our graph.
    """
    question: str
    context: List[str]
    generation: str
    needs_escalation: bool

class WorkflowOrchestrator:
    def __init__(self, retriever, api_key: str, model_name: str = "gemini-1.5-flash"):
        self.retriever = retriever
        # Initialize Gemini LLM
        self.llm = ChatGoogleGenerativeAI(
            model=model_name, 
            google_api_key=api_key,
            temperature=0
        )
        
        # Build the graph
        self.graph = self._build_graph()

    def retrieve_node(self, state: GraphState):
        """Node for retrieving context from VectorDB."""
        print("---RETRIEVE NODE---")
        question = state["question"]
        docs = self.retriever.invoke(question)
        context = [doc.page_content for doc in docs]
        return {"context": context, "question": question}

    def generate_node(self, state: GraphState):
        """Node for generating answer using LLM."""
        print("---GENERATE NODE---")
        question = state["question"]
        context = state["context"]
        
        context_str = "\n\n".join(context)
        
        # System Prompt to enforce strict RAG and ESCALATE logic
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a helpful customer support assistant for Acme Corp. 
            Answer the user's question based ONLY on the following context.
            If the context does not contain the answer, or if the user is highly upset, asking for exceptions, or using complex legal language, you MUST reply with exactly the word: ESCALATE.
            Do not try to make up an answer.
            
            Context:
            {context}
            """),
            ("human", "{question}")
        ])
        
        chain = prompt | self.llm
        response = chain.invoke({"context": context_str, "question": question})
        generation = response.content.strip()
        
        needs_escalation = "ESCALATE" in generation.upper()
        
        return {"generation": generation, "needs_escalation": needs_escalation}

    def human_intervention_node(self, state: GraphState):
        """
        Dummy node where graph execution will pause (interrupt_before).
        When resumed, whatever the human provided will be in the 'generation' state.
        """
        print("---HITL NODE---")
        # In a real app, resuming the graph updates the state. 
        # So we just return the existing generation or updated generation.
        return state

    def router(self, state: GraphState):
        """Conditional routing logic."""
        if state["needs_escalation"]:
            print("---ROUTER: ESCALATE TO HUMAN---")
            return "hitl"
        else:
            print("---ROUTER: GENERATION SUCCESSFUL---")
            return "end"

    def _build_graph(self):
        workflow = StateGraph(GraphState)

        workflow.add_node("retrieve", self.retrieve_node)
        workflow.add_node("generate", self.generate_node)
        workflow.add_node("human_intervention", self.human_intervention_node)

        workflow.set_entry_point("retrieve")
        workflow.add_edge("retrieve", "generate")
        
        workflow.add_conditional_edges(
            "generate",
            self.router,
            {
                "hitl": "human_intervention",
                "end": END
            }
        )
        workflow.add_edge("human_intervention", END)

        # We need a checkpointer to enable interruptions
        memory = MemorySaver()
        return workflow.compile(checkpointer=memory, interrupt_before=["human_intervention"])
