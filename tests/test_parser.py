from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from parse_articles import parse_article_text, process_directory


class ParseArticleTextTests(unittest.TestCase):
    def test_extracts_title_authors_and_abstract(self) -> None:
        text = """
        A Practical Parser for Scientific Articles
        John Doe, Jane Smith
        Abstract
        This paper presents a parser for scientific articles.
        Introduction
        The rest of the paper starts here.
        """

        parsed = parse_article_text(text, "paper.pdf")

        self.assertEqual(parsed.source_filename, "paper.pdf")
        self.assertEqual(parsed.title, "A Practical Parser for Scientific Articles")
        self.assertEqual(parsed.authors, "John Doe, Jane Smith")
        self.assertEqual(
            parsed.abstract,
            "This paper presents a parser for scientific articles.",
        )

    def test_extracts_inline_abstract_heading(self) -> None:
        text = """
        Multi Line Title for a Scientific Parser
        Alice Martin and Bob Leroy
        Abstract: This study evaluates a parser on several inputs.
        1 Introduction
        More content.
        """

        parsed = parse_article_text(text, "study.pdf")

        self.assertEqual(parsed.title, "Multi Line Title for a Scientific Parser")
        self.assertEqual(parsed.authors, "Alice Martin and Bob Leroy")
        self.assertEqual(
            parsed.abstract,
            "This study evaluates a parser on several inputs.",
        )

    def test_supports_multiline_titles(self) -> None:
        text = """
        A Robust Parser for
        Scientific Article Metadata
        John Doe
        Abstract
        Metadata extraction remains a practical problem.
        """

        parsed = parse_article_text(text, "metadata.pdf")

        self.assertEqual(
            parsed.title,
            "A Robust Parser for Scientific Article Metadata",
        )
        self.assertEqual(parsed.authors, "John Doe")
        self.assertEqual(
            parsed.abstract,
            "Metadata extraction remains a practical problem.",
        )

    def test_extracts_abstract_after_dash_heading(self) -> None:
        text = """
        Summary Evaluation
        with and without References
        Juan-Manuel Torres-Moreno, Horacio Saggion
        Abstract—We study a new content-based method.
        Index Terms—Text summarization evaluation.
        """

        parsed = parse_article_text(text, "Torres.pdf")

        self.assertEqual(
            parsed.title,
            "Summary Evaluation with and without References",
        )
        self.assertEqual(parsed.authors, "Juan-Manuel Torres-Moreno, Horacio Saggion")
        self.assertEqual(parsed.abstract, "We study a new content-based method.")

    def test_extracts_fallback_abstract_before_introduction(self) -> None:
        text = """
        Periods, Capitalized Words, etc.
        Andrei Mikheev
        University of Edinburgh
        In this article we present an approach for tackling three important aspects of text normalization.
        1. Introduction
        Disambiguation starts here.
        """

        parsed = parse_article_text(text, "mikheev.pdf")

        self.assertEqual(parsed.authors, "Andrei Mikheev")
        self.assertEqual(
            parsed.abstract,
            "In this article we present an approach for tackling three important aspects of text normalization.",
        )

    def test_ignores_letter_header_and_collects_multiline_authors(self) -> None:
        text = """
        LETTER
        Communicated by Scott Fahlman
        Efficient Adaptive Learning for Classification Tasks with
        Binary Units
        J. Manuel Torres Moreno
        Mirta B. Gordon
        Departement de Recherche Fondamentale
        This article presents a new incremental learning algorithm for classification tasks.
        1 Introduction
        Feedforward neural networks have been successfully applied.
        """

        parsed = parse_article_text(text, "torres-moreno.pdf")

        self.assertEqual(
            parsed.title,
            "Efficient Adaptive Learning for Classification Tasks with Binary Units",
        )
        self.assertEqual(parsed.authors, "J. Manuel Torres Moreno, Mirta B. Gordon")
        self.assertEqual(
            parsed.abstract,
            "This article presents a new incremental learning algorithm for classification tasks.",
        )

    def test_missing_sections_keep_empty_lines(self) -> None:
        text = """
        Minimal Example
        """

        parsed = parse_article_text(text, "minimal.pdf")

        self.assertEqual(parsed.title, "Minimal Example")
        self.assertEqual(parsed.authors, "")
        self.assertEqual(parsed.abstract, "")

    def test_process_directory_reads_pdf_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            input_dir = Path(tmpdir)
            source = input_dir / "paper.pdf"
            source.write_bytes(b"%PDF test placeholder")

            def fake_converter(pdf_path: Path) -> str:
                self.assertEqual(pdf_path, source)
                return "\n".join(
                    [
                        "A Practical Parser for Scientific Articles",
                        "John Doe, Jane Smith",
                        "Abstract",
                        "This paper presents a parser for scientific articles.",
                    ]
                )

            processed_count, output_dir, failures = process_directory(
                input_dir,
                "parsed_output",
                converter=fake_converter,
            )

            self.assertEqual(processed_count, 1)
            self.assertEqual(failures, [])
            output_lines = (output_dir / "paper.txt").read_text(encoding="utf-8").splitlines()
            self.assertEqual(output_lines[0], "paper.pdf")
            self.assertEqual(output_lines[1], "A Practical Parser for Scientific Articles")
            self.assertEqual(output_lines[2], "John Doe, Jane Smith")
            self.assertEqual(
                output_lines[3],
                "This paper presents a parser for scientific articles.",
            )

    def test_extracts_emails_and_biblio_for_xml(self) -> None:
        text = """
        XML Output for Scientific Articles
        Alice Martin, Bob Leroy
        University of Test, 123 Research Street
        alice@example.org
        bob@example.org
        Abstract
        This paper presents XML output for parsed articles.
        Introduction
        This introduction presents the problem.
        2 Method
        Body starts here.
        Discussion
        The results are discussed here.
        Conclusion
        The parser satisfies the expected XML structure.
        References
        [1] A. Author. A useful paper.
        [2] B. Author. Another useful paper.
        """

        parsed = parse_article_text(text, "xml-paper.pdf")

        self.assertEqual(parsed.emails, ["alice@example.org", "bob@example.org"])
        self.assertEqual(parsed.affiliation, "University of Test, 123 Research Street")
        self.assertEqual(parsed.introduction, "This introduction presents the problem.")
        self.assertEqual(parsed.body, "Body starts here.")
        self.assertEqual(parsed.discussion, "The results are discussed here.")
        self.assertEqual(parsed.conclusion, "The parser satisfies the expected XML structure.")
        self.assertEqual(
            parsed.biblio,
            "[1] A. Author. A useful paper. [2] B. Author. Another useful paper.",
        )

    def test_process_directory_writes_xml_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            input_dir = Path(tmpdir)
            source = input_dir / "paper.pdf"
            source.write_bytes(b"%PDF test placeholder")

            def fake_converter(pdf_path: Path) -> str:
                self.assertEqual(pdf_path, source)
                return "\n".join(
                    [
                        "XML Output for Scientific Articles",
                        "Alice Martin, Bob Leroy",
                        "University of Test",
                        "alice@example.org",
                        "bob@example.org",
                        "Abstract",
                        "This paper presents XML output.",
                        "Introduction",
                        "Intro text.",
                        "Conclusion",
                        "Done.",
                        "References",
                        "[1] Reference.",
                    ]
                )

            processed_count, output_dir, failures = process_directory(
                input_dir,
                "xml_output",
                output_type="xml",
                converter=fake_converter,
            )

            self.assertEqual(processed_count, 1)
            self.assertEqual(failures, [])
            xml_text = (output_dir / "paper.xml").read_text(encoding="utf-8")
            self.assertIn("<article>", xml_text)
            self.assertIn("<preambule>paper.pdf</preambule>", xml_text)
            self.assertIn("<titre>XML Output for Scientific Articles</titre>", xml_text)
            self.assertIn("<mail>alice@example.org</mail>", xml_text)
            self.assertIn("<affiliation>University of Test</affiliation>", xml_text)
            self.assertIn("<introduction>Intro text.</introduction>", xml_text)
            self.assertIn("<conclusion>Done.</conclusion>", xml_text)
            self.assertIn("<biblio>[1] Reference.</biblio>", xml_text)

    def test_process_directory_can_parse_selected_pdf_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            input_dir = Path(tmpdir)
            first = input_dir / "first.pdf"
            second = input_dir / "second.pdf"
            first.write_bytes(b"%PDF first placeholder")
            second.write_bytes(b"%PDF second placeholder")

            def fake_converter(pdf_path: Path) -> str:
                return "\n".join(
                    [
                        f"Title for {pdf_path.stem}",
                        "John Doe",
                        "Abstract",
                        "Selected PDF parsing works.",
                    ]
                )

            processed_count, output_dir, failures = process_directory(
                input_dir,
                "selected_output",
                converter=fake_converter,
                selected_files=[second],
            )

            self.assertEqual(processed_count, 1)
            self.assertEqual(failures, [])
            self.assertFalse((output_dir / "first.txt").exists())
            self.assertTrue((output_dir / "second.txt").exists())


if __name__ == "__main__":
    unittest.main()
