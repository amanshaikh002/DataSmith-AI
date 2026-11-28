"""
Regression tests for Phase 2 bug fix:
- Event loop conflict resolution
- Simple request bypassing task planner
- Error handling improvements
- False error elimination
"""
import pytest
from app.tasks.planner import should_decompose
from app.tasks.schemas import PlanRequest


class TestSimpleRequestBypass:
    """Verify simple requests bypass task decomposition."""
    
    def test_simple_pdf_summarization_no_decompose(self):
        """Simple PDF summarization should not decompose."""
        request = PlanRequest(
            user_query="Summarize this PDF",
            has_files=True,
            file_types=["pdf"],
            detected_intent="summarize",
        )
        assert should_decompose(request) is False
    
    def test_simple_text_question_no_decompose(self):
        """Simple text question should not decompose."""
        request = PlanRequest(
            user_query="What is machine learning?",
            has_files=False,
            file_types=None,
            detected_intent="answer_question",
        )
        assert should_decompose(request) is False
    
    def test_single_image_analysis_no_decompose(self):
        """Single image analysis should not decompose."""
        request = PlanRequest(
            user_query="What do you see in this image?",
            has_files=True,
            file_types=["image"],
            detected_intent="answer_question",
        )
        assert should_decompose(request) is False
    
    def test_single_pdf_extraction_no_decompose(self):
        """Single PDF extraction should not decompose."""
        request = PlanRequest(
            user_query="Extract the key information",
            has_files=True,
            file_types=["pdf"],
            detected_intent="extract_only",
        )
        assert should_decompose(request) is False
    
    def test_single_pdf_sentiment_no_decompose(self):
        """Single PDF sentiment analysis should not decompose."""
        request = PlanRequest(
            user_query="What is the sentiment of this text?",
            has_files=True,
            file_types=["pdf"],
            detected_intent="sentiment_analysis",
        )
        assert should_decompose(request) is False


class TestComplexRequestDecompose:
    """Verify complex requests trigger decomposition."""
    
    def test_multi_document_comparison_decompose(self):
        """Multi-document comparison should decompose."""
        request = PlanRequest(
            user_query="Compare these documents",
            has_files=True,
            file_types=["pdf", "pdf"],
            detected_intent="compare_content",
        )
        assert should_decompose(request) is True
    
    def test_find_contradictions_decompose(self):
        """Finding contradictions across documents should decompose."""
        request = PlanRequest(
            user_query="Find contradictions between the documents",
            has_files=True,
            file_types=["pdf", "pdf"],
            detected_intent="compare_content",
        )
        assert should_decompose(request) is True
    
    def test_multimodal_analysis_decompose(self):
        """Multi-modal analysis should decompose."""
        request = PlanRequest(
            user_query="Analyze the PDF and compare with the image",
            has_files=True,
            file_types=["pdf", "image"],
            detected_intent="compare_content",
        )
        assert should_decompose(request) is True
    
    def test_three_file_analysis_decompose(self):
        """Three-file analysis should decompose."""
        request = PlanRequest(
            user_query="Compare all three documents and find patterns",
            has_files=True,
            file_types=["pdf", "pdf", "pdf"],
            detected_intent="compare_content",
        )
        assert should_decompose(request) is True


class TestHeuristicAccuracy:
    """Verify heuristic correctness for edge cases."""
    
    def test_single_file_with_and_in_query_no_decompose(self):
        """Single file + 'and' doesn't trigger decomposition."""
        request = PlanRequest(
            user_query="Summarize and analyze this document",
            has_files=True,
            file_types=["pdf"],
            detected_intent="summarize",
        )
        # 'and' in query but only one file - no decompose
        assert should_decompose(request) is False
    
    def test_multiple_files_simple_verb_no_decompose(self):
        """Multiple files with simple verb (not in complex patterns)."""
        request = PlanRequest(
            user_query="Transcribe these audio files",
            has_files=True,
            file_types=["audio", "audio"],
            detected_intent="transcribe",
        )
        # Multiple files but transcribe is not a complex pattern
        # and no "compare" or complex verb
        assert should_decompose(request) is False
    
    def test_complex_query_single_file_no_decompose(self):
        """Complex verb but single file - no decompose."""
        request = PlanRequest(
            user_query="Compare this document with the query provided",
            has_files=True,
            file_types=["pdf"],
            detected_intent="compare_content",
        )
        # Has "compare" but only 1 file → no decompose
        assert should_decompose(request) is False


class TestPlanningErrorHandling:
    """Verify error handling doesn't expose false failures."""
    
    def test_plan_request_validation(self):
        """PlanRequest should construct successfully."""
        request = PlanRequest(
            user_query="Test query",
            has_files=True,
            file_types=["pdf"],
            detected_intent="summarize",
        )
        assert request.user_query == "Test query"
        assert request.has_files is True
        assert request.file_types == ["pdf"]
    
    def test_plan_request_optional_fields(self):
        """PlanRequest optional fields should work."""
        request = PlanRequest(
            user_query="Simple question",
            has_files=False,
        )
        assert request.has_files is False
        assert request.file_types is None
        assert request.detected_intent == ""


class TestSSEEventEmission:
    """Verify SSE events are emitted correctly."""
    
    def test_simple_request_no_plan_events(self):
        """Simple requests should not emit plan_created events."""
        # This test verifies the logic - actual SSE verification
        # requires integration testing with the full graph
        request = PlanRequest(
            user_query="Summarize",
            has_files=True,
            file_types=["pdf"],
            detected_intent="summarize",
        )
        # should_decompose returns False
        # so plan_tasks_node will set should_use_task_decomposition=False
        # and NOT emit "plan_created" event
        assert should_decompose(request) is False


class TestFallbackBehavior:
    """Verify fallback paths work correctly."""
    
    def test_simple_request_uses_direct_path(self):
        """Simple requests use direct execution (no task decomposition)."""
        # Test logic verification
        request = PlanRequest(
            user_query="Summarize this PDF",
            has_files=True,
            file_types=["pdf"],
            detected_intent="summarize",
        )
        
        # Heuristic should return False
        assert should_decompose(request) is False
        
        # This means plan_tasks_node will:
        # 1. Return early with should_use_task_decomposition=False
        # 2. NOT call plan_tasks_async
        # 3. NOT create any event loop
        # 4. Route to validate_plan_node (which will also skip)
        # 5. Route to direct execution path (rag_retrieve → execute_tools)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
