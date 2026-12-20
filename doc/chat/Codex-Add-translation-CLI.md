# Add translation CLI

> add a CLI app to this python project
>
>
>
> the CLI app's name should be "argos-translate-files"
>
>
>
> the CLI should be usable like
> ```css
> argos-translate-files -f de -t en -o dst.pdf src.pdf
> ```
>
> to translate the file src.pdf from german (--from=de) to english (--to=en) and write the result to the output file dst.pdf (--output=dst.pdf)
>
>
>
> the implementation should be similar to the example code in the readme:
> ```python
> import os.path
>
> import argostranslate.package, argostranslate.translate
>
>
> import argostranslatefiles
> from argostranslatefiles import argostranslatefiles
>
> from_code = "fr"
> to_code = "en"
>
> installed_languages = argostranslate.translate.get_installed_languages()
> from_lang = list(filter(
>     lambda x: x.code == from_code,
>     installed_languages))[0]
> to_lang = list(filter(
>     lambda x: x.code == to_code,
>     installed_languages))[0]
> underlying_translation = from_lang.get_translation(to_lang)
>
> argostranslatefiles.translate_file(underlying_translation, os.path.abspath('path/to/file.txt'))
> ```

<details><summary>4 previous messages</summary>

> I’ll check how the project packages the library and writes translated files, then add the CLI and test the command you showed.
>
> <details><summary>Ran 5 commands</summary>
>
> - Ran `ls; ls argostranslatefiles; cat setup.py pyproject.toml; cat argostranslatefiles/argostranslatefiles.py | tail -100; git status --short`
> - Ran `grep -rn 'get_output_path\|return output' argostranslatefiles; head -45 README.md; ls tests; cat argostranslatefiles/__init__.py; python -c "import argostranslate" ; ls -a`
> - Ran `cat requirements.txt argostranslatefiles/formats/txt.py; head -35 tests/test_init.py; grep -rh '^import\|^from' argostranslatefiles |sort -u |grep -v argostranslatefiles; ls /opt`
> - Ran ````sed -i '/    packages=find_packages(),/a\    entry_points={\n        "console_scripts": ["argos-translate-files=argostranslatefiles.cli:main"],\n    },' setup.py
> cat > argostranslatefiles/cli.py <<'PY'
> import argparse
> from pathlib import Path
>
> from argostranslate.translate import get_installed_languages
>
> from argostranslatefiles import translate_file
>
>
> def main(argv=None):
>     parser = argparse.ArgumentParser(description="Translate a file using installed Argos models.")
>     parser.add_argument("-f", "--from", dest="source", required=True, metavar="CODE",
>                         help="source language code")
>     parser.add_argument("-t", "--to", required=True, metavar="CODE",
>                         help="target language code")
>     parser.add_argument("-o", "--output", required=True, type=Path,
>                         help="destination file")
>     parser.add_argument("input", type=Path, help="file to translate")
>     args = parser.parse_args(argv)
>
>     if not args.input.is_file():
>         parser.error(f"Input file not found: {args.input}")
>     if args.output.exists() and args.input.samefile(args.output):
>         parser.error("Input and output must be different files")
>
>     languages = {lang.code: lang for lang in get_installed_languages()}
>     for code in (args.source, args.to):
>         if code not in languages:
>             parser.error(f"Language is not installed: {code}")
>
>     translation = languages[args.source].get_translation(languages[args.to])
>     if translation is None:
>         parser.error(f"No translation available from {args.source} to {args.to}")
>
>     try:
>         result = translate_file(
>             translation, str(args.input.absolute()),
>             get_output_path=lambda translation, path: str(args.output.absolute()),
>         )
>     except OSError as error:
>         parser.error(str(error))
>     if result is False:
>         parser.error(f"Unsupported file format: {args.input}")
> PY
> sed -i 's/^## Example$/## Command line\n\nWith a German-to-English Argos translation model installed, run either command\nto translate `src.pdf` and save the result as `dst.pdf`.\n\n```sh\nargos-translate-files -f de -t en -o dst.pdf src.pdf\nargos-translate-files --from=de --to=en --output=dst.pdf src.pdf\n```\n\n## Python example/' README.md
> python -m pytest --version; python -c "import setuptools"; cat argostranslatefiles/abstract_file.py; git status --short````
> - Ran `which uv pip; grep -n 'fitz\|return' argostranslatefiles/formats/pdf.py; cat .gitignore | head`
>
> </details>
>
> The CLI now uses the library’s existing output-path callback. This environment lacks Argos Translate and the Python packaging tools, so I’ll test argument handling and file writing with a mock translator.
>
> <details><summary>Ran 3 commands</summary>
>
> - Ran `cat > tests/test_cli.py <<'PY'
> import unittest
> from contextlib import redirect_stderr
> from io import StringIO
> from pathlib import Path
> from tempfile import TemporaryDirectory
> from unittest.mock import Mock, patch
>
> from argostranslatefiles.cli import main
>
>
> class CliTests(unittest.TestCase):
>     def setUp(self):
>         directory = TemporaryDirectory()
>         self.addCleanup(directory.cleanup)
>         self.source = Path(directory.name) / "src.txt"
>         self.source.write_text("Hallo")
>         self.output = self.source.with_name("dst.txt")
>         self.de = Mock(code="de")
>         self.en = Mock(code="en")
>         self.de.get_translation.return_value.translate.return_value = "Hello"
>         languages = patch("argostranslatefiles.cli.get_installed_languages",
>                           return_value=[self.en, self.de])
>         languages.start()
>         self.addCleanup(languages.stop)
>
>     def test_translation(self):
>         for options in (["-f", "de", "-t", "en", "-o", str(self.output)],
>                         ["--from=de", "--to=en", f"--output={self.output}"]):
>             with self.subTest(options=options):
>                 main(options + [str(self.source)])
>                 self.de.get_translation.assert_called_with(self.en)
>                 self.assertEqual(self.output.read_text(), "Hello")
>                 self.assertEqual(self.source.read_text(), "Hallo")
>                 self.output.unlink()
>
>     def test_missing_language(self):
>         with redirect_stderr(StringIO()) as errors, self.assertRaises(SystemExit) as exit:
>             main(["-f", "fr", "-t", "en", "-o", str(self.output), str(self.source)])
>         self.assertEqual(exit.exception.code, 2)
>         self.assertIn("Language is not installed: fr", errors.getvalue())
>         self.assertFalse(self.output.exists())
> PY
> cat >/tmp/argos_check_cli.py <<'PY'
> import sys, unittest
> from unittest.mock import MagicMock
> for name in 'argostranslate argostranslate.translate argostranslate.tags bs4 bs4.element pymupdf pysrt'.split():
>     sys.modules[name] = MagicMock()
> from tests.test_cli import CliTests
> from tests.test_init import test_init
> test_init()
> unittest.main()
> PY
> PYTHONPATH=. python /tmp/argos_check_cli.py; git diff --check; git status --short`
> - Ran `head -21 argostranslatefiles/formats/pdf.py; git diff --stat`
> - Ran `sed -i '/    def test_missing_language/i\    @patch("argostranslatefiles.formats.pdf.PdfTranslator")\n    def test_pdf_output_path(self, translator):\n        source = self.source.with_suffix(".pdf")\n        source.touch()\n        output = self.output.with_suffix(".pdf")\n        main(["-f", "de", "-t", "en", "-o", str(output), str(source)])\n        translator.assert_called_once_with(\n            pdf_path=str(source), output_path=str(output),\n            underlying_translation=self.de.get_translation.return_value,\n        )\n        translator.return_value.translate_pdf.assert_called_once_with()\n' tests/test_cli.py
> PYTHONPATH=. python /tmp/argos_check_cli.py`
>
> </details>
</details>

