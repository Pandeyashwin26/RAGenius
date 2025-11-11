"""
CLI utility for RAGenius
Command-line interface for processing documents and answering questions
"""
import argparse
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.config import Config
from src.document_processor import DocumentProcessor
from src.vector_store import VectorStore
from src.rag_engine import RAGEngine


def process_documents_cli(file_paths, save_index=True):
    """Process documents from command line"""
    processor = DocumentProcessor()
    vector_store = VectorStore()
    
    print(f"Processing {len(file_paths)} document(s)...")
    
    all_chunks = []
    for file_path in file_paths:
        try:
            print(f"  - {file_path}")
            chunks = processor.process_document(file_path)
            all_chunks.extend(chunks)
        except Exception as e:
            print(f"    Error: {str(e)}")
    
    if all_chunks:
        print(f"\nCreating embeddings for {len(all_chunks)} chunks...")
        vector_store.add_chunks(all_chunks)
        
        if save_index:
            vector_store.save_index()
            print(f"Index saved to {Config.FAISS_INDEX_PATH}")
        
        print(f"\n✓ Successfully processed {len(all_chunks)} chunks from {len(file_paths)} document(s)")
    else:
        print("\n✗ No chunks generated")


def answer_question_cli(question, top_k=5):
    """Answer a question from command line"""
    vector_store = VectorStore()
    
    if not vector_store.load_index():
        print("Error: No index found. Please process documents first.")
        return
    
    engine = RAGEngine(vector_store)
    
    print(f"\nQuestion: {question}\n")
    print("Retrieving relevant information...")
    
    result = engine.answer_question(question, top_k=top_k, return_chunks=True)
    
    print(f"\nAnswer:\n{result['answer']}\n")
    print(f"(Based on {result['num_chunks_retrieved']} document chunks)")


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description="RAGenius - AI Research Assistant CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Process command
    process_parser = subparsers.add_parser('process', help='Process documents')
    process_parser.add_argument('files', nargs='+', help='Document files to process')
    process_parser.add_argument('--no-save', action='store_true', help='Do not save index')
    
    # Ask command
    ask_parser = subparsers.add_parser('ask', help='Ask a question')
    ask_parser.add_argument('question', help='Question to ask')
    ask_parser.add_argument('-k', '--top-k', type=int, default=5, help='Number of chunks to retrieve')
    
    # Stats command
    stats_parser = subparsers.add_parser('stats', help='Show index statistics')
    
    args = parser.parse_args()
    
    try:
        Config.validate()
    except ValueError as e:
        print(f"Configuration Error: {str(e)}")
        print("Please create a .env file with your OpenAI API key.")
        sys.exit(1)
    
    if args.command == 'process':
        process_documents_cli(args.files, save_index=not args.no_save)
    
    elif args.command == 'ask':
        answer_question_cli(args.question, args.top_k)
    
    elif args.command == 'stats':
        vector_store = VectorStore()
        if vector_store.load_index():
            stats = vector_store.get_stats()
            print("\nIndex Statistics:")
            print(f"  Total chunks: {stats['total_chunks']}")
            print(f"  Unique documents: {stats['unique_documents']}")
            print(f"  Embedding model: {stats['embedding_model']}")
            print(f"  Dimension: {stats['dimension']}")
        else:
            print("No index found")
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
