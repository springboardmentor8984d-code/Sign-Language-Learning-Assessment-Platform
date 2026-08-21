from pydantic import BaseModel


class PreprocessingData(BaseModel):
    images_processed: int
    successful: int
    failed: int
    csv_file: str


class PreprocessingResponse(BaseModel):
    success: bool
    message: str
    data: PreprocessingData
