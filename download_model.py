# 模型下载
from pathlib import Path

from modelscope import snapshot_download


MODEL_ID = "BAAI/bge-small-zh-v1.5"
PROJECT_ROOT = Path(__file__).resolve().parent
TARGET_ROOT = PROJECT_ROOT / "STModel"
TARGET_DIR = TARGET_ROOT / MODEL_ID.split("/")[-1]


def main():
    """下载模型到 medix-agent-swarm/STModel 目录下。"""
    TARGET_DIR.mkdir(parents=True, exist_ok=True)

    try:
        model_dir = snapshot_download(MODEL_ID, local_dir=str(TARGET_DIR))
    except TypeError:
        # 兼容旧版本 modelscope：旧版本没有 local_dir 参数，会下载到 cache_dir 下。
        model_dir = snapshot_download(MODEL_ID, cache_dir=str(TARGET_ROOT))

    print(f"模型已下载到: {model_dir}")


if __name__ == "__main__":
    main()
