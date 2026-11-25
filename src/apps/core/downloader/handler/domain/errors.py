class DownloadPublicationError(Exception):
    """The job was recorded but broker acceptance was not confirmed."""

    def __init__(self, download_id: int) -> None:
        super().__init__("download_publication_unconfirmed")
        self.download_id = download_id
