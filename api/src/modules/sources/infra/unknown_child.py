"""Unknown-page child entry point with an independent HTTP transport."""

from src.modules.sources.infra.extract_child import run

if __name__ == "__main__":
    run(native_http=True)
