"""Local transcription with faster-whisper (Whisper on CTranslate2), on the NVIDIA GPU when possible."""

import logging
import os
import sys
import threading
from pathlib import Path

from ..runtime import bundle_dir, is_packaged_application
from .transcriber import ProgressCallback, TranscribedWord

logger = logging.getLogger(__name__)


class TranscriptionUnavailableError(RuntimeError):
    pass


class FasterWhisperTranscriber:
    """Loads the Whisper model on first use and keeps it in memory for the next clips."""

    def __init__(self, model_size: str, device: str, language: str | None, models_dir: Path):
        self._model_size = model_size
        self._device = device
        self._language = language
        self._models_dir = models_dir
        self._model = None
        self._model_lock = threading.Lock()

    def transcribe(self, media_path: Path, report_progress: ProgressCallback) -> list[TranscribedWord]:
        model = self._load_model(report_progress)
        report_progress(0.1, "Transcription de l'audio")
        segments, info = model.transcribe(
            str(media_path),
            language=self._language,
            word_timestamps=True,
            vad_filter=True,
        )
        words: list[TranscribedWord] = []
        for segment in segments:  # segments are generated lazily, while decoding
            for word in segment.words or []:
                words.append(TranscribedWord(word.start, word.end, word.word.strip()))
            report_progress(
                0.1 + 0.9 * min(segment.end / max(info.duration, 0.1), 1.0), "Transcription de l'audio"
            )
        return [word for word in words if word.text]

    def _load_model(self, report_progress: ProgressCallback):
        with self._model_lock:
            if self._model is None:
                report_progress(0.02, f"Chargement du modèle Whisper « {self._model_size} »")
                self._model = self._create_model()
            return self._model

    def _create_model(self):
        _expose_pip_cuda_libraries()
        try:
            from faster_whisper import WhisperModel
        except ImportError as error:
            raise TranscriptionUnavailableError(
                'faster-whisper n\'est pas installé : pip install -e ".[transcription]"'
            ) from error

        download_root = str(self._models_dir / "whisper")
        if self._device in ("cuda", "auto"):
            try:
                return WhisperModel(
                    self._model_size, device="cuda", compute_type="float16", download_root=download_root
                )
            except Exception as error:  # noqa: BLE001 - CUDA problems fall back to the CPU
                if self._device == "cuda":
                    raise
                logger.warning("GPU Whisper unavailable (%s), falling back to the CPU", error)
        return WhisperModel(self._model_size, device="cpu", compute_type="int8", download_root=download_root)


def _expose_pip_cuda_libraries() -> None:
    """Let CTranslate2 find the CUDA DLLs shipped as pip packages (nvidia-cublas-cu12, nvidia-cudnn-cu12).

    On Windows these DLLs live in <site-packages or application folder>/nvidia/*/bin, which is
    not on the DLL search path.
    """
    if sys.platform != "win32":
        return
    for package_root in _nvidia_package_roots():
        for dll_dir in package_root.glob("*/bin"):
            os.add_dll_directory(str(dll_dir))
            os.environ["PATH"] = f"{dll_dir}{os.pathsep}{os.environ['PATH']}"


def _nvidia_package_roots() -> list[Path]:
    roots = [bundle_dir() / "nvidia"] if is_packaged_application() else []
    try:
        import nvidia  # namespace package created by the nvidia-* wheels

        roots += [Path(path) for path in nvidia.__path__]
    except ImportError:
        pass
    return [root for root in roots if root.is_dir()]