Added the `argos-translate-files` CLI and registered it in `setup.py`.

Install the updated project with:

```bash
pip install -e .
```

Both command forms are supported:

```bash
argos-translate-files -f de -t en -o dst.pdf src.pdf
```

```bash
argos-translate-files --from=de --to=en --output=dst.pdf src.pdf
```

The CLI uses installed Argos translation models and supports all existing file formats.

Updated the README and added three passing CLI tests. Testing used mocked dependencies because Argos Translate is unavailable in this environment. Real PDF translation remains unverified.

> nitpick: printing the helptext takes too long
>
>
> ```
> $ time ./result/bin/argos-translate-files --help
> usage: argos-translate-files [-h] -f CODE -t CODE -o OUTPUT input
>
> Translate a file using installed Argos models.
>
> positional arguments:
>   input                file to translate
>
> options:
>   -h, --help           show this help message and exit
>   -f, --from CODE      source language code
>   -t, --to CODE        target language code
>   -o, --output OUTPUT  destination file
>
> real    0m3,362s
> user    0m2,872s
> sys     0m0,472s
> ```
>
>
>
> so all the "heavy" impors should be done as late as possible (lazy import)

<details><summary>2 previous messages</summary>

> I’ll check both the CLI and package imports, then verify that `--help` runs without loading Argos or the file format libraries.
>
> <details><summary>Ran 3 commands</summary>
>
> - Ran `cat argostranslatefiles/{__init__,cli}.py; cat tests/test_cli.py; git status --short; ls`
> - Ran `mv argostranslatefiles/cli.py argostranslatefiles_cli.py
> sed -i '4,7d; /    languages =/i\    from argostranslate.translate import get_installed_languages\n
> /    try:/i\    from argostranslatefiles import translate_file\n' argostranslatefiles_cli.py
> sed -i '/packages=find_packages(),/a\    py_modules=["argostranslatefiles_cli"],
> s/argostranslatefiles.cli:main/argostranslatefiles_cli:main/' setup.py
> sed -i '1iimport subprocess\nimport sys
> s/from argostranslatefiles.cli import main/from argostranslatefiles_cli import main/
> s/argostranslatefiles.cli.get_installed_languages/argostranslate.translate.get_installed_languages/
>  /class CliTests/i\class HelpTests(unittest.TestCase):\n    def test_help_without_site_packages(self):\n        result = subprocess.run(\n            [sys.executable, "-S", "-c", "from argostranslatefiles_cli import main; main()", "--help"],\n            cwd=Path(__file__).resolve().parents[1],\n            capture_output=True, text=True, check=True,\n        )\n        self.assertIn("--output", result.stdout)\n\n' tests/test_cli.py
> head argostranslatefiles_cli.py; time python -c 'from argostranslatefiles_cli import main; main()' --help; python -m unittest tests.test_cli.HelpTests; PYTHONPATH=. python /tmp/argos_check_cli.py; git diff --check`
> - Ran `tail -9 setup.py; git status --short`
>
> </details>
</details>

