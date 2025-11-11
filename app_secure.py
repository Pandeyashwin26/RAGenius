"""
Secure RAGenius Streamlit App with Authentication
"""
import streamlit as st
import streamlit_authenticator as stauth
from pathlib import Path
import yaml
from yaml.loader import SafeLoader
import os
from datetime import datetime

# Import RAGenius modules
from src.document_processor import DocumentProcessor
from src.vector_store import VectorStore
from src.rag_engine import RAGEngine
from src.logger import QuestionLogger
from src.config import Config
from src.auth import (
    SecurityManager, RateLimiter, UserCredentials, QueryInput,
    get_user_index_path, get_user_uploads_directory
)

# Page config
st.set_page_config(
    page_title="RAGenius - Secure AI Research Assistant",
    page_icon="🔒",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize security manager
if 'security_manager' not in st.session_state:
    st.session_state.security_manager = SecurityManager()

# Initialize users config
users_config_path = Path('credentials/users_config.yaml')
users_config_path.parent.mkdir(exist_ok=True)

# Create default users config if it doesn't exist
if not users_config_path.exists():
    default_config = {
        'credentials': {
            'usernames': {
                'demo': {
                    'name': 'Demo User',
                    'password': st.session_state.security_manager.hash_password('Demo123!'),
                    'email': 'demo@ragenius.ai'
                }
            }
        },
        'cookie': {
            'expiry_days': 30,
            'key': os.getenv('COOKIE_KEY', 'ragenius_auth_cookie'),
            'name': 'ragenius_auth'
        },
        'preauthorized': {
            'emails': []
        }
    }
    
    with open(users_config_path, 'w') as file:
        yaml.dump(default_config, file, default_flow_style=False)

# Load config
with open(users_config_path) as file:
    config = yaml.load(file, Loader=SafeLoader)

# Create authenticator
authenticator = stauth.Authenticate(
    config['credentials'],
    config['cookie']['name'],
    config['cookie']['key'],
    config['cookie']['expiry_days']
)


def register_new_user():
    """Handle new user registration"""
    st.subheader("📝 Create New Account")
    
    with st.form("registration_form"):
        new_name = st.text_input("Full Name")
        new_username = st.text_input("Username")
        new_email = st.text_input("Email")
        new_password = st.text_input("Password", type="password")
        new_password_confirm = st.text_input("Confirm Password", type="password")
        
        submit = st.form_submit_button("Register")
        
        if submit:
            try:
                # Validate inputs
                if new_password != new_password_confirm:
                    st.error("Passwords do not match!")
                    return
                
                credentials = UserCredentials(
                    username=new_username,
                    password=new_password,
                    email=new_email,
                    name=new_name
                )
                
                # Check if username exists
                if new_username in config['credentials']['usernames']:
                    st.error("Username already exists!")
                    return
                
                # Hash password and save
                hashed_pw = st.session_state.security_manager.hash_password(new_password)
                config['credentials']['usernames'][new_username] = {
                    'name': new_name,
                    'password': hashed_pw,
                    'email': new_email
                }
                
                # Save to file
                with open(users_config_path, 'w') as file:
                    yaml.dump(config, file, default_flow_style=False)
                
                st.success(f"✅ Account created successfully! Please login with username: {new_username}")
                
            except ValueError as e:
                st.error(f"❌ Validation Error: {str(e)}")


def main_app(name: str, username: str):
    """Main application (after authentication)"""
    
    # Title and header
    st.title("🔒 RAGenius - Secure AI Research Assistant")
    st.markdown(f"**Welcome, {name}!** 👋")
    
    # Rate limit check
    try:
        RateLimiter.check_rate_limit(username)
    except:
        st.error(RateLimiter.get_rate_limit_message())
        return
    
    # Initialize user-specific components
    if 'user_initialized' not in st.session_state or st.session_state.get('current_user') != username:
        st.session_state.current_user = username
        st.session_state.user_index_path = get_user_index_path(username)
        st.session_state.user_uploads_dir = get_user_uploads_directory(username)
        st.session_state.vector_store = VectorStore(index_path=st.session_state.user_index_path)
        st.session_state.rag_engine = RAGEngine(vector_store=st.session_state.vector_store)
        st.session_state.doc_processor = DocumentProcessor()
        st.session_state.logger = QuestionLogger()
        st.session_state.chat_history = []
        st.session_state.user_initialized = True
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Controls")
        
        # User info
        st.info(f"👤 User: **{username}**\n\n📊 Your private workspace")
        
        # Document upload
        st.subheader("📄 Upload Documents")
        uploaded_files = st.file_uploader(
            "Upload PDF or DOCX files",
            type=["pdf", "docx"],
            accept_multiple_files=True,
            help="Upload documents to analyze (max 10MB each)"
        )
        
        if uploaded_files:
            if st.button("Process Documents", type="primary"):
                process_documents(uploaded_files, username)
        
        st.divider()
        
        # Index management
        st.subheader("💾 Index Management")
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("💾 Save Index"):
                st.session_state.vector_store.save_index()
                st.success("Index saved!")
        
        with col2:
            if st.button("📥 Load Index"):
                st.session_state.vector_store.load_index()
                st.success("Index loaded!")
        
        # Stats
        if st.session_state.vector_store.index:
            st.metric("Documents Indexed", st.session_state.vector_store.index.ntotal)
        
        st.divider()
        
        # Settings
        with st.expander("🔧 Settings"):
            top_k = st.slider("Results to retrieve", 1, 10, Config.TOP_K_RESULTS)
            st.session_state.top_k = top_k
    
    # Main content area
    tab1, tab2, tab3 = st.tabs(["💬 Ask Questions", "📚 History", "ℹ️ Info"])
    
    with tab1:
        st.subheader("Ask a Question")
        
        # Question input with sanitization
        question = st.text_area(
            "Your question:",
            placeholder="What would you like to know about your documents?",
            height=100,
            max_chars=1000
        )
        
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            ask_button = st.button("🔍 Get Answer", type="primary", use_container_width=True)
        
        if ask_button and question:
            try:
                # Validate and sanitize input
                validated_query = QueryInput(question=question)
                
                # Rate limit check
                RateLimiter.check_rate_limit(username)
                
                with st.spinner("🤔 Analyzing documents and generating answer..."):
                    # Get answer
                    result = st.session_state.rag_engine.answer_question(
                        validated_query.question,
                        top_k=st.session_state.get('top_k', Config.TOP_K_RESULTS),
                        return_chunks=True
                    )
                    
                    # Display answer
                    st.success("✅ Answer Generated")
                    st.markdown("### 💡 Answer:")
                    st.markdown(result['answer'])
                    
                    # Show sources
                    if result.get('chunks'):
                        with st.expander(f"📑 View {len(result['chunks'])} Source Chunks"):
                            for i, chunk in enumerate(result['chunks'], 1):
                                st.markdown(f"**Chunk {i}** (from {chunk['metadata'].get('filename', 'Unknown')})")
                                st.text(chunk['text'])
                                st.divider()
                    
                    # Save to history
                    st.session_state.chat_history.append({
                        'timestamp': datetime.now(),
                        'question': validated_query.question,
                        'answer': result['answer'],
                        'chunks': len(result.get('chunks', []))
                    })
                    
                    # Log question
                    if Config.ENABLE_LOGGING:
                        st.session_state.logger.log_question(
                            validated_query.question,
                            result['answer'],
                            result.get('chunks', []),
                            username
                        )
                
            except ValueError as e:
                st.error(f"❌ Invalid input: {str(e)}")
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
                RateLimiter.check_rate_limit(username)  # Check if rate limited
    
    with tab2:
        st.subheader("📚 Question History")
        
        if st.session_state.chat_history:
            for i, entry in enumerate(reversed(st.session_state.chat_history), 1):
                with st.expander(f"Q{len(st.session_state.chat_history) - i + 1}: {entry['question'][:60]}..."):
                    st.markdown(f"**⏰ Time:** {entry['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}")
                    st.markdown(f"**❓ Question:** {entry['question']}")
                    st.markdown(f"**💡 Answer:** {entry['answer']}")
                    st.caption(f"📊 Retrieved {entry['chunks']} source chunks")
        else:
            st.info("No questions asked yet. Start by uploading documents and asking questions!")
    
    with tab3:
        st.subheader("ℹ️ About RAGenius Secure")
        
        st.markdown("""
        ### 🔒 Security Features
        - ✅ User authentication with bcrypt password hashing
        - ✅ JWT token-based session management
        - ✅ Rate limiting (30 requests/minute per user)
        - ✅ Input sanitization and validation
        - ✅ User-specific document storage
        - ✅ Secure file upload validation
        - ✅ Private FAISS indices per user
        
        ### 📊 Your Workspace
        - Your documents are stored separately from other users
        - Your FAISS index is private and isolated
        - Rate limits prevent API abuse
        - All inputs are sanitized for security
        
        ### 🚀 How to Use
        1. Upload your PDF or DOCX documents
        2. Click "Process Documents" to index them
        3. Ask questions in the "Ask Questions" tab
        4. View your history in the "History" tab
        5. Save your index for future sessions
        """)
        
        # Show current user stats
        st.subheader("📈 Your Stats")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Questions Asked", len(st.session_state.chat_history))
        with col2:
            indexed = st.session_state.vector_store.index.ntotal if st.session_state.vector_store.index else 0
            st.metric("Documents Indexed", indexed)
        with col3:
            st.metric("Session Duration", "Active")


def process_documents(uploaded_files, username: str):
    """Process uploaded documents with security checks"""
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    all_chunks = []
    
    for idx, uploaded_file in enumerate(uploaded_files):
        try:
            # Security validation
            is_valid, error_msg = st.session_state.security_manager.validate_file_upload(
                uploaded_file.name,
                uploaded_file.size
            )
            
            if not is_valid:
                st.error(f"❌ {uploaded_file.name}: {error_msg}")
                continue
            
            # Sanitize filename
            safe_filename = st.session_state.security_manager.sanitize_filename(uploaded_file.name)
            
            status_text.text(f"Processing {safe_filename}...")
            
            # Save file to user's directory
            user_upload_path = st.session_state.user_uploads_dir / safe_filename
            with open(user_upload_path, 'wb') as f:
                f.write(uploaded_file.getbuffer())
            
            # Process document
            chunks = st.session_state.doc_processor.process_document(str(user_upload_path))
            all_chunks.extend(chunks)
            
            progress_bar.progress((idx + 1) / len(uploaded_files))
            
        except Exception as e:
            st.error(f"❌ Error processing {uploaded_file.name}: {str(e)}")
    
    if all_chunks:
        status_text.text("Creating embeddings and building index...")
        try:
            if st.session_state.vector_store.index is None:
                st.session_state.vector_store.create_index(all_chunks)
            else:
                st.session_state.vector_store.add_chunks(all_chunks)
            
            st.success(f"✅ Processed {len(uploaded_files)} documents ({len(all_chunks)} chunks)")
        except Exception as e:
            st.error(f"❌ Error creating index: {str(e)}")
    
    progress_bar.empty()
    status_text.empty()


# Main app logic
def run():
    """Run the secure Streamlit app"""
    
    # Login
    name, authentication_status, username = authenticator.login('Login', 'main')
    
    if authentication_status:
        # User is authenticated
        authenticator.logout('Logout', 'sidebar')
        main_app(name, username)
        
    elif authentication_status == False:
        st.error('Username/password is incorrect')
        
        # Show registration option
        with st.expander("🆕 New User? Register Here"):
            register_new_user()
        
    elif authentication_status == None:
        st.warning('Please enter your username and password')
        
        # Demo credentials hint
        st.info("""
        **Demo Account:**
        - Username: `demo`
        - Password: `Demo123!`
        
        Or register a new account below! 👇
        """)
        
        # Show registration option
        with st.expander("🆕 Register New Account"):
            register_new_user()


if __name__ == "__main__":
    run()
