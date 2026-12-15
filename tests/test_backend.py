from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from docx import Document
from fastapi.testclient import TestClient

from app import backend


class BackendFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        data_dir = Path(self.temporary_directory.name)
        self.patches = [
            patch.object(backend, "DATA_DIR", data_dir),
            patch.object(backend, "UPLOAD_DIR", data_dir / "uploads"),
            patch.object(backend, "DATABASE_PATH", data_dir / "qualiscan.sqlite3"),
        ]
        for item in self.patches:
            item.start()
        self.client = TestClient(backend.app)

    def tearDown(self) -> None:
        self.client.close()
        for item in reversed(self.patches):
            item.stop()
        self.temporary_directory.cleanup()

    @staticmethod
    def make_docx() -> bytes:
        document = Document()
        document.add_paragraph("Batch record: lot 42 was reviewed by operator A.")
        stream = io.BytesIO()
        document.save(stream)
        return stream.getvalue()

    def test_upload_analysis_and_chat_store_only_cited_batch_data(self) -> None:
        document_bytes = self.make_docx()
        ollama = AsyncMock(
            side_effect=[
                json.dumps(
                    {
                        "findings": [
                            {
                                "title": "Reviewer entry",
                                "classification": "observation",
                                "rationale": "A reviewer entry is present.",
                                "source_filename": "record.docx",
                                "location": "document",
                                "quote": "lot 42 was reviewed by operator A.",
                            },
                            {
                                "title": "Unverified statement",
                                "classification": "potential_gap",
                                "rationale": "The provided evidence does not support this quote.",
                                "source_filename": "record.docx",
                                "location": "document",
                                "quote": "There is no matching source text.",
                            },
                        ]
                    }
                ),
                "The entry is in record.docx, document. QA must verify it.",
            ]
        )
        with patch.object(backend, "ollama_chat", ollama):
            uploaded = self.client.post(
                "/api/batches",
                files=[("files", ("record.docx", document_bytes, "application/octet-stream"))],
            )
            self.assertEqual(uploaded.status_code, 200, uploaded.text)
            batch_id = uploaded.json()["id"]
            self.assertFalse(uploaded.json()["documents"][0]["exact_duplicate"])

            duplicate_upload = self.client.post(
                "/api/batches",
                files=[("files", ("copy.docx", document_bytes, "application/octet-stream"))],
            )
            self.assertEqual(duplicate_upload.status_code, 200, duplicate_upload.text)
            self.assertTrue(duplicate_upload.json()["documents"][0]["exact_duplicate"])

            analyzed = self.client.post(f"/api/batches/{batch_id}/analyze")
            self.assertEqual(analyzed.status_code, 200, analyzed.text)
            findings = analyzed.json()["findings"]
            self.assertEqual(len(findings), 2)
            self.assertTrue(findings[0]["evidence_verified"])
            self.assertFalse(findings[1]["evidence_verified"])

            details = self.client.get(f"/api/batches/{batch_id}")
            self.assertEqual(details.json()["status"], "analyzed")
            self.assertTrue(details.json()["findings"][0]["evidence_verified"])

            answer = self.client.post(
                f"/api/batches/{batch_id}/chat",
                json={"question": "Where is the reviewer entry?"},
            )
            self.assertEqual(answer.status_code, 200, answer.text)
            self.assertIn("record.docx", answer.json()["answer"])

    def test_upload_rejects_unaccepted_file_extensions(self) -> None:
        response = self.client.post(
            "/api/batches",
            files=[("files", ("notes.txt", b"not a supported record", "text/plain"))],
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Unsupported file type", response.json()["detail"])

    def test_upload_rejects_content_that_does_not_match_its_extension(self) -> None:
        response = self.client.post(
            "/api/batches",
            files=[("files", ("record.pdf", b"not a PDF", "application/pdf"))],
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("does not match", response.json()["detail"])

    def test_health_reports_ai_unavailable_without_exposing_storage_path(self) -> None:
        with patch.object(
            backend,
            "ollama_health",
            new=AsyncMock(return_value=("unavailable", "Ollama is not reachable.")),
        ):
            response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertEqual(response.json()["ai_status"], "unavailable")
        self.assertNotIn("data_directory", response.json())

    def test_scanned_pdf_uses_ocr_fallback(self) -> None:
        pdf_path = Path(self.temporary_directory.name) / "scanned.pdf"
        pdf = backend.pypdfium2.PdfDocument.new()
        pdf.new_page(width=612, height=792)
        pdf.save(str(pdf_path))
        pdf.close()
        with patch.object(backend.pytesseract, "image_to_string", return_value="OCR text"):
            pages = backend.extract_document(pdf_path)
        self.assertEqual(pages, [{"location": "page 1", "text": "OCR text"}])


if __name__ == "__main__":
    unittest.main()
