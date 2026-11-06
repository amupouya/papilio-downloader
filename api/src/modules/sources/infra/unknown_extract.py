from src.modules.sources.infra.extract import ExtractorProcess


class UnknownExtractorProcess(ExtractorProcess):
    child_module = "src.modules.sources.infra.unknown_child"
