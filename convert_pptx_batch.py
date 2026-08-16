#!/usr/bin/env python3
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
INPUT_DIR = ROOT / "input_files/OneDrive_4_11-08-2026"


def prompt_output_folder() -> Path | None:
    folder_name = input("Please enter the output folder name: ").strip()
    if not folder_name:
        print("No folder name provided. Exiting.")
        return None
    return ROOT / "output_files" / folder_name


def main() -> None:
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_root = prompt_output_folder()
    if output_root is None:
        return

    output_dir = output_root
    asset_dir_root = output_root / "assets"
    output_dir.mkdir(parents=True, exist_ok=True)
    asset_dir_root.mkdir(parents=True, exist_ok=True)

    pptx_files = sorted(INPUT_DIR.glob("*.pptx"))
    if not pptx_files:
        print(f"No .pptx files found in {INPUT_DIR}")
        return

    for input_path in pptx_files:
        output_path = output_dir / f"{input_path.stem}.md"
        asset_dir = asset_dir_root / input_path.stem
        asset_dir.mkdir(parents=True, exist_ok=True)
        print(f"Converting {input_path.name} -> {output_path.name}")
        subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "from markitdown import MarkItDown; "
                    "from pathlib import Path; "
                    "import sys; "
                    "src = Path(sys.argv[1]); "
                    "out = Path(sys.argv[2]); "
                    "assets = Path(sys.argv[3]); "
                    "result = MarkItDown().convert(str(src), include_pptx_images=True, image_output_dir=str(assets)); "
                    "out.write_text(result.markdown, encoding='utf-8')"
                ),
                str(input_path),
                str(output_path),
                str(asset_dir),
            ],
            check=True,
            cwd=ROOT,
        )

        markdown = output_path.read_text(encoding="utf-8")
        relative_asset_dir = os.path.relpath(asset_dir, output_path.parent).replace(os.sep, "/")

        def replace_image_path(match: re.Match[str]) -> str:
            prefix, target, suffix = match.groups()
            if not target or target.startswith(("http://", "https://", "data:", "mailto:")):
                return match.group(0)
            asset_path = asset_dir / target
            if asset_path.exists():
                encoded_path = quote(f"{relative_asset_dir}/{target}", safe="/")
                return f"{prefix}{encoded_path}{suffix}"
            return match.group(0)

        updated_markdown = re.sub(
            r"(\!\[[^\]]*\]\()([^\)]+)(\))",
            replace_image_path,
            markdown,
        )
        output_path.write_text(updated_markdown, encoding="utf-8")

    print(f"Done. Outputs written to {output_dir}")
    print(f"Images written to {asset_dir_root}")


if __name__ == "__main__":
    main()
