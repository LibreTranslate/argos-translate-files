from importlib import import_module

# Preserve package-level imports without loading translation dependencies for --help.
__all__ = [
    "argostranslatefiles", "get_supported_formats", "translate_file", "get_texts",
    "ITranslation", "Html", "Odp", "Odt", "Docx", "Pptx", "Txt", "Epub", "Srt", "Pdf",
]


def __getattr__(name):
    if name not in __all__:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = import_module(".argostranslatefiles", __name__)
    return module if name == "argostranslatefiles" else getattr(module, name)
