"""
Example usage of RAGenius core components
"""
from src.config import Config
from src.document_processor import DocumentProcessor
from src.vector_store import VectorStore
from src.rag_engine import RAGEngine

# Ensure configuration is valid
Config.validate()

print("RAGenius Example Usage\n" + "="*50)

# Example 1: Process a single document
print("\n1. Processing a document...")
processor = DocumentProcessor()

# This would process an actual file:
# chunks = processor.process_document("path/to/document.pdf")
# For demo, we'll create sample chunks
sample_chunks = [
    {
        "chunk_id": 0,
        "text": "RAGenius is an AI assistant designed to answer questions from multiple documents.",
        "token_count": 15,
        "metadata": {"filename": "example.pdf"}
    },
    {
        "chunk_id": 1,
        "text": "The system uses OpenAI embeddings and FAISS for fast retrieval.",
        "token_count": 12,
        "metadata": {"filename": "example.pdf"}
    }
]

print(f"Created {len(sample_chunks)} sample chunks")

# Example 2: Create vector store
print("\n2. Creating vector store...")
vector_store = VectorStore()
vector_store.create_index(sample_chunks)
print(f"Index created with {len(sample_chunks)} chunks")

# Example 3: Search for similar chunks
print("\n3. Searching for similar content...")
query = "How does RAGenius work?"
results = vector_store.search(query, top_k=2)

for i, result in enumerate(results, 1):
    print(f"\nResult {i}:")
    print(f"  Chunk ID: {result['chunk_id']}")
    print(f"  Similarity: {result['similarity_score']:.3f}")
    print(f"  Text: {result['text'][:100]}...")

# Example 4: Generate an answer
print("\n4. Generating answer...")
engine = RAGEngine(vector_store)
response = engine.answer_question(query, return_chunks=True)

print(f"\nQuestion: {response['question']}")
print(f"Answer: {response['answer']}")
print(f"Chunks used: {response['num_chunks_retrieved']}")

# Example 5: Save and load index
print("\n5. Saving index...")
vector_store.save_index()
print("Index saved successfully")

print("\n6. Loading index...")
new_vector_store = VectorStore()
if new_vector_store.load_index():
    print("Index loaded successfully")
    stats = new_vector_store.get_stats()
    print(f"Stats: {stats}")

print("\n" + "="*50)
print("Example completed!")
