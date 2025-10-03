import os
import subprocess
import re
import shutil
import time

def check_ffmpeg():
    """Kiểm tra xem ffmpeg đã được cài đặt hay chưa."""
    return shutil.which('ffmpeg') is not None

def get_video_duration(video_path):
    """Lấy thời lượng của video bằng ffprobe."""
    try:
        command = [
            'ffprobe',
            '-v', 'error',
            '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1',
            video_path
        ]
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
        return float(result.stdout.strip())
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"Lỗi khi lấy thời lượng video {video_path}: {e}")
        return None
    except ValueError as e:
        print(f"Lỗi khi phân tích cú pháp thời lượng từ đầu ra của ffprobe cho {video_path}: {e}")
        return None

def _parse_time(time_str):
    """Chuyển đổi chuỗi thời gian từ ffmpeg (HH:MM:SS.ms) sang giây."""
    try:
        parts = time_str.split(':')
        if len(parts) == 3:
            h, m, s = map(float, parts)
            return h * 3600 + m * 60 + s
    except (ValueError, IndexError):
        pass
    return 0

def convert_videos_to_mp3(video_paths, output_dir, progress_callback=None):
    """
    Chuyển đổi một loạt các tệp video sang định dạng MP3.

    :param video_paths: Danh sách các đường dẫn đến tệp video.
    :param output_dir: Thư mục để lưu các tệp MP3 đã chuyển đổi.
    :param progress_callback: Một hàm tùy chọn được gọi với các cập nhật tiến độ.
                              Nó sẽ nhận được (tên tệp, tiến độ, tổng số tệp, chỉ số tệp hiện tại).
    :return: Một tuple chứa (danh sách các tệp thành công, danh sách các tệp thất bại).
    """
    if not check_ffmpeg():
        raise RuntimeError("ffmpeg không được tìm thấy. Vui lòng cài đặt ffmpeg.")

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    successful_conversions = []
    failed_conversions = []
    total_files = len(video_paths)

    for i, video_path in enumerate(video_paths):
        file_name = os.path.basename(video_path)
        if not os.path.exists(video_path):
            print(f"Tệp không tồn tại: {video_path}")
            failed_conversions.append({"file": file_name, "error": "Tệp không tồn tại"})
            continue

        video_filename, _ = os.path.splitext(file_name)
        output_path = os.path.join(output_dir, f"{video_filename}.mp3")

        try:
            duration = get_video_duration(video_path)
            if duration is None:
                raise RuntimeError("Không thể lấy thời lượng video.")

            command = [
                'ffmpeg',
                '-i', video_path,
                '-vn',
                '-acodec', 'libmp3lame',
                '-q:a', '2',
                '-y',
                output_path
            ]

            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
                encoding='utf-8',
                errors='replace'
            )

            if progress_callback:
                progress_callback(file_name, 0, total_files, i + 1)

            # Theo dõi tiến trình từ stderr
            while process.poll() is None:
                line = process.stderr.readline()
                if not line:
                    time.sleep(0.1)
                    continue

                time_match = re.search(r'time=([0-9:.]+)', line)
                if time_match:
                    current_time = _parse_time(time_match.group(1))
                    progress = min(100, int((current_time / duration) * 100))
                    if progress_callback:
                        progress_callback(file_name, progress, total_files, i + 1)

            return_code = process.wait()
            if return_code == 0:
                successful_conversions.append(output_path)
                if progress_callback:
                    progress_callback(file_name, 100, total_files, i + 1)
            else:
                error_output = process.stderr.read()
                print(f"Lỗi khi chuyển đổi {file_name}: {error_output}")
                failed_conversions.append({"file": file_name, "error": error_output})

        except Exception as e:
            print(f"Đã xảy ra lỗi khi xử lý {file_name}: {e}")
            failed_conversions.append({"file": file_name, "error": str(e)})

    return successful_conversions, failed_conversions