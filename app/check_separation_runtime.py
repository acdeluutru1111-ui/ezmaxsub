"""Runtime checks for vocal separation acceleration."""

from backend.separation_runtime import separation_runtime_status, should_block_cpu_separation


def test_blocks_when_only_cpu_provider_is_available():
    status = separation_runtime_status(
        torch_cuda_available=False,
        ort_providers=["AzureExecutionProvider", "CPUExecutionProvider"],
    )

    assert status["accelerated"] is False
    assert should_block_cpu_separation(status) is True


def test_allows_when_cuda_provider_is_available():
    status = separation_runtime_status(
        torch_cuda_available=True,
        ort_providers=["CUDAExecutionProvider", "CPUExecutionProvider"],
    )

    assert status["accelerated"] is True
    assert should_block_cpu_separation(status) is False


if __name__ == "__main__":
    test_blocks_when_only_cpu_provider_is_available()
    test_allows_when_cuda_provider_is_available()
    print("Separation runtime checks passed")
