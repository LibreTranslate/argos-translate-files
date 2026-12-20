import subprocess
import sys
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from argostranslatefiles.__main__ import main


class HelpTests(unittest.TestCase):
    def test_help_without_site_packages(self):
        result = subprocess.run(
            [sys.executable, "-S", "-m", "argostranslatefiles", "--help"],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True, text=True, check=True,
        )
        self.assertIn("--output", result.stdout)


class CliTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name) / "src.txt"
        self.source.write_text("Hallo")
        self.output = self.source.with_name("dst.txt")
        self.de = Mock(code="de")
        self.en = Mock(code="en")
        self.de.get_translation.return_value.translate.return_value = "Hello"
        languages = patch("argostranslate.translate.get_installed_languages",
                          return_value=[self.en, self.de])
        languages.start()
        self.addCleanup(languages.stop)

    def test_translation(self):
        for options in (["-f", "de", "-t", "en", "-o", str(self.output)],
                        ["--from=de", "--to=en", f"--output={self.output}"]):
            with self.subTest(options=options):
                main(options + [str(self.source)])
                self.de.get_translation.assert_called_with(self.en)
                self.assertEqual(self.output.read_text(), "Hello")
                self.assertEqual(self.source.read_text(), "Hallo")
                self.output.unlink()

    @patch("argostranslatefiles.formats.pdf.PdfTranslator")
    def test_pdf_output_path(self, translator):
        source = self.source.with_suffix(".pdf")
        source.touch()
        output = self.output.with_suffix(".pdf")
        main(["-f", "de", "-t", "en", "-o", str(output), str(source)])
        translator.assert_called_once_with(
            pdf_path=str(source), output_path=str(output),
            underlying_translation=self.de.get_translation.return_value,
        )
        translator.return_value.translate_pdf.assert_called_once_with()

    def test_missing_language(self):
        with redirect_stderr(StringIO()) as errors, self.assertRaises(SystemExit) as exit:
            main(["-f", "fr", "-t", "en", "-o", str(self.output), str(self.source)])
        self.assertEqual(exit.exception.code, 2)
        self.assertIn("Language is not installed: fr", errors.getvalue())
        self.assertFalse(self.output.exists())
