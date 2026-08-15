"""Runtime capability checks for vocal separation."""

from __future__ import annotations


CPU_ONLY_SEPARATION_MESSAGE = (
    "Máy này đang chạy tách vocal bằng CPU-only. Engine MDX hiện tại quá chậm "
    "trên CPU; cần GPU NVIDIA/CUDA để chạy ổn định."
)


def separation_runtime_status(
    torch_cuda_available: bool | None = None,
    ort_providers: list[str] | None = None,
) -> dict:
    if torch_cuda_available is None:
        try:
            import torch

            torch_cuda_available = bool(torch.cuda.is_available())
        except Exception:
            torch_cuda_available = False

    if ort_providers is None:
        try:
            import onnxruntime as ort

            ort_providers = list(ort.get_available_providers())
        except Exception:
            ort_providers = []

    accelerated = bool(torch_cuda_available and "CUDAExecutionProvider" in ort_providers)
    return {
        "accelerated": accelerated,
        "torchCudaAvailable": bool(torch_cuda_available),
        "ortProviders": ort_providers,
    }


def should_block_cpu_separation(status: dict | None = None) -> bool:
    status = status or separation_runtime_status()
    return not bool(status.get("accelerated"))


def cpu_only_separation_response() -> dict:
    status = separation_runtime_status()
    return {
        "success": False,
        "ok": False,
        "code": "SEPARATION_CPU_ONLY_UNSUPPORTED",
        "message": CPU_ONLY_SEPARATION_MESSAGE,
        "detail": CPU_ONLY_SEPARATION_MESSAGE,
        "runtime": status,
    }
