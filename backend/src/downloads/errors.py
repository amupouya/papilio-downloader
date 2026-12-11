from papilio.errors.exceptions import NotFoundException


def job_not_found(download_id: int) -> NotFoundException:
    """Create the consistent absence error for an owned download."""
    return NotFoundException(
        message="Download job not found",
        message_code="download_job_not_found",
        entity="download_job",
        identifier="id",
        identifier_value=download_id,
    )
