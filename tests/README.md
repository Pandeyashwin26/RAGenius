# RAGenius Test Suite

Comprehensive test coverage for RAGenius AI research assistant.

## 📊 Test Results

- **Total Tests**: 45
- **Passing**: 32 (71%)
- **Coverage**: 59% (working towards 70%+)

## 🧪 Test Structure

```
tests/
├── __init__.py              # Tests package
├── conftest.py              # Shared pytest fixtures
├── test_document_processor.py   # Document processing tests (13 tests)
├── test_vector_store.py          # FAISS & embeddings tests (15 tests)
└── test_rag_engine.py            # RAG pipeline tests (17 tests)
```

## ✅ Running Tests

### Run all tests
```bash
pytest
```

### Run with verbose output
```bash
pytest -v
```

### Run with coverage report
```bash
pytest --cov=src --cov-report=html
```

### Run specific test file
```bash
pytest tests/test_rag_engine.py
```

### Run specific test
```bash
pytest tests/test_rag_engine.py::TestRAGEngine::test_answer_question
```

## 📈 Coverage Reports

After running tests with coverage:
- **Terminal**: See coverage summary in console
- **HTML**: Open `htmlcov/index.html` in browser
- **XML**: Check `coverage.xml` for CI/CD integration

## 🎯 Test Categories

### Unit Tests (45 tests)
All tests mock external dependencies (OpenAI API, file I/O) for fast, isolated testing.

### RAG Engine Tests (17 tests) ✅ 100% Passing
- Initialization with/without custom vector store
- Context retrieval with various top_k values
- Context formatting
- Answer generation with OpenAI
- Fallback model handling
- Batch question processing
- Error handling
- Prompt template usage

### Vector Store Tests (15 tests) ✅ 87% Passing  
- FAISS index creation and loading
- Embedding generation (single & batch)
- Similarity search
- Adding chunks to existing index
- Index persistence (save/load)
- Error handling

### Document Processor Tests (13 tests) ⚠️ 23% Passing
- Text chunking with various sizes
- PDF/DOCX extraction (needs real file fixtures)
- Input validation
- Metadata preservation

## 🔧 Fixtures (conftest.py)

### Available Fixtures:
- `temp_dir`: Temporary directory for test files
- `sample_text`: Sample text for testing
- `sample_chunks`: Pre-formatted document chunks
- `mock_openai_client`: Mocked OpenAI API client
- `mock_config`: Mocked configuration
- `sample_pdf_path`: Sample PDF file path
- `sample_docx_path`: Sample DOCX file path

## 📝 Test Coverage by Module

| Module | Coverage | Status |
|--------|----------|--------|
| `rag_engine.py` | 85% | ✅ Excellent |
| `config.py` | 82% | ✅ Good |
| `vector_store.py` | 74% | ✅ Good |
| `document_processor.py` | 55% | ⚠️ Needs work |
| `logger.py` | 0% | ❌ Not tested |
| `n8n_integration.py` | 0% | ❌ Not tested |

## 🚀 Next Steps

### Priority 1: Fix Failing Tests
The document processor tests need adjustments to match actual implementation:
- Chunk format returns dicts, not strings
- Error messages need exact matching
- Need proper file fixtures for PDF/DOCX

### Priority 2: Increase Coverage
- Add tests for logger.py
- Add tests for n8n_integration.py  
- Add edge case tests

### Priority 3: Integration Tests
- Test full end-to-end workflows
- Test with real files (marked as slow)
- Test actual API integration (separate from unit tests)

## 💡 Writing New Tests

### Example Test:
```python
def test_my_feature(mocker, mock_config, mock_openai_client):
    """Test description"""
    # Arrange
    mocker.patch('src.module.OpenAI', return_value=mock_openai_client)
    
    # Act
    result = my_function()
    
    # Assert
    assert result is not None
```

### Best Practices:
- Use descriptive test names
- Follow AAA pattern (Arrange, Act, Assert)
- Mock external dependencies
- Test both success and error cases
- Use fixtures for common setup

## 🔍 Debugging Tests

### Run specific failing test with full output:
```bash
pytest tests/test_document_processor.py::TestDocumentProcessor::test_chunk_text_basic -vv
```

### Run tests matching pattern:
```bash
pytest -k "vector_store"
```

### Stop on first failure:
```bash
pytest -x
```

## 📚 Dependencies

Testing requires:
- `pytest==9.0.0`
- `pytest-mock==3.15.1`
- `pytest-cov==7.0.0`
- `coverage==7.11.3`

All dependencies are in `requirements.txt`.

## 🎓 Learning Resources

- [Pytest Documentation](https://docs.pytest.org/)
- [Coverage.py Guide](https://coverage.readthedocs.io/)
- [Testing Best Practices](https://docs.python-guide.org/writing/tests/)

---

**Status**: Tests are functional with 71% passing rate. Core RAG functionality is well-tested. 
**Goal**: Achieve 85%+ coverage and 95%+ pass rate.