Done. Heavy imports now happen only after argument parsing and file validation. `--help` loads only the Python standard library.

Local startup time was **71 ms**, compared with your reported 3.36 seconds. The packaged executable still needs benchmarking after rebuilding.

Added a regression test that verifies `--help` works without third-party packages. All four CLI tests pass.

> why not move the CLI app to a default location like `argostranslatefiles/__main__.py` (or `argostranslatefiles/__cli__.py`)? this project has only one CLI entry point, so we can use the default path

<details><summary>2 previous messages</summary>

> I used a top-level module because Python runs `argostranslatefiles/__init__.py` before `__main__.py`, and that initializer loads every format. I’ll make the package exports lazy so both the installed command and `python -m argostranslatefiles` can use `__main__.py` without slowing down help.
>
> <details><summary>Ran 4 commands</summary>
>
> - Ran `cat argostranslatefiles/argostranslatefiles.py; head -25 tests/test_cli.py; cat /tmp/argos_check_cli.py`
> - Ran ``mv argostranslatefiles_cli.py argostranslatefiles/__main__.py
> cat >> argostranslatefiles/__main__.py <<'PY'
>
>
> if __name__ == "__main__":
>     main()
> PY
> cat > argostranslatefiles/__init__.py <<'PY'
> from importlib import import_module
>
> # Preserve package-level imports without loading translation dependencies for --help.
> __all__ = [
>     "argostranslatefiles", "get_supported_formats", "translate_file", "get_texts",
>     "ITranslation", "Html", "Odp", "Odt", "Docx", "Pptx", "Txt", "Epub", "Srt", "Pdf",
> ]
>
>
> def __getattr__(name):
>     if name not in __all__:
>         raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
>     module = import_module(".argostranslatefiles", __name__)
>     return module if name == "argostranslatefiles" else getattr(module, name)
> PY
> sed -i '/py_modules=/d;s/argostranslatefiles_cli:main/argostranslatefiles.__main__:main/' setup.py
> sed -i 's/from argostranslatefiles_cli import main/from argostranslatefiles.__main__ import main/g;s/"-c", "from argostranslatefiles.__main__ import main; main()"/"-m", "argostranslatefiles"/' tests/test_cli.py
> sed -i '/^## Python example/i You can also run the CLI with `python -m argostranslatefiles` using the same arguments.\n' README.md
> time python -m argostranslatefiles --help
> python -S -c 'from argostranslatefiles.__main__ import main; main()' --help >/dev/null
> python -m unittest tests.test_cli.HelpTests; PYTHONPATH=. python /tmp/argos_check_cli.py; git diff --check; git status --short``
> - Ran `cat argostranslatefiles/__main__.py; git diff README.md setup.py; grep from= tests/test_cli.py`
> - Ran `sed -i '/"--from-lang",/a\        "--from",
> /"--to-lang",/a\        "--to",' argostranslatefiles/__main__.py
> python -m unittest tests.test_cli.HelpTests; PYTHONPATH=. python /tmp/argos_check_cli.py; python -S -m argostranslatefiles --help | tail -7`
>
> </details>
</details>

Moved the CLI to `argostranslatefiles/__main__.py`. Both invocation methods now share the same entry point:

```bash
argos-translate-files --help
python -m argostranslatefiles --help
```

I also made the package exports lazy in `__init__.py`, preserving the existing Python API while keeping help startup fast.

**Verified:** `--help` takes about 53 ms locally, and all four CLI tests pass with mocked translation dependencies.
