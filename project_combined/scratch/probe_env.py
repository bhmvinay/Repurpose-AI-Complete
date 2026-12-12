import platform
import os
import torch

print('PYTHON=' + platform.python_version())
print('CPU=' + platform.processor())
print('TORCH=' + torch.__version__)
print('CUDA_AVAILABLE=' + str(torch.cuda.is_available()))
print('GPU=' + (torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'NONE'))
try:
    import sys
    sys.path.insert(0, os.path.abspath('backend'))
    from app.core.config import settings
    from app.ai_engine.config import model_config
    print('AI_PROVIDER_MODE=' + settings.AI_PROVIDER_MODE)
    print('WHISPER_MODEL_ID=' + model_config.whisper_model_id)
    print('AI_LLM_BACKEND=' + model_config.llm_backend)
    print('GPT4_MODEL_ID=' + model_config.gpt4_model_id)
except Exception as exc:
    print('CONFIG_ERROR=' + type(exc).__name__ + ': ' + str(exc))
