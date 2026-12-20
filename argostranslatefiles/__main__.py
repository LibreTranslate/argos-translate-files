#!/usr/bin/env python3

import argparse
from pathlib import Path


def main(argv=None):
    # this CLI is similar to
    # https://github.com/argosopentech/argos-translate#command-line-interface
    parser = argparse.ArgumentParser(
        description="Translate a file with Argos Translate."
    )
    parser.add_argument(
        "-f",
        "--from-lang", # args.from_lang
        "--from",
        required=True,
        metavar="FROM_LANG",
        help="source language code",
    )
    parser.add_argument(
        "-t",
        "--to-lang", # args.to_lang
        "--to",
        required=True,
        metavar="TO_LANG",
        help="target language code",
    )
    parser.add_argument(
        "-o",
        "--output",
        required=True,
        type=Path,
        help="output file",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
    )
    # TODO add a CLI argument for the translation models path
    # so we can load models from different paths than from the default path
    # ~/.local/share/argos-translate/packages/
    parser.add_argument(
        "input",
        type=Path,
        help="file to translate",
    )
    args = parser.parse_args(argv)

    if not args.input.is_file():
        parser.error(f"Input file not found: {args.input}")
    if args.output.exists() and args.input.samefile(args.output):
        parser.error("Input and output must be different files")

    if args.debug:
        print("importing argostranslate.translate.get_installed_languages")
    # heavy import
    from argostranslate.translate import get_installed_languages

    languages = {lang.code: lang for lang in get_installed_languages()}
    for code in (args.from_lang, args.to_lang):
        if code not in languages:
            parser.error(f"Language is not installed: {code}")

    translation = languages[args.from_lang].get_translation(languages[args.to_lang])
    if translation is None:
        parser.error(f"No translation available from {args.from_lang} to {args.to_lang}")

    if args.debug:
        print("importing argostranslatefiles.translate_file")
    # heavy import
    from argostranslatefiles import translate_file

    def get_output_path(translation, path):
        return str(args.output.absolute())

    try:
        result = translate_file(
            translation,
            str(args.input.absolute()),
            get_output_path=get_output_path,
        )
    except OSError as error:
        parser.error(str(error))
    if result is False:
        parser.error(f"Unsupported file format: {args.input}")


if __name__ == "__main__":
    main()
