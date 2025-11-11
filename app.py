"""
Streamlit web interface for RAGenius
"""
import streamlit as st
from pathlib import Path
import sys
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.config import Config
from src.document_processor import DocumentProcessor
from src.vector_store import VectorStore
from src.rag_engine import RAGEngine
from src.logger import QuestionLogger


# Page configuration
st.set_page_config(
    page_title="RAGenius - AI Research Assistant",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        text-align: center;
        color: #666;
        margin-bottom: 2rem;
    }
    .chunk-box {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .answer-box {
        background-color: #e3f2fd;
        padding: 1.5rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1E88E5;
    }
    </style>
    """, unsafe_allow_html=True)


# Initialize session state
if 'vector_store' not in st.session_state:
    st.session_state.vector_store = VectorStore()
    st.session_state.rag_engine = RAGEngine(st.session_state.vector_store)
    st.session_state.logger = QuestionLogger() if Config.ENABLE_LOGGING else None
    st.session_state.question_history = []


def main():
    """Main application"""
    
    # Header
    st.markdown('<p class="main-header">🧠 RAGenius</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">AI Research Assistant powered by RAG</p>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.header("📚 Document Management")
        
        # Display stats
        stats = st.session_state.vector_store.get_stats()
        st.metric("Total Chunks", stats["total_chunks"])
        st.metric("Documents Indexed", stats["unique_documents"])
        
        st.divider()
        
        # File upload
        st.subheader("Upload Documents")
        uploaded_files = st.file_uploader(
            "Upload PDF or DOCX files",
            type=["pdf", "docx"],
            accept_multiple_files=True,
            help="Upload one or more documents to add to the knowledge base"
        )
        
        if uploaded_files:
            if st.button("Process Documents", type="primary"):
                process_documents(uploaded_files)
        
        st.divider()
        
        # Index management
        st.subheader("Index Management")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("💾 Save Index"):
                save_index()
        
        with col2:
            if st.button("📂 Load Index"):
                load_index()
        
        if st.button("🗑️ Clear Index", type="secondary"):
            if st.session_state.vector_store.get_stats()["total_chunks"] > 0:
                st.session_state.vector_store.clear_index()
                st.success("Index cleared!")
                st.rerun()
        
        st.divider()
        
        # Settings
        st.subheader("⚙️ Settings")
        top_k = st.slider("Chunks to Retrieve", min_value=1, max_value=10, value=5)
        show_chunks = st.checkbox("Show Retrieved Chunks", value=False)
    
    # Main area
    if stats["total_chunks"] == 0:
        st.info("👈 Start by uploading some documents in the sidebar!")
        st.markdown("""
        ### How to use RAGenius:
        
        1. **Upload Documents**: Use the sidebar to upload PDF or DOCX files
        2. **Process Documents**: Click "Process Documents" to add them to the knowledge base
        3. **Ask Questions**: Type your question below and get AI-powered answers
        4. **Save/Load**: Save your index for later use or load a previous one
        
        RAGenius uses advanced Retrieval-Augmented Generation (RAG) to provide accurate answers based on your documents.
        """)
    else:
        # Question input
        st.subheader("💬 Ask a Question")
        
        question = st.text_input(
            "Enter your question:",
            placeholder="e.g., How does RAGenius process documents?",
            help="Ask any question about the uploaded documents"
        )
        
        col1, col2, col3 = st.columns([1, 1, 4])
        with col1:
            ask_button = st.button("🔍 Get Answer", type="primary")
        with col2:
            clear_history = st.button("Clear History")
        
        if clear_history:
            st.session_state.question_history = []
            st.rerun()
        
        # Process question
        if ask_button and question:
            with st.spinner("🤔 Thinking..."):
                answer_question(question, top_k, show_chunks)
        
        # Display history
        if st.session_state.question_history:
            st.divider()
            st.subheader("📋 Question History")
            
            for idx, item in enumerate(reversed(st.session_state.question_history)):
                with st.expander(f"Q: {item['question'][:100]}...", expanded=(idx == 0)):
                    st.markdown(f"**Question:** {item['question']}")
                    st.markdown(f'<div class="answer-box"><strong>Answer:</strong><br>{item["answer"]}</div>', 
                              unsafe_allow_html=True)
                    st.caption(f"Asked at: {item['timestamp']}")
                    
                    if 'chunks' in item and item['chunks']:
                        with st.expander("View Retrieved Chunks"):
                            for chunk in item['chunks']:
                                st.markdown(f"""
                                <div class="chunk-box">
                                <strong>Chunk {chunk['chunk_id']}</strong> 
                                (Score: {chunk.get('similarity_score', 0):.3f})
                                <br><em>From: {chunk.get('metadata', {}).get('filename', 'Unknown')}</em>
                                <br><br>{chunk['text'][:300]}...
                                </div>
                                """, unsafe_allow_html=True)


def process_documents(uploaded_files):
    """Process uploaded documents"""
    processor = DocumentProcessor()
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    all_chunks = []
    
    for idx, file in enumerate(uploaded_files):
        status_text.text(f"Processing {file.name}...")
        
        try:
            # Save file
            file_path = Config.UPLOADS_DIR / file.name
            with open(file_path, "wb") as f:
                f.write(file.getbuffer())
            
            # Process document
            chunks = processor.process_document(str(file_path))
            all_chunks.extend(chunks)
            
        except Exception as e:
            st.error(f"Error processing {file.name}: {str(e)}")
        
        progress_bar.progress((idx + 1) / len(uploaded_files))
    
    if all_chunks:
        status_text.text("Creating embeddings and updating index...")
        st.session_state.vector_store.add_chunks(all_chunks)
        
        progress_bar.empty()
        status_text.empty()
        st.success(f"✅ Successfully processed {len(uploaded_files)} document(s) with {len(all_chunks)} chunks!")
        st.rerun()


def answer_question(question: str, top_k: int, show_chunks: bool):
    """Answer a question using RAG"""
    try:
        result = st.session_state.rag_engine.answer_question(
            question,
            top_k=top_k,
            return_chunks=show_chunks
        )
        
        # Display answer
        st.markdown(f'<div class="answer-box">{result["answer"]}</div>', unsafe_allow_html=True)
        
        # Show chunks if requested
        if show_chunks and 'chunks' in result:
            st.subheader("📄 Retrieved Chunks")
            for chunk in result['chunks']:
                st.markdown(f"""
                <div class="chunk-box">
                <strong>Chunk {chunk['chunk_id']}</strong> 
                (Similarity: {chunk.get('similarity_score', 0):.3f})
                <br><em>From: {chunk.get('metadata', {}).get('filename', 'Unknown')}</em>
                <br><br>{chunk['text']}
                </div>
                """, unsafe_allow_html=True)
        
        # Add to history
        history_item = {
            'question': question,
            'answer': result['answer'],
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'chunks': result.get('chunks', []) if show_chunks else []
        }
        st.session_state.question_history.append(history_item)
        
        # Log to Google Sheets if enabled
        if st.session_state.logger:
            st.session_state.logger.log_question(question, result['answer'])
        
    except Exception as e:
        st.error(f"Error: {str(e)}")


def save_index():
    """Save the current index"""
    try:
        st.session_state.vector_store.save_index()
        st.success("✅ Index saved successfully!")
    except Exception as e:
        st.error(f"Error saving index: {str(e)}")


def load_index():
    """Load a saved index"""
    try:
        success = st.session_state.vector_store.load_index()
        if success:
            st.success("✅ Index loaded successfully!")
            st.rerun()
        else:
            st.warning("No saved index found")
    except Exception as e:
        st.error(f"Error loading index: {str(e)}")


if __name__ == "__main__":
    # Validate configuration
    try:
        Config.validate()
        main()
    except ValueError as e:
        st.error(f"Configuration Error: {str(e)}")
        st.info("Please create a .env file with your OpenAI API key. See .env.example for reference.")
