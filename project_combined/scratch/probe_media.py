from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd() / 'backend'))
from app.services.video_editor_service import VideoEditorService

paths = [
    Path('backend/uploads/samples/sample_video.mp4'),
    Path('backend/uploads/uploads/18be0a37_sample_video.mp4'),
    Path('backend/uploads/uploads/c36e5b79_WhatsApp_Video_2026-08-04_at_12.08.34_PM.mp4'),
    Path('scratch/test_video.mp4'),
]
for path in paths:
    if path.exists():
        try:
            info = VideoEditorService.get_media_info(str(path.resolve()))
            print(f'{path}|duration={info.get("duration", 0)}|audio={info.get("has_audio", False)}|size={path.stat().st_size}')
        except Exception as exc:
            print(f'{path}|ERROR={type(exc).__name__}: {exc}')
