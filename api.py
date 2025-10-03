from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import List
import os
from converter import convert_videos_to_mp3, check_ffmpeg

app = FastAPI(
    title="Video to MP3 Converter API",
    description="Một API để chuyển đổi hàng loạt tệp video sang MP3 bằng ffmpeg.",
    version="1.0.0"
)

class ConversionRequest(BaseModel):
    video_paths: List[str]
    output_dir: str

class ConversionResponse(BaseModel):
    message: str
    successful_files: List[str]
    failed_files: List[dict]

@app.on_event("startup")
async def startup_event():
    """Kiểm tra sự tồn tại của ffmpeg khi khởi động."""
    if not check_ffmpeg():
        raise RuntimeError(
            "ffmpeg không được tìm thấy. API không thể hoạt động nếu không có ffmpeg. "
            "Vui lòng cài đặt nó và đảm bảo nó nằm trong PATH của hệ thống."
        )

@app.post("/convert", response_model=ConversionResponse)
async def convert_batch_videos(request: ConversionRequest, background_tasks: BackgroundTasks):
    """
    Điểm cuối để chuyển đổi một loạt các tệp video sang MP3.
    Quá trình này chạy trong nền.
    """
    # Xác thực các đường dẫn đầu vào
    for path in request.video_paths:
        if not os.path.isabs(path):
             raise HTTPException(
                status_code=400,
                detail=f"Đường dẫn tương đối không được phép: '{path}'. Vui lòng cung cấp đường dẫn tuyệt đối."
            )
        if not os.path.exists(path):
            raise HTTPException(
                status_code=404,
                detail=f"Tệp video không được tìm thấy tại đường dẫn: {path}"
            )

    if not os.path.isabs(request.output_dir):
        raise HTTPException(
            status_code=400,
            detail=f"Đường dẫn thư mục đầu ra phải là một đường dẫn tuyệt đối: '{request.output_dir}'"
        )

    try:
        # Sử dụng hàm đã tái cấu trúc để chuyển đổi
        successful, failed = convert_videos_to_mp3(
            video_paths=request.video_paths,
            output_dir=request.output_dir,
        )

        return ConversionResponse(
            message="Quá trình chuyển đổi hoàn tất.",
            successful_files=successful,
            failed_files=failed
        )

    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Một lỗi không mong muốn đã xảy ra: {str(e)}")

@app.get("/")
async def root():
    """Điểm cuối gốc để xác nhận API đang chạy."""
    return {"message": "Chào mừng bạn đến với API Chuyển đổi Video sang MP3"}

# Để chạy ứng dụng này, hãy sử dụng lệnh:
# uvicorn api:app --reload
#
# Ví dụ về yêu cầu POST đến http://127.0.0.1:8000/convert
# {
#   "video_paths": ["/path/to/your/video1.mp4", "/path/to/your/video2.mov"],
#   "output_dir": "/path/to/your/output_folder"
# }