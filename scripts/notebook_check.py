"""Run the committed aggregate report without persisting notebook outputs."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree


def main():
    import nbformat
    from nbclient import NotebookClient
    from traitlets.config import Config

    path = Path("notebooks/01_data_exploration.ipynb")
    doc = nbformat.read(path, as_version=4)
    with TemporaryDirectory() as folder:
        config = Config()
        if os.name == "posix":
            config.KernelManager.transport = "ipc"
            config.KernelManager.ip = str(Path(folder) / "kernel")
        NotebookClient(doc, config=config, timeout=120, kernel_name="python3").execute()
    charts = [
        output.data["image/svg+xml"]
        for cell in doc.cells
        for output in cell.get("outputs", [])
        if "image/svg+xml" in output.get("data", {})
    ]
    if len(charts) != 13:
        raise ValueError(f"Expected 13 charts, got {len(charts)}")
    for chart in charts:
        root = ElementTree.fromstring(chart)
        if root.find("{http://www.w3.org/2000/svg}title") is None:
            raise ValueError("Missing chart title")
    print(f"Report executed with {len(charts)} SVG charts")


if __name__ == "__main__":
    main()
