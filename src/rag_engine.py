"""
RAG Engine for RAGenius
Orchestrates retrieval and answer generation
"""
from typing import List, Dict, Optional
from openai import OpenAI
import requests
from src.config import Config
from src.vector_store import VectorStore


class RAGEngine:
    """Main RAG engine for question answering"""
    
    def __init__(self, vector_store: VectorStore = None):
        """
        Initialize RAG engine
        
        Args:
            vector_store: VectorStore instance (creates new if not provided)
        """
        self.use_free_model = Config.USE_FREE_MODEL
        
        if self.use_free_model and Config.FREE_MODEL_PROVIDER == "openrouter":
            # OpenRouter uses OpenAI-compatible API
            self.client = OpenAI(
                api_key=Config.OPENROUTER_API_KEY,
                base_url=Config.OPENROUTER_BASE_URL
            )
            self.gpt_model = Config.OPENROUTER_LLM_MODEL
            self.fallback_model = None
        elif self.use_free_model and Config.FREE_MODEL_PROVIDER == "ollama":
            self.client = None  # Ollama uses requests
            self.ollama_base_url = Config.OLLAMA_BASE_URL
            self.gpt_model = Config.OLLAMA_LLM_MODEL
            self.fallback_model = None
        else:
            self.client = OpenAI(api_key=Config.OPENAI_API_KEY)
            self.gpt_model = Config.GPT_MODEL
            self.fallback_model = Config.FALLBACK_MODEL
        
        self.vector_store = vector_store or VectorStore()
    
    def retrieve_context(self, question: str, top_k: int = None) -> List[Dict]:
        """
        Retrieve relevant chunks for a question
        
        Args:
            question: User question
            top_k: Number of chunks to retrieve
            
        Returns:
            List of relevant chunks with metadata
        """
        top_k = top_k or Config.TOP_K_RESULTS
        return self.vector_store.search(question, top_k)
    
    def format_context(self, chunks: List[Dict]) -> str:
        """
        Format retrieved chunks into context string
        
        Args:
            chunks: List of chunk dictionaries
            
        Returns:
            Formatted context string
        """
        context_parts = []
        for chunk in chunks:
            chunk_id = chunk.get("chunk_id", "N/A")
            text = chunk.get("text", "")
            filename = chunk.get("metadata", {}).get("filename", "Unknown")
            
            context_parts.append(
                f'chunk_id: {chunk_id} (from "{filename}") — "{text}"'
            )
        
        return "\n\n".join(context_parts)
    
    def generate_answer(self, question: str, context: str, use_fallback: bool = False) -> str:
        """
        Generate answer using GPT model
        
        Args:
            question: User question
            context: Formatted context from retrieved chunks
            use_fallback: Whether to use fallback model
            
        Returns:
            Generated answer
        """
        model = self.fallback_model if use_fallback else self.gpt_model
        
        # Format prompt
        prompt = Config.RAG_PROMPT_TEMPLATE.format(
            context=context,
            question=question
        )
        
        try:
            if self.use_free_model and Config.FREE_MODEL_PROVIDER == "ollama":
                # Use Ollama
                response = requests.post(
                    f"{self.ollama_base_url}/api/generate",
                    json={
                        "model": model,
                        "prompt": f"You are RAGenius, an advanced AI research assistant that answers questions based on provided documents.\n\n{prompt}",
                        "stream": False,
                        "options": {
                            "temperature": 0.3,
                            "num_predict": 500
                        }
                    }
                )
                response.raise_for_status()
                answer = response.json()["response"].strip()
                return answer
            else:
                # Use OpenAI or OpenRouter (both use same API)
                response = self.client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": "You are RAGenius, an advanced AI research assistant that answers questions based on provided documents."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.3,
                    max_tokens=500
                )
                
                answer = response.choices[0].message.content.strip()
                return answer
            
        except Exception as e:
            if not use_fallback and self.fallback_model:
                print(f"Error with {model}, trying fallback model...")
                return self.generate_answer(question, context, use_fallback=True)
            else:
                raise ValueError(f"Error generating answer: {str(e)}")
    
    def answer_question(self, question: str, top_k: int = None, return_chunks: bool = False) -> Dict:
        """
        Complete RAG pipeline: retrieve and generate answer
        
        Args:
            question: User question
            top_k: Number of chunks to retrieve
            return_chunks: Whether to include retrieved chunks in response
            
        Returns:
            Dictionary with answer and optional metadata
        """
        # Retrieve relevant chunks
        chunks = self.retrieve_context(question, top_k)
        
        if not chunks:
            return {
                "answer": "The documents do not contain the information.",
                "chunks": [] if return_chunks else None,
                "question": question
            }
        
        # Format context
        context = self.format_context(chunks)
        
        # Generate answer
        answer = self.generate_answer(question, context)
        
        # Prepare response
        response = {
            "answer": answer,
            "question": question,
            "num_chunks_retrieved": len(chunks)
        }
        
        if return_chunks:
            response["chunks"] = chunks
        
        return response
    
    def batch_answer_questions(self, questions: List[str], top_k: int = None) -> List[Dict]:
        """
        Answer multiple questions
        
        Args:
            questions: List of questions
            top_k: Number of chunks to retrieve per question
            
        Returns:
            List of answer dictionaries
        """
        results = []
        for question in questions:
            try:
                result = self.answer_question(question, top_k)
                results.append(result)
            except Exception as e:
                results.append({
                    "question": question,
                    "answer": f"Error: {str(e)}",
                    "error": True
                })
        return results


def quick_answer(question: str, vector_store: VectorStore = None) -> str:
    """
    Quick helper function to get an answer
    
    Args:
        question: User question
        vector_store: Optional VectorStore instance
        
    Returns:
        Answer string
    """
    engine = RAGEngine(vector_store)
    result = engine.answer_question(question)
    return result["answer"]
